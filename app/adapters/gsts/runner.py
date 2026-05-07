from __future__ import annotations

import re
import subprocess
import json
from dataclasses import dataclass
from pathlib import Path
from shutil import which
from threading import Thread
from typing import Any

from .types import EventCallback, InjectJobResult, InjectRequest


_PROGRESS_LINE_RE = re.compile(r"^\[(?P<current>\d+)/(?P<total>\d+)\]\s*(?P<label>.+?)\s*$")


@dataclass(frozen=True, slots=True)
class _CliProcessResult:
    exit_code: int
    stderr_tail: list[str]


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _bridge_script_path() -> Path:
    return (_repo_root() / "tools" / "gsts_bridge" / "run_gsts_bridge.mjs").resolve()


def _resolve_node_executable() -> str:
    candidate = which("node") or which("node.exe")
    if not candidate:
        raise RuntimeError("未检测到 Node.js，请安装 Node.js 20+ 并确保 `node` 在 PATH 中。")
    return str(Path(candidate).resolve())


def _coerce_request(request: InjectRequest | dict[str, Any]) -> InjectRequest:
    if isinstance(request, InjectRequest):
        return request
    if not isinstance(request, dict):
        raise TypeError("run_compile_inject 需要 InjectRequest 或 dict 参数。")
    return InjectRequest(
        ir_path=Path(request["ir_path"]),
        mode=str(request.get("mode", "compile-inject") or "compile-inject"),
        gil_path=Path(request["gil_path"]) if request.get("gil_path") else None,
        target_id=int(request["target_id"]) if request.get("target_id") is not None else None,
        report_path=Path(request["report_path"]) if request.get("report_path") else None,
        out_gia_path=Path(request["out_gia_path"]) if request.get("out_gia_path") else None,
        cwd=Path(request["cwd"]) if request.get("cwd") else None,
    )


def _default_report_path(ir_path: Path) -> Path:
    stem = ir_path.name.removesuffix(ir_path.suffix)
    return (ir_path.parent / f"{stem}.gsts.inject.report.json").resolve()


def _default_out_gia_path(ir_path: Path) -> Path:
    stem = ir_path.name.removesuffix(ir_path.suffix)
    return (ir_path.parent / f"{stem}.gia").resolve()


def _normalize_mode(mode: str, *, has_gil: bool) -> tuple[str, str | None]:
    normalized = str(mode or "compile-inject").strip().lower() or "compile-inject"
    if normalized not in {"compile", "inject", "compile-inject"}:
        raise ValueError(f"不支持的 mode: {normalized}")
    if has_gil:
        return normalized, None
    if normalized == "compile":
        return normalized, None
    return "compile", "未提供目标 .gil，已自动降级为仅编译 .gia。"


def _emit_event(on_event: EventCallback | None, payload: dict[str, Any]) -> None:
    if callable(on_event):
        on_event(dict(payload))


def _parse_progress_line(line: str) -> tuple[int, int, str] | None:
    match = _PROGRESS_LINE_RE.match(str(line or "").strip())
    if match is None:
        return None
    current = int(match.group("current"))
    total = int(match.group("total"))
    label = match.group("label").strip()
    return current, total, label


def _run_bridge_command(
    *,
    command: list[str],
    cwd: Path,
    on_event: EventCallback | None,
) -> _CliProcessResult:
    process = subprocess.Popen(
        command,
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )

    stderr_lines: list[str] = []

    def _read_stderr() -> None:
        if process.stderr is None:
            return
        for raw_line in process.stderr:
            text = str(raw_line).rstrip()
            if not text:
                continue
            stderr_lines.append(text)

    stderr_thread = Thread(target=_read_stderr, name="gsts-bridge-stderr", daemon=True)
    stderr_thread.start()

    try:
        if process.stdout is not None:
            for raw_line in process.stdout:
                text = str(raw_line).rstrip()
                if not text:
                    continue
                parsed = _parse_progress_line(text)
                if parsed is not None:
                    current, total, label = parsed
                    _emit_event(
                        on_event,
                        {
                            "kind": "progress",
                            "current": current,
                            "total": total,
                            "label": label,
                        },
                    )
                else:
                    _emit_event(on_event, {"kind": "log", "message": text})
        exit_code = int(process.wait())
    finally:
        if process.stdout is not None:
            process.stdout.close()
        stderr_thread.join(timeout=2.0)
        if process.stderr is not None:
            process.stderr.close()

    return _CliProcessResult(
        exit_code=exit_code,
        stderr_tail=stderr_lines[-40:],
    )


