from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from shutil import which
from threading import RLock, Thread
from typing import Any, Iterable
from uuid import uuid4


GSTS_CONFIG_NAMES = {
    "gsts.config.ts",
    "gsts.config.mts",
    "gsts.config.cts",
    "gsts.config.js",
    "gsts.config.mjs",
}
SKIP_DIR_NAMES = {
    ".git",
    ".hg",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    ".vite",
    "__pycache__",
    "build",
    "dist-electron",
    "node_modules",
    "playwright-report",
    "test-results",
}
MAX_SCAN_DIRS = 1600
MAX_PROJECTS = 48
MAX_ARTIFACTS = 240
MAX_ENTRIES_PER_PROJECT = 32
MAX_ARTIFACT_DETAIL_BYTES = 64 * 1024
MAX_ARTIFACT_JSON_PARSE_BYTES = 1024 * 1024
MAX_ARTIFACT_PREVIEW_CHARS = 12000
MAX_SOURCE_DETAIL_BYTES = 64 * 1024
MAX_SOURCE_PREVIEW_CHARS = 12000


def _safe_text(value: object | None) -> str:
    return str(value or "").strip()


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _resolve_node_executable() -> str:
    candidate = which("node") or which("node.exe")
    if not candidate:
        raise RuntimeError("Node.js is required to run genshin-ts compile jobs.")
    return str(Path(candidate).resolve())


