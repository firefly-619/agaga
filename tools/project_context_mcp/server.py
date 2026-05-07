from __future__ import annotations

import ast
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterable, Mapping


SERVER_NAME = "ayaya-project-context"
SERVER_VERSION = "0.1.0"
DEFAULT_PROTOCOL_VERSION = "2024-11-05"

PROJECT_ROOT = Path(__file__).resolve().parents[2]
WORKSPACE_ROOT = Path(
    os.environ.get("AYAYA_PROJECT_CONTEXT_ROOT", str(PROJECT_ROOT.parent))
).resolve()

DEFAULT_EXCLUDED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "__pycache__",
    "Ayaya_backup_20260311",
    "_tmp_gsts",
    "_tmp_gsts_pkg",
    "build",
    "coverage",
    "dist",
    "dist-electron",
    "node_modules",
    "outputs",
}

TEXT_EXTENSIONS = {
    ".c",
    ".cc",
    ".cfg",
    ".cmd",
    ".cpp",
    ".css",
    ".csv",
    ".gitattributes",
    ".gitignore",
    ".gil",
    ".gia",
    ".h",
    ".hpp",
    ".html",
    ".ini",
    ".js",
    ".json",
    ".jsx",
    ".md",
    ".mjs",
    ".ps1",
    ".py",
    ".pyi",
    ".rst",
    ".sh",
    ".svg",
    ".toml",
    ".ts",
    ".tsx",
    ".txt",
    ".vue",
    ".xml",
    ".yaml",
    ".yml",
}


class ToolError(Exception):
    """Expected error that should be returned as MCP tool content."""


