from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

if not __package__ and not getattr(sys, "frozen", False):
    raise SystemExit(
        "请从项目根目录使用模块方式运行：\n"
        "  python -X utf8 -m app.cli.inject_to_game --graph-id <graph_id>\n"
        "（不再支持通过脚本自行修改 sys.path 的方式运行）"
    )

from app.adapters.gsts.exporter import export_to_gsts_ir
from app.adapters.gsts.runner import run_compile_inject
from app.adapters.gsts.snapshot_loader import load_validated_graph_snapshot
from app.adapters.gsts.types import InjectRequest
from engine.utils.workspace import resolve_workspace_root


def _parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="inject_to_game",
    description="将千星奇域工坊节点图直接导出为 genshin-ts IR，并编译/注入到 .gil。",
    )
    parser.add_argument("--graph-id", required=True, help="节点图 graph_id。")
    parser.add_argument("--gil", default="", help="目标 .gil 文件；留空则自动退化为 compile-only。")
    parser.add_argument("--target-id", type=int, default=None, help="注入目标 graph id。")
    parser.add_argument(
        "--mode",
        choices=("compile", "inject", "compile-inject"),
        default="compile-inject",
        help="运行模式。",
    )
    parser.add_argument("--report", default="", help="bridge 报告输出路径。")
    parser.add_argument("--root", default="", help="工作区根目录；默认自动解析。")
    return parser.parse_args(list(argv))


def _print_lines(lines: list[str], *, prefix: str = "") -> None:
    for line in lines:
        text = str(line or "").rstrip()
        if text:
            print(f"{prefix}{text}")


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(sys.argv[1:] if argv is None else argv)
    workspace_root = resolve_workspace_root(str(args.root or "").strip() or None)
    gil_path = Path(args.gil).resolve() if str(args.gil or "").strip() else None
    report_path = Path(args.report).resolve() if str(args.report or "").strip() else None

    try:
        snapshot = load_validated_graph_snapshot(
            graph_id=args.graph_id,
            workspace_root=workspace_root,
            gil_path=gil_path,
            target_id=args.target_id,
        )
        export_result = export_to_gsts_ir(
            snapshot,
            gil_path=gil_path,
            target_id=args.target_id,
        )
        print(f"[adapter] IR 已导出: {export_result.ir_path}")
        print(f"[adapter] graph_id_int: {export_result.graph_id_int}")

        inject_result = run_compile_inject(
            InjectRequest(
                ir_path=export_result.ir_path,
                mode=str(args.mode),
                gil_path=gil_path,
                target_id=args.target_id,
                report_path=report_path,
                cwd=workspace_root,
            ),
            on_event=lambda event: print(str(event.get("message") or "").rstrip())
            if str(event.get("kind") or "") == "log"
            else None,
        )
    except Exception as exc:
        print(f"[adapter][error] {exc}", file=sys.stderr)
        return 1

    if inject_result.report_path is not None:
        print(f"[adapter] report: {inject_result.report_path}")
    if inject_result.gia_path is not None:
        print(f"[adapter] gia: {inject_result.gia_path}")
    if inject_result.gil_out_path is not None:
        print(f"[adapter] gil: {inject_result.gil_out_path}")
    if inject_result.diagnostics:
        _print_lines(inject_result.diagnostics, prefix="[adapter][diag] ")
    if inject_result.exit_code != 0 and inject_result.stderr_tail:
        _print_lines(inject_result.stderr_tail[-20:], prefix="[adapter][stderr] ")
    return int(inject_result.exit_code)


if __name__ == "__main__":
    raise SystemExit(main())