def _string_list_from_payload(payload: Any) -> list[str]:
    if not isinstance(payload, list):
        return []
    result: list[str] = []
    for item in payload:
        if isinstance(item, str):
            text = item.strip()
        elif isinstance(item, dict):
            text = json.dumps(item, ensure_ascii=False, sort_keys=True)
        else:
            text = str(item).strip()
        if text:
            result.append(text)
    return result


def run_compile_inject(
    request: InjectRequest | dict[str, Any],
    on_event: EventCallback | None = None,
) -> InjectJobResult:
    """调用本地 Node bridge，完成 genshin-ts 编译与注入。"""

    normalized_request = _coerce_request(request)
    ir_path = Path(normalized_request.ir_path).resolve()
    if not ir_path.is_file():
        raise FileNotFoundError(str(ir_path))

    bridge_script = _bridge_script_path()
    if not bridge_script.is_file():
        raise FileNotFoundError(str(bridge_script))

    gil_path = Path(normalized_request.gil_path).resolve() if normalized_request.gil_path is not None else None
    report_path = (
        Path(normalized_request.report_path).resolve()
        if normalized_request.report_path is not None
        else _default_report_path(ir_path)
    )
    out_gia_path = (
        Path(normalized_request.out_gia_path).resolve()
        if normalized_request.out_gia_path is not None
        else _default_out_gia_path(ir_path)
    )
    cwd = Path(normalized_request.cwd or _repo_root()).resolve()

    effective_mode, downgrade_message = _normalize_mode(
        normalized_request.mode,
        has_gil=gil_path is not None,
    )
    if downgrade_message:
        _emit_event(on_event, {"kind": "log", "message": downgrade_message})

    command = [
        _resolve_node_executable(),
        str(bridge_script),
        "--ir",
        str(ir_path),
        "--mode",
        effective_mode,
        "--report",
        str(report_path),
        "--out-gia",
        str(out_gia_path),
    ]
    if gil_path is not None:
        command.extend(["--gil", str(gil_path)])
    if normalized_request.target_id is not None:
        command.extend(["--target-id", str(int(normalized_request.target_id))])

    cli_result = _run_bridge_command(
        command=command,
        cwd=cwd,
        on_event=on_event,
    )

    diagnostics: list[str] = []
    resolved_gia_path = out_gia_path if out_gia_path.is_file() else None
    resolved_gil_out_path = gil_path if gil_path is not None and gil_path.is_file() else None
    if report_path.is_file():
        try:
            report_payload = json.loads(report_path.read_text(encoding="utf-8"))
        except Exception as exc:  # pragma: no cover - 仅用于 bridge 报告损坏场景
            diagnostics.append(f"无法解析 bridge 报告：{exc}")
        else:
            report_gia = str(report_payload.get("gia_path", "") or "").strip()
            if report_gia:
                candidate = Path(report_gia).resolve()
                if candidate.is_file():
                    resolved_gia_path = candidate
            report_gil = str(report_payload.get("gil_out_path", "") or "").strip()
            if report_gil:
                candidate = Path(report_gil).resolve()
                if candidate.is_file():
                    resolved_gil_out_path = candidate
            diagnostics.extend(_string_list_from_payload(report_payload.get("diagnostics")))
            diagnostics.extend(_string_list_from_payload(report_payload.get("warnings")))

    if cli_result.exit_code != 0 and not diagnostics:
        diagnostics.extend(cli_result.stderr_tail[-20:])

    return InjectJobResult(
        exit_code=int(cli_result.exit_code),
        gia_path=resolved_gia_path,
        gil_out_path=resolved_gil_out_path,
        report_path=report_path if report_path.is_file() else None,
        stderr_tail=list(cli_result.stderr_tail),
        diagnostics=diagnostics,
    )