def _is_relative_to(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _workspace_rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(WORKSPACE_ROOT).as_posix()
    except ValueError:
        return str(path)


def _clamp_int(value: object, default: int, minimum: int, maximum: int) -> int:
    if value is None:
        return default
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return max(minimum, min(maximum, parsed))


def _as_bool(value: object, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return bool(value)


def _as_string_list(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(item) for item in value if str(item).strip()]
    return [str(value)]


def safe_resolve(path_value: object | None = None) -> Path:
    """Resolve a tool-supplied path and keep it inside the workspace."""
    if path_value in (None, ""):
        candidate = WORKSPACE_ROOT
    else:
        raw_path = Path(str(path_value)).expanduser()
        candidate = raw_path if raw_path.is_absolute() else WORKSPACE_ROOT / raw_path

    resolved = candidate.resolve()
    if resolved != WORKSPACE_ROOT and not _is_relative_to(resolved, WORKSPACE_ROOT):
        raise ToolError(f"path escapes workspace root: {path_value!r}")
    return resolved


def _should_skip_dir(path: Path) -> bool:
    return path.name in DEFAULT_EXCLUDED_DIRS


def _excluded_rg_args() -> list[str]:
    args: list[str] = []
    for dirname in sorted(DEFAULT_EXCLUDED_DIRS):
        args.extend(["-g", f"!**/{dirname}/**"])
    return args


def _is_probably_text(path: Path) -> bool:
    if path.suffix.lower() in TEXT_EXTENSIONS or path.name in {
        "AGENTS.md",
        "README",
        "LICENSE",
        "constraints.txt",
    }:
        return True
    try:
        with path.open("rb") as handle:
            chunk = handle.read(4096)
    except OSError:
        return False
    return b"\x00" not in chunk


def _read_text(path: Path, max_chars: int = 200_000) -> str:
    if not path.is_file():
        raise ToolError(f"not a file: {_workspace_rel(path)}")
    if not _is_probably_text(path):
        raise ToolError(f"refusing to read probable binary file: {_workspace_rel(path)}")
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        return handle.read(max_chars + 1)


def _run_command(args: list[str], cwd: Path, timeout_seconds: int = 10) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        cwd=str(cwd),
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout_seconds,
        check=False,
    )


def _iter_files_fallback(root: Path, globs: list[str], limit: int) -> Iterable[Path]:
    yielded = 0
    for current, dirnames, filenames in os.walk(root):
        current_path = Path(current)
        dirnames[:] = [name for name in dirnames if name not in DEFAULT_EXCLUDED_DIRS]
        for filename in filenames:
            path = current_path / filename
            rel = path.relative_to(root).as_posix()
            if globs and not any(fnmatch.fnmatch(rel, pattern) for pattern in globs):
                continue
            yield path
            yielded += 1
            if yielded >= limit:
                return


def tool_project_overview(arguments: Mapping[str, Any]) -> dict[str, Any]:
    include_counts = _as_bool(arguments.get("include_counts"), True)
    max_files = _clamp_int(arguments.get("max_files"), 5000, 100, 50_000)

    root_entries = []
    for entry in sorted(WORKSPACE_ROOT.iterdir(), key=lambda item: item.name.lower()):
        if entry.name in DEFAULT_EXCLUDED_DIRS:
            continue
        root_entries.append(
            {
                "name": entry.name,
                "kind": "dir" if entry.is_dir() else "file",
                "path": _workspace_rel(entry),
            }
        )

    manifests = [
        "AGENTS.md",
        "Ayaya_Miliastra_Editor-main/README.md",
        "Ayaya_Miliastra_Editor-main/requirements.txt",
        "Ayaya_Miliastra_Editor-main/requirements-dev.txt",
        "Ayaya_Miliastra_Editor-main/pytest.ini",
        "Ayaya_Miliastra_Editor-main/tools/electron_shell/package.json",
        "Ayaya_Miliastra_Editor-main/tools/gsts_bridge/package.json",
        "bgm_synthesizer/README.md",
        "bgm_synthesizer/requirements.txt",
    ]
    existing_manifests = [item for item in manifests if (WORKSPACE_ROOT / item).exists()]

    counts: dict[str, int] = {}
    if include_counts:
        for path in _iter_files_fallback(WORKSPACE_ROOT, [], max_files):
            suffix = path.suffix.lower() or "<none>"
            counts[suffix] = counts.get(suffix, 0) + 1

    return {
        "workspace_root": str(WORKSPACE_ROOT),
        "main_project_root": _workspace_rel(PROJECT_ROOT),
        "architecture": {
            "python_source": ["Ayaya_Miliastra_Editor-main/app", "Ayaya_Miliastra_Editor-main/engine"],
            "electron_shell": ["Ayaya_Miliastra_Editor-main/tools/electron_shell"],
            "pyqt_companion": ["Ayaya_Miliastra_Editor-main/app/ui"],
            "gsts_bridge": ["Ayaya_Miliastra_Editor-main/tools/gsts_bridge"],
            "nested_repo": ["bgm_synthesizer"],
        },
        "root_entries": root_entries,
        "manifests": existing_manifests,
        "file_counts_by_extension": dict(sorted(counts.items())) if include_counts else {},
        "notes": [
            "Python remains the business source of truth.",
            "Electron is the shell surface under tools/electron_shell.",
            "PyQt companion behavior lives under app/ui.",
            "bgm_synthesizer is a nested standalone repo boundary.",
        ],
    }


def tool_directory_tree(arguments: Mapping[str, Any]) -> dict[str, Any]:
    root = safe_resolve(arguments.get("root"))
    if not root.exists():
        raise ToolError(f"path does not exist: {_workspace_rel(root)}")
    if not root.is_dir():
        raise ToolError(f"not a directory: {_workspace_rel(root)}")

    depth = _clamp_int(arguments.get("depth"), 2, 0, 6)
    limit = _clamp_int(arguments.get("limit"), 200, 1, 2000)
    lines: list[str] = [f"{_workspace_rel(root) or '.'}/"]
    count = 0

    def visit(current: Path, level: int) -> None:
        nonlocal count
        if level >= depth or count >= limit:
            return
        try:
            entries = sorted(current.iterdir(), key=lambda item: (not item.is_dir(), item.name.lower()))
        except OSError:
            return
        for entry in entries:
            if count >= limit:
                break
            if entry.is_dir() and _should_skip_dir(entry):
                continue
            suffix = "/" if entry.is_dir() else ""
            lines.append(f"{'  ' * (level + 1)}{entry.name}{suffix}")
            count += 1
            if entry.is_dir():
                visit(entry, level + 1)

    visit(root, 0)
    truncated = count >= limit
    return {"root": _workspace_rel(root), "depth": depth, "truncated": truncated, "tree": "\n".join(lines)}


def tool_list_files(arguments: Mapping[str, Any]) -> dict[str, Any]:
    root = safe_resolve(arguments.get("root"))
    if not root.exists() or not root.is_dir():
        raise ToolError(f"not a directory: {_workspace_rel(root)}")
    globs = _as_string_list(arguments.get("glob") or arguments.get("globs"))
    limit = _clamp_int(arguments.get("limit"), 200, 1, 2000)

    files: list[str] = []
    rg_path = shutil.which("rg")
    if rg_path:
        args = [rg_path, "--files", "--hidden", *(_excluded_rg_args())]
        for pattern in globs:
            args.extend(["-g", pattern])
        result = _run_command(args, cwd=root)
        if result.returncode not in (0, 1):
            raise ToolError(result.stderr.strip() or "rg --files failed")
        for line in result.stdout.splitlines():
            if not line.strip():
                continue
            files.append(_workspace_rel((root / line).resolve()))
            if len(files) >= limit:
                break
    else:
        files = [_workspace_rel(path) for path in _iter_files_fallback(root, globs, limit)]

    return {
        "root": _workspace_rel(root),
        "glob": globs,
        "limit": limit,
        "count": len(files),
        "files": files,
        "backend": "rg" if rg_path else "os.walk",
    }


def tool_read_file(arguments: Mapping[str, Any]) -> dict[str, Any]:
    path = safe_resolve(arguments.get("path"))
    start_line = _clamp_int(arguments.get("start_line"), 1, 1, 1_000_000)
    max_lines = _clamp_int(arguments.get("max_lines"), 120, 1, 1000)
    max_chars = _clamp_int(arguments.get("max_chars"), 80_000, 1000, 500_000)
    text = _read_text(path, max_chars=max_chars)
    was_truncated_by_chars = len(text) > max_chars
    if was_truncated_by_chars:
        text = text[:max_chars]

    lines = text.splitlines()
    start_index = start_line - 1
    selected = lines[start_index : start_index + max_lines]
    numbered = [
        {"line": start_index + offset + 1, "text": line}
        for offset, line in enumerate(selected)
    ]
    return {
        "path": _workspace_rel(path),
        "start_line": start_line,
        "returned_lines": len(numbered),
        "truncated_by_line_limit": start_index + max_lines < len(lines),
        "truncated_by_char_limit": was_truncated_by_chars,
        "lines": numbered,
    }


def tool_search_text(arguments: Mapping[str, Any]) -> dict[str, Any]:
    query = str(arguments.get("query") or "")
    if not query:
        raise ToolError("query is required")
    root = safe_resolve(arguments.get("root"))
    if not root.exists() or not root.is_dir():
        raise ToolError(f"not a directory: {_workspace_rel(root)}")
    globs = _as_string_list(arguments.get("glob") or arguments.get("globs"))
    limit = _clamp_int(arguments.get("limit"), 50, 1, 500)
    fixed_strings = _as_bool(arguments.get("fixed_strings"), False)
    case_sensitive = _as_bool(arguments.get("case_sensitive"), True)

    matches: list[dict[str, Any]] = []
    rg_path = shutil.which("rg")
    if rg_path:
        args = [
            rg_path,
            "--line-number",
            "--column",
            "--no-heading",
            "--color",
            "never",
            "--hidden",
            *(_excluded_rg_args()),
        ]
        if fixed_strings:
            args.append("--fixed-strings")
        if not case_sensitive:
            args.append("--ignore-case")
        for pattern in globs:
            args.extend(["-g", pattern])
        args.extend(["--", query, "."])
        result = _run_command(args, cwd=root)
        if result.returncode not in (0, 1):
            raise ToolError(result.stderr.strip() or "rg search failed")
        for line in result.stdout.splitlines():
            parts = line.split(":", 3)
            if len(parts) != 4:
                continue
            rel_path, line_no, column_no, text = parts
            matches.append(
                {
                    "path": _workspace_rel((root / rel_path).resolve()),
                    "line": int(line_no),
                    "column": int(column_no),
                    "text": text,
                }
            )
            if len(matches) >= limit:
                break
        backend = "rg"
    else:
        flags = 0 if case_sensitive else re.IGNORECASE
        pattern = None if fixed_strings else re.compile(query, flags)
        needle = query if case_sensitive else query.lower()
        for path in _iter_files_fallback(root, globs, 20_000):
            if not _is_probably_text(path):
                continue
            try:
                lines = _read_text(path).splitlines()
            except ToolError:
                continue
            for line_index, text in enumerate(lines, start=1):
                haystack = text if case_sensitive else text.lower()
                if fixed_strings:
                    column = haystack.find(needle)
                    found = column >= 0
                    column += 1
                else:
                    match = pattern.search(text) if pattern else None
                    found = match is not None
                    column = (match.start() + 1) if match else 1
                if found:
                    matches.append(
                        {
                            "path": _workspace_rel(path),
                            "line": line_index,
                            "column": column,
                            "text": text,
                        }
                    )
                    if len(matches) >= limit:
                        return {
                            "root": _workspace_rel(root),
                            "query": query,
                            "count": len(matches),
                            "matches": matches,
                            "backend": "python",
                        }
        backend = "python"

    return {
        "root": _workspace_rel(root),
        "query": query,
        "glob": globs,
        "count": len(matches),
        "matches": matches,
        "backend": backend,
    }


def _python_symbols(path: Path, max_symbols: int) -> list[dict[str, Any]]:
    text = _read_text(path)
    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError as exc:
        raise ToolError(f"python syntax error at line {exc.lineno}: {exc.msg}") from exc

    symbols: list[dict[str, Any]] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            symbols.append({"kind": "function", "name": node.name, "line": node.lineno})
        elif isinstance(node, ast.ClassDef):
            methods = [
                child.name
                for child in node.body
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
            ][:20]
            symbols.append(
                {
                    "kind": "class",
                    "name": node.name,
                    "line": node.lineno,
                    "methods": methods,
                }
            )
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        if len(symbols) >= max_symbols:
            break
    return symbols


def _typescript_symbols(path: Path, max_symbols: int) -> list[dict[str, Any]]:
    text = _read_text(path)
    pattern = re.compile(
        r"^\s*(?:export\s+default\s+)?(?:export\s+)?"
        r"(?:(?:async\s+)?function|class|interface|type|const|let|var)\s+"
        r"([A-Za-z_$][\w$]*)",
        re.MULTILINE,
    )
    symbols: list[dict[str, Any]] = []
    for match in pattern.finditer(text):
        line = text.count("\n", 0, match.start()) + 1
        declaration = match.group(0).strip().split()[0]
        symbols.append({"kind": declaration, "name": match.group(1), "line": line})
        if len(symbols) >= max_symbols:
            break
    return symbols


def tool_symbol_overview(arguments: Mapping[str, Any]) -> dict[str, Any]:
    path = safe_resolve(arguments.get("path"))
    max_symbols = _clamp_int(arguments.get("max_symbols"), 80, 1, 500)
    suffix = path.suffix.lower()
    if suffix in {".py", ".pyi"}:
        language = "python"
        symbols = _python_symbols(path, max_symbols)
    elif suffix in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}:
        language = "typescript/javascript"
        symbols = _typescript_symbols(path, max_symbols)
    else:
        raise ToolError(f"unsupported symbol file type: {suffix or '<none>'}")
    return {
        "path": _workspace_rel(path),
        "language": language,
        "count": len(symbols),
        "symbols": symbols,
    }