def _safe_read_json(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return payload if isinstance(payload, dict) else {}


def _path_payload(path: Path, root: Path) -> dict[str, str]:
    resolved = path.resolve()
    try:
        relative = resolved.relative_to(root.resolve()).as_posix()
    except ValueError:
        relative = resolved.as_posix()
    return {
        "path": str(resolved),
        "relative_path": relative,
    }


def _artifact_type(path: Path) -> str:
    name = path.name.lower()
    if name.endswith(".gs.ts"):
        return "gs_ts"
    if name.endswith(".gia"):
        return "gia"
    if name.endswith(".json"):
        return "ir_json"
    return "unknown"


def _json_value_summary(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        keys = [str(key) for key in value.keys()]
        summary: dict[str, Any] = {
            "format": "json",
            "top_level": "object",
            "key_count": len(keys),
            "keys": keys[:24],
        }
        for key in ("nodes", "edges", "entries", "events", "blocks"):
            item = value.get(key)
            if isinstance(item, list | dict):
                summary[f"{key}_count"] = len(item)
        return summary
    if isinstance(value, list):
        return {
            "format": "json",
            "top_level": "array",
            "item_count": len(value),
        }
    return {
        "format": "json",
        "top_level": type(value).__name__,
    }


def _source_summary(text: str) -> dict[str, Any]:
    imports = re.findall(r"^\s*import\s+(?:type\s+)?(?:[^'\"\n]+?\s+from\s+)?['\"]([^'\"]+)['\"]", text, re.MULTILINE)
    exports = re.findall(
        r"^\s*export\s+(?:default\s+)?(?:async\s+)?(?:const|function|class|type|interface|enum)\s+([A-Za-z0-9_$]+)?",
        text,
        re.MULTILINE,
    )
    return {
        "format": "typescript",
        "line_count": text.count("\n") + (1 if text else 0),
        "non_empty_lines": sum(1 for line in text.splitlines() if line.strip()),
        "import_count": len(imports),
        "imports": imports[:12],
        "export_count": len(exports),
        "exports": [item for item in exports if item][:12],
        "gsts_call_count": len(re.findall(r"\bgsts\.", text)),
        "server_symbol_count": len(re.findall(r"\bgstsServer[A-Za-z0-9_]*\b", text)),
    }


@dataclass(frozen=True)
class _DiscoveredProject:
    root: Path
    config_path: Path
    out_dir: Path
    out_dir_source: str


@dataclass(slots=True)
class GstsCompileJobState:
    job_id: str
    project_id: str
    project_name: str
    root_path: str
    config_path: str
    out_dir: str
    command: list[str]
    created_at: str
    updated_at: str
    status: str = "queued"
    mode: str = "compile-only"
    noinject: bool = True
    exit_code: int | None = None
    logs: list[str] = field(default_factory=list)
    diagnostics: list[str] = field(default_factory=list)
    artifacts: list[dict[str, Any]] = field(default_factory=list)
    error: str = ""
    worker: Thread | None = None

    def to_payload(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "project_id": self.project_id,
            "project_name": self.project_name,
            "root_path": self.root_path,
            "config_path": self.config_path,
            "out_dir": self.out_dir,
            "command": list(self.command),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "status": self.status,
            "mode": self.mode,
            "noinject": self.noinject,
            "exit_code": self.exit_code,
            "logs": list(self.logs),
            "diagnostics": list(self.diagnostics),
            "artifacts": list(self.artifacts),
            "error": self.error,
        }


class GstsReviewService:
    """Read-only discovery for the genshin-ts review surface."""

    def __init__(self, workspace_root: str | Path) -> None:
        self.workspace_root = Path(workspace_root).resolve()
        self._lock = RLock()
        self._compile_jobs: dict[str, GstsCompileJobState] = {}

    def status_payload(self) -> dict[str, Any]:
        projects = self._discover_projects()
        artifacts = self._discover_artifacts(projects)
        bridge = self._bridge_payload()
        return {
            "ok": True,
            "strategy": {
                "source_of_truth": "genshin_ts_typescript",
                "review_mode": "overlay_only_v1",
                "writeback": "disabled_v1",
                "pyqt_parallel": "preserved_companion",
                "publish_chain": [
                    "export_to_gsts_ir",
                    "run_compile_inject",
                    "tools/gsts_bridge/run_gsts_bridge.mjs",
                ],
            },
            "bridge": bridge,
            "scan": {
                "workspace_root": str(self.workspace_root),
                "scan_roots": [str(path) for path in self._scan_roots()],
                "skip_dirs": sorted(SKIP_DIR_NAMES),
                "max_scan_dirs": MAX_SCAN_DIRS,
                "max_projects": MAX_PROJECTS,
                "max_artifacts": MAX_ARTIFACTS,
            },
            "counts": {
                "projects": len(projects),
                "artifacts": len(artifacts),
            },
        }

    def projects_payload(self) -> dict[str, Any]:
        projects = [self._project_payload(project) for project in self._discover_projects()]
        return {
            "ok": True,
            "workspace_root": str(self.workspace_root),
            "scan_roots": [str(path) for path in self._scan_roots()],
            "projects": projects,
            "count": len(projects),
        }

    def artifacts_payload(self) -> dict[str, Any]:
        projects = self._discover_projects()
        artifacts = self._discover_artifacts(projects)
        return {
            "ok": True,
            "workspace_root": str(self.workspace_root),
            "artifacts": artifacts,
            "count": len(artifacts),
        }

    def artifact_detail_payload(self, artifact_id: str) -> dict[str, Any]:
        normalized = _safe_text(artifact_id)
        if not normalized:
            raise ValueError("artifact_id is required")
        projects = self._discover_projects()
        artifacts = self._discover_artifacts(projects)
        artifact = next(
            (item for item in artifacts if _safe_text(item.get("artifact_id")) == normalized),
            None,
        )
        if artifact is None:
            raise KeyError(f"unknown gsts artifact: {normalized}")
        project_by_id = {
            _safe_text(self._project_payload(project).get("project_id")): project
            for project in projects
        }
        project = project_by_id.get(_safe_text(artifact.get("project_id")))
        return {
            "ok": True,
            "workspace_root": str(self.workspace_root),
            "artifact": artifact,
            "project": self._project_payload(project) if project is not None else None,
            "detail": self._artifact_detail_payload(Path(str(artifact["path"])), artifact),
        }

    def source_detail_payload(self, project_id: str, source_id: str) -> dict[str, Any]:
        normalized_project_id = _safe_text(project_id)
        normalized_source_id = _safe_text(source_id)
        if not normalized_project_id:
            raise ValueError("project_id is required")
        if not normalized_source_id:
            raise ValueError("source_id is required")
        project = self._find_project(normalized_project_id)
        if project is None:
            raise KeyError(f"unknown gsts project: {normalized_project_id}")
        project_payload = self._project_payload(project)
        source = next(
            (entry for entry in project_payload["entries"] if _safe_text(entry.get("source_id")) == normalized_source_id),
            None,
        )
        if source is None:
            raise KeyError(f"unknown gsts source: {normalized_source_id}")
        return {
            "ok": True,
            "workspace_root": str(self.workspace_root),
            "project": project_payload,
            "source": source,
            "detail": self._source_detail_payload(Path(str(source["path"]))),
        }

    def compile_jobs_payload(self) -> dict[str, Any]:
        with self._lock:
            jobs = [job.to_payload() for job in self._compile_jobs.values()]
        jobs.sort(key=lambda item: str(item.get("created_at", "")), reverse=True)
        return {
            "ok": True,
            "jobs": jobs,
            "count": len(jobs),
        }

    def compile_job_payload(self, job_id: str) -> dict[str, Any]:
        normalized = _safe_text(job_id)
        with self._lock:
            job = self._compile_jobs.get(normalized)
            if job is None:
                raise KeyError(f"unknown gsts compile job: {normalized}")
            return {
                "ok": True,
                "job": job.to_payload(),
            }

    def start_compile_job(self, project_id: str) -> dict[str, Any]:
        normalized_project_id = _safe_text(project_id)
        if not normalized_project_id:
            raise ValueError("project_id is required")
        project = self._find_project(normalized_project_id)
        if project is None:
            raise KeyError(f"unknown gsts project: {normalized_project_id}")

        project_payload = self._project_payload(project)
        command = self._compile_command(project)
        job_id = uuid4().hex
        job = GstsCompileJobState(
            job_id=job_id,
            project_id=normalized_project_id,
            project_name=_safe_text(project_payload.get("name")) or normalized_project_id,
            root_path=str(project.root),
            config_path=str(project.config_path),
            out_dir=str(project.out_dir),
            command=command,
            created_at=_utcnow_iso(),
            updated_at=_utcnow_iso(),
        )
        worker = Thread(
            target=self._run_compile_job,
            name=f"gsts-review-compile-{job_id[:8]}",
            args=(job_id, project),
            daemon=True,
        )
        job.worker = worker
        with self._lock:
            self._compile_jobs[job_id] = job
        worker.start()
        return {
            "ok": True,
            "job": job.to_payload(),
        }

    def _find_project(self, project_id: str) -> _DiscoveredProject | None:
        normalized = _safe_text(project_id)
        if not normalized:
            return None
        for project in self._discover_projects():
            payload = self._project_payload(project)
            if _safe_text(payload.get("project_id")) == normalized:
                return project
        return None

    def _local_gsts_bin_path(self) -> Path:
        return (
            self.workspace_root
            / "tools"
            / "gsts_bridge"
            / "node_modules"
            / "genshin-ts"
            / "bin"
            / "gsts.mjs"
        ).resolve()

    def _compile_command(self, project: _DiscoveredProject) -> list[str]:
        gsts_bin = self._local_gsts_bin_path()
        if not gsts_bin.is_file():
            raise FileNotFoundError(str(gsts_bin))
        return [
            _resolve_node_executable(),
            str(gsts_bin),
            "-c",
            str(project.config_path),
            "--noinject",
        ]

    def _update_compile_job(self, job_id: str, **changes: object) -> GstsCompileJobState:
        with self._lock:
            job = self._compile_jobs[job_id]
            for key, value in changes.items():
                setattr(job, key, value)
            job.updated_at = _utcnow_iso()
            return job

    def _append_compile_log(self, job_id: str, message: str) -> None:
        text = _safe_text(message)
        if not text:
            return
        with self._lock:
            job = self._compile_jobs[job_id]
            job.logs.append(text)
            if len(job.logs) > 200:
                del job.logs[:-200]
            job.updated_at = _utcnow_iso()

    def _append_compile_diagnostic(self, job_id: str, message: str) -> None:
        text = _safe_text(message)
        if not text:
            return
        with self._lock:
            job = self._compile_jobs[job_id]
            job.diagnostics.append(text)
            if len(job.diagnostics) > 200:
                del job.diagnostics[:-200]
            job.updated_at = _utcnow_iso()

    def _run_compile_job(self, job_id: str, project: _DiscoveredProject) -> None:
        try:
            with self._lock:
                command = list(self._compile_jobs[job_id].command)
            self._update_compile_job(job_id, status="running")
            process = subprocess.Popen(
                command,
                cwd=str(project.root),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
            )

            def _read_stderr() -> None:
                if process.stderr is None:
                    return
                for raw_line in process.stderr:
                    self._append_compile_diagnostic(job_id, str(raw_line).rstrip())

            stderr_thread = Thread(
                target=_read_stderr,
                name=f"gsts-review-compile-stderr-{job_id[:8]}",
                daemon=True,
            )
            stderr_thread.start()
            try:
                if process.stdout is not None:
                    for raw_line in process.stdout:
                        self._append_compile_log(job_id, str(raw_line).rstrip())
                exit_code = int(process.wait())
            finally:
                if process.stdout is not None:
                    process.stdout.close()
                stderr_thread.join(timeout=2.0)
                if process.stderr is not None:
                    process.stderr.close()
            artifacts = self._discover_artifacts([project])
            if exit_code == 0:
                self._update_compile_job(
                    job_id,
                    status="completed",
                    exit_code=exit_code,
                    artifacts=artifacts,
                )
                return
            self._update_compile_job(
                job_id,
                status="failed",
                exit_code=exit_code,
                artifacts=artifacts,
                error=f"genshin-ts compile failed with exit code {exit_code}",
            )
        except Exception as exc:
            self._update_compile_job(job_id, status="failed", error=str(exc))

    def _artifact_detail_payload(self, path: Path, artifact: dict[str, Any]) -> dict[str, Any]:
        resolved = path.resolve()
        artifact_type = _safe_text(artifact.get("type"))
        try:
            size_bytes = resolved.stat().st_size
            with resolved.open("rb") as handle:
                raw = handle.read(MAX_ARTIFACT_DETAIL_BYTES + 1)
        except OSError as exc:
            return {
                "format": "unreadable",
                "encoding": "",
                "truncated": False,
                "preview": "",
                "preview_bytes": 0,
                "preview_characters": 0,
                "line_count": 0,
                "summary": {"error": str(exc)},
            }

        truncated = size_bytes > MAX_ARTIFACT_DETAIL_BYTES or len(raw) > MAX_ARTIFACT_DETAIL_BYTES
        raw_preview = raw[:MAX_ARTIFACT_DETAIL_BYTES]
        is_binary = b"\x00" in raw_preview[:1024]
        if is_binary:
            preview = " ".join(f"{byte:02x}" for byte in raw_preview[:256])
            summary: dict[str, Any] = {
                "format": "binary",
                "type": artifact_type,
                "hex_preview_bytes": min(len(raw_preview), 256),
            }
            return {
                "format": "binary",
                "encoding": "hex",
                "truncated": truncated,
                "preview": preview,
                "preview_bytes": len(raw_preview),
                "preview_characters": len(preview),
                "line_count": 0,
                "summary": summary,
            }

        text = raw_preview.decode("utf-8", errors="replace")
        if len(text) > MAX_ARTIFACT_PREVIEW_CHARS:
            text = text[:MAX_ARTIFACT_PREVIEW_CHARS]
            truncated = True
        line_count = text.count("\n") + (1 if text else 0)
        summary = {
            "format": "text",
            "type": artifact_type,
            "line_count": line_count,
            "non_empty_lines": sum(1 for line in text.splitlines() if line.strip()),
        }
        if artifact_type == "gs_ts":
            summary.update(
                {
                    "export_count": len(re.findall(r"\bexport\s+(?:const|function|class|type|interface)\b", text)),
                    "gsts_call_count": len(re.findall(r"\bgsts\.", text)),
                    "server_symbol_count": len(re.findall(r"\bgstsServer[A-Za-z0-9_]*\b", text)),
                }
            )
        if artifact_type == "ir_json":
            if size_bytes <= MAX_ARTIFACT_JSON_PARSE_BYTES:
                try:
                    payload = json.loads(resolved.read_text(encoding="utf-8"))
                except Exception as exc:
                    summary.update({"format": "json", "json_error": str(exc)})
                else:
                    summary.update(_json_value_summary(payload))
            else:
                summary.update({"format": "json", "json_parse": "skipped_large_file"})
        return {
            "format": summary.get("format", "text"),
            "encoding": "utf-8",
            "truncated": truncated,
            "preview": text,
            "preview_bytes": len(raw_preview),
            "preview_characters": len(text),
            "line_count": line_count,
            "summary": summary,
        }

    def _source_detail_payload(self, path: Path) -> dict[str, Any]:
        resolved = path.resolve()
        try:
            size_bytes = resolved.stat().st_size
            with resolved.open("rb") as handle:
                raw = handle.read(MAX_SOURCE_DETAIL_BYTES + 1)
        except OSError as exc:
            return {
                "format": "unreadable",
                "encoding": "",
                "truncated": False,
                "preview": "",
                "preview_bytes": 0,
                "preview_characters": 0,
                "line_count": 0,
                "summary": {"error": str(exc)},
            }
        truncated = size_bytes > MAX_SOURCE_DETAIL_BYTES or len(raw) > MAX_SOURCE_DETAIL_BYTES
        text = raw[:MAX_SOURCE_DETAIL_BYTES].decode("utf-8", errors="replace")
        if len(text) > MAX_SOURCE_PREVIEW_CHARS:
            text = text[:MAX_SOURCE_PREVIEW_CHARS]
            truncated = True
        summary = _source_summary(text)
        return {
            "format": "typescript",
            "encoding": "utf-8",
            "truncated": truncated,
            "preview": text,
            "preview_bytes": min(len(raw), MAX_SOURCE_DETAIL_BYTES),
            "preview_characters": len(text),
            "line_count": int(summary["line_count"]),
            "summary": summary,
        }

    def _bridge_payload(self) -> dict[str, Any]:
        bridge_dir = self.workspace_root / "tools" / "gsts_bridge"
        package_json_path = bridge_dir / "package.json"
        package_lock_path = bridge_dir / "package-lock.json"
        script_path = bridge_dir / "run_gsts_bridge.mjs"
        package_json = _safe_read_json(package_json_path)
        dependencies = package_json.get("dependencies")
        if not isinstance(dependencies, dict):
            dependencies = {}
        return {
            "package_dir": str(bridge_dir.resolve()),
            "script_path": str(script_path.resolve()),
            "script_exists": script_path.is_file(),
            "package_json_path": str(package_json_path.resolve()),
            "package_json_exists": package_json_path.is_file(),
            "package_lock_exists": package_lock_path.is_file(),
            "node_modules_present": (bridge_dir / "node_modules").is_dir(),
            "package_name": _safe_text(package_json.get("name")) or "gsts-bridge",
            "genshin_ts_version": _safe_text(dependencies.get("genshin-ts")),
        }

    def _scan_roots(self) -> list[Path]:
        roots = [self.workspace_root]
        parent = self.workspace_root.parent
        for sibling_name in ("genshin-ts", "genshin_ts", "genshin-ts-main"):
            sibling = (parent / sibling_name).resolve()
            if sibling.is_dir() and sibling not in roots:
                roots.append(sibling)
        return roots

    def _iter_candidate_dirs(self, root: Path, *, max_depth: int = 6) -> Iterable[Path]:
        stack: list[tuple[Path, int]] = [(root, 0)]
        visited = 0
        while stack and visited < MAX_SCAN_DIRS:
            current, depth = stack.pop()
            if current.name in SKIP_DIR_NAMES:
                continue
            visited += 1
            yield current
            if depth >= max_depth:
                continue
            try:
                children = sorted(current.iterdir(), key=lambda path: path.name.casefold(), reverse=True)
            except OSError:
                continue
            for child in children:
                if child.is_dir() and child.name not in SKIP_DIR_NAMES:
                    stack.append((child, depth + 1))

    def _iter_files(
        self,
        root: Path,
        suffixes: tuple[str, ...],
        *,
        max_depth: int = 8,
        max_files: int = MAX_ARTIFACTS,
    ) -> Iterable[Path]:
        stack: list[tuple[Path, int]] = [(root, 0)]
        yielded = 0
        while stack and yielded < max_files:
            current, depth = stack.pop()
            if current.name in SKIP_DIR_NAMES:
                continue
            try:
                children = sorted(current.iterdir(), key=lambda path: path.name.casefold(), reverse=True)
            except OSError:
                continue
            for child in children:
                if child.is_dir():
                    if depth < max_depth and child.name not in SKIP_DIR_NAMES:
                        stack.append((child, depth + 1))
                    continue
                if not child.is_file():
                    continue
                child_name = child.name.lower()
                if not child_name.endswith(suffixes):
                    continue
                yielded += 1
                yield child
                if yielded >= max_files:
                    return

    def _discover_projects(self) -> list[_DiscoveredProject]:
        projects: list[_DiscoveredProject] = []
        seen_roots: set[Path] = set()
        for scan_root in self._scan_roots():
            if not scan_root.is_dir():
                continue
            for candidate in self._iter_candidate_dirs(scan_root):
                config_path = next(
                    (candidate / name for name in sorted(GSTS_CONFIG_NAMES) if (candidate / name).is_file()),
                    None,
                )
                if config_path is None or candidate in seen_roots:
                    continue
                seen_roots.add(candidate)
                out_dir, source = self._resolve_out_dir(candidate, config_path)
                projects.append(
                    _DiscoveredProject(
                        root=candidate.resolve(),
                        config_path=config_path.resolve(),
                        out_dir=out_dir.resolve(),
                        out_dir_source=source,
                    )
                )
                if len(projects) >= MAX_PROJECTS:
                    return projects
        return projects

    def _resolve_out_dir(self, project_root: Path, config_path: Path) -> tuple[Path, str]:
        try:
            config_text = config_path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return project_root / "dist", "default"
        match = re.search(r"\boutDir\s*:\s*['\"]([^'\"]+)['\"]", config_text)
        if not match:
            return project_root / "dist", "default"
        raw_out_dir = match.group(1).strip()
        if not raw_out_dir:
            return project_root / "dist", "default"
        out_dir = Path(raw_out_dir)
        if not out_dir.is_absolute():
            out_dir = project_root / out_dir
        return out_dir, "gsts_config"

    def _project_payload(self, project: _DiscoveredProject) -> dict[str, Any]:
        package_json_path = project.root / "package.json"
        package_json = _safe_read_json(package_json_path)
        entries = self._discover_project_entries(project.root)
        root_payload = _path_payload(project.root, self.workspace_root)
        config_payload = _path_payload(project.config_path, self.workspace_root)
        out_payload = _path_payload(project.out_dir, self.workspace_root)
        project_id = root_payload["relative_path"] or project.root.name
        diagnostics = []
        if not entries:
            diagnostics.append("no_source_entries_found")
        if not project.out_dir.exists():
            diagnostics.append("out_dir_missing")
        return {
            "project_id": project_id,
            "name": _safe_text(package_json.get("name")) or project.root.name,
            "version": _safe_text(package_json.get("version")),
            "root_path": root_payload["path"],
            "relative_path": root_payload["relative_path"],
            "config_path": config_payload["path"],
            "config_relative_path": config_payload["relative_path"],
            "package_json_path": str(package_json_path.resolve()) if package_json_path.exists() else "",
            "out_dir": out_payload["path"],
            "out_dir_relative_path": out_payload["relative_path"],
            "out_dir_source": project.out_dir_source,
            "entry_count": len(entries),
            "entries": entries,
            "status": "ready" if entries else "needs_entries",
            "diagnostics": diagnostics,
        }

    def _discover_project_entries(self, project_root: Path) -> list[dict[str, Any]]:
        source_roots = [path for path in (project_root / "src", project_root / "scripts") if path.is_dir()]
        if not source_roots and project_root.is_dir():
            source_roots = [project_root]
        entries: list[dict[str, Any]] = []
        for source_root in source_roots:
            for path in self._iter_files(source_root, (".ts",), max_files=MAX_ENTRIES_PER_PROJECT):
                if path.name.endswith(".d.ts") or path.name.startswith("."):
                    continue
                payload = _path_payload(path, self.workspace_root)
                try:
                    source_id = path.resolve().relative_to(project_root.resolve()).as_posix()
                except ValueError:
                    source_id = payload["relative_path"]
                payload["source_id"] = source_id
                try:
                    stat = path.stat()
                except OSError:
                    continue
                payload["size_bytes"] = stat.st_size
                payload["modified_time"] = stat.st_mtime
                entries.append(payload)
                if len(entries) >= MAX_ENTRIES_PER_PROJECT:
                    return entries
        return entries

    def _discover_artifacts(self, projects: list[_DiscoveredProject]) -> list[dict[str, Any]]:
        artifacts: list[dict[str, Any]] = []
        for project in projects:
            if not project.out_dir.is_dir():
                continue
            for path in self._iter_files(
                project.out_dir,
                (".gs.ts", ".json", ".gia"),
                max_files=MAX_ARTIFACTS - len(artifacts),
            ):
                if len(artifacts) >= MAX_ARTIFACTS:
                    return artifacts
                artifact_type = _artifact_type(path)
                if artifact_type == "unknown":
                    continue
                payload = _path_payload(path, self.workspace_root)
                artifacts.append(
                    {
                        "artifact_id": payload["relative_path"] or payload["path"],
                        "project_id": _path_payload(project.root, self.workspace_root)["relative_path"] or project.root.name,
                        "type": artifact_type,
                        "path": payload["path"],
                        "relative_path": payload["relative_path"],
                        "size_bytes": path.stat().st_size,
                        "modified_time": path.stat().st_mtime,
                    }
                )
        return artifacts