def tool_git_status(arguments: Mapping[str, Any]) -> dict[str, Any]:
    root = safe_resolve(arguments.get("root"))
    limit = _clamp_int(arguments.get("limit"), 100, 1, 1000)
    untracked_mode = str(arguments.get("untracked") or "normal")
    if untracked_mode not in {"normal", "all", "no"}:
        untracked_mode = "normal"
    result = _run_command(
        ["git", "status", "--short", f"--untracked-files={untracked_mode}"],
        cwd=root,
        timeout_seconds=10,
    )
    if result.returncode != 0:
        raise ToolError(result.stderr.strip() or "git status failed")
    lines = result.stdout.splitlines()
    return {
        "root": _workspace_rel(root),
        "untracked": untracked_mode,
        "count": min(len(lines), limit),
        "truncated": len(lines) > limit,
        "lines": lines[:limit],
    }


TOOLS = {
    "project_overview": {
        "description": "Summarize workspace roots, architecture boundaries, manifests, and file counts.",
        "handler": tool_project_overview,
        "inputSchema": {
            "type": "object",
            "properties": {
                "include_counts": {"type": "boolean", "default": True},
                "max_files": {"type": "integer", "minimum": 100, "maximum": 50000, "default": 5000},
            },
            "additionalProperties": False,
        },
    },
    "directory_tree": {
        "description": "Return a shallow, filtered directory tree for a workspace path.",
        "handler": tool_directory_tree,
        "inputSchema": {
            "type": "object",
            "properties": {
                "root": {"type": "string", "description": "Workspace-relative path. Defaults to workspace root."},
                "depth": {"type": "integer", "minimum": 0, "maximum": 6, "default": 2},
                "limit": {"type": "integer", "minimum": 1, "maximum": 2000, "default": 200},
            },
            "additionalProperties": False,
        },
    },
    "list_files": {
        "description": "List files below a workspace path, optionally filtered by one or more glob patterns.",
        "handler": tool_list_files,
        "inputSchema": {
            "type": "object",
            "properties": {
                "root": {"type": "string", "description": "Workspace-relative directory. Defaults to workspace root."},
                "glob": {
                    "oneOf": [{"type": "string"}, {"type": "array", "items": {"type": "string"}}],
                    "description": "Optional ripgrep-style glob or list of globs.",
                },
                "limit": {"type": "integer", "minimum": 1, "maximum": 2000, "default": 200},
            },
            "additionalProperties": False,
        },
    },
    "read_file": {
        "description": "Read a bounded line range from a text file inside the workspace.",
        "handler": tool_read_file,
        "inputSchema": {
            "type": "object",
            "required": ["path"],
            "properties": {
                "path": {"type": "string", "description": "Workspace-relative file path."},
                "start_line": {"type": "integer", "minimum": 1, "default": 1},
                "max_lines": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 120},
                "max_chars": {"type": "integer", "minimum": 1000, "maximum": 500000, "default": 80000},
            },
            "additionalProperties": False,
        },
    },
    "search_text": {
        "description": "Search text inside the workspace using rg when available, with bounded results.",
        "handler": tool_search_text,
        "inputSchema": {
            "type": "object",
            "required": ["query"],
            "properties": {
                "query": {"type": "string"},
                "root": {"type": "string", "description": "Workspace-relative directory. Defaults to workspace root."},
                "glob": {
                    "oneOf": [{"type": "string"}, {"type": "array", "items": {"type": "string"}}],
                    "description": "Optional ripgrep-style glob or list of globs.",
                },
                "fixed_strings": {"type": "boolean", "default": False},
                "case_sensitive": {"type": "boolean", "default": True},
                "limit": {"type": "integer", "minimum": 1, "maximum": 500, "default": 50},
            },
            "additionalProperties": False,
        },
    },
    "symbol_overview": {
        "description": "List top-level Python or TypeScript/JavaScript symbols in a file.",
        "handler": tool_symbol_overview,
        "inputSchema": {
            "type": "object",
            "required": ["path"],
            "properties": {
                "path": {"type": "string", "description": "Workspace-relative source file path."},
                "max_symbols": {"type": "integer", "minimum": 1, "maximum": 500, "default": 80},
            },
            "additionalProperties": False,
        },
    },
    "git_status": {
        "description": "Show bounded git status output for a workspace directory.",
        "handler": tool_git_status,
        "inputSchema": {
            "type": "object",
            "properties": {
                "root": {"type": "string", "description": "Workspace-relative directory. Defaults to workspace root."},
                "untracked": {
                    "type": "string",
                    "enum": ["normal", "all", "no"],
                    "default": "normal",
                    "description": "How much untracked-file detail git should enumerate.",
                },
                "limit": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 100},
            },
            "additionalProperties": False,
        },
    },
}


def _tool_specs() -> list[dict[str, Any]]:
    specs = []
    for name, meta in TOOLS.items():
        specs.append(
            {
                "name": name,
                "description": meta["description"],
                "inputSchema": meta["inputSchema"],
            }
        )
    return specs


def _json_text(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2)


def _success(message_id: object, result: object) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": message_id, "result": result}


def _error(message_id: object, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": message_id, "error": {"code": code, "message": message}}


def handle_request(message: Mapping[str, Any]) -> dict[str, Any] | None:
    method = str(message.get("method") or "")
    message_id = message.get("id")
    params = message.get("params") or {}
    if not isinstance(params, Mapping):
        params = {}

    if method.startswith("notifications/"):
        return None
    if method == "initialize":
        protocol_version = str(params.get("protocolVersion") or DEFAULT_PROTOCOL_VERSION)
        return _success(
            message_id,
            {
                "protocolVersion": protocol_version,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        )
    if method == "ping":
        return _success(message_id, {})
    if method == "tools/list":
        return _success(message_id, {"tools": _tool_specs()})
    if method == "tools/call":
        tool_name = str(params.get("name") or "")
        arguments = params.get("arguments") or {}
        if not isinstance(arguments, Mapping):
            arguments = {}
        tool = TOOLS.get(tool_name)
        if tool is None:
            return _success(
                message_id,
                {
                    "content": [{"type": "text", "text": f"unknown tool: {tool_name}"}],
                    "isError": True,
                },
            )
        try:
            result = tool["handler"](arguments)
            return _success(message_id, {"content": [{"type": "text", "text": _json_text(result)}]})
        except ToolError as exc:
            return _success(
                message_id,
                {"content": [{"type": "text", "text": str(exc)}], "isError": True},
            )
        except Exception as exc:  # pragma: no cover - defensive server boundary
            return _success(
                message_id,
                {
                    "content": [{"type": "text", "text": f"internal error: {type(exc).__name__}: {exc}"}],
                    "isError": True,
                },
            )
    if method in {"resources/list", "prompts/list"}:
        key = "resources" if method == "resources/list" else "prompts"
        return _success(message_id, {key: []})
    return _error(message_id, -32601, f"method not found: {method}")


def _iter_stdio_messages() -> Iterable[dict[str, Any]]:
    stream = sys.stdin.buffer
    while True:
        first_line = stream.readline()
        if first_line == b"":
            return
        if not first_line.strip():
            continue

        lower_line = first_line.lower()
        if lower_line.startswith(b"content-length:"):
            try:
                length = int(first_line.split(b":", 1)[1].strip())
            except ValueError:
                print("invalid Content-Length header", file=sys.stderr)
                return
            while True:
                header = stream.readline()
                if header in (b"\r\n", b"\n", b""):
                    break
            payload = stream.read(length)
        else:
            payload = first_line

        try:
            decoded = payload.decode("utf-8")
            message = json.loads(decoded)
        except json.JSONDecodeError as exc:
            print(f"invalid json-rpc message: {exc}", file=sys.stderr)
            continue
        if isinstance(message, dict):
            yield message


def _write_message(message: Mapping[str, Any]) -> None:
    sys.stdout.write(json.dumps(message, ensure_ascii=False, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def main() -> int:
    for message in _iter_stdio_messages():
        response = handle_request(message)
        if response is not None:
            _write_message(response)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
