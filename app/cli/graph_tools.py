from __future__ import annotations

"""
千星奇域工坊工具入口（CLI）。

目标：
- 源码环境支持 `python -X utf8 -m app.cli.graph_tools ...`
- 冻结环境支持 `Miliastra_Wonderland_Workshop_Tools.exe ...`
"""

import argparse
import os
import sys
from pathlib import Path
from typing import Sequence

if not __package__ and not getattr(sys, "frozen", False):
    raise SystemExit(
        "请从项目根目录使用模块方式运行：\n"
        "  python -X utf8 -m app.cli.graph_tools --help\n"
        "（不再支持通过脚本内 sys.path.insert 的方式运行）"
    )

from app.app_info import APP_DISPLAY_NAME, APP_TOOLS_EXECUTABLE_NAME
from app.cli.commands import register_all_graph_tools_commands
from engine.utils.workspace import init_settings_for_workspace, resolve_workspace_root
from engine.utils.logging.console_encoding import (
    install_utf8_streams_on_windows as _install_utf8_streams_on_windows_impl,
)


def _install_utf8_streams_on_windows() -> None:
    _install_utf8_streams_on_windows_impl(errors="replace")


def _parse_cli(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="graph_tools",
        description=f"{APP_DISPLAY_NAME} 工具入口（校验/诊断）；frozen exe: {APP_TOOLS_EXECUTABLE_NAME}",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument(
        "--root",
        dest="workspace_root",
        default="",
        help="工作区根目录（默认：源码=仓库根目录；冻结=exe 所在目录）",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)
    register_all_graph_tools_commands(subparsers)
    return parser.parse_args(list(argv))


def main(argv: Sequence[str] | None = None) -> int:
    _install_utf8_streams_on_windows()

    argv_list: Sequence[str] = sys.argv[1:] if argv is None else argv
    parsed_args = _parse_cli(argv_list)

    workspace_root_text = str(parsed_args.workspace_root).strip() if hasattr(parsed_args, "workspace_root") else ""
    workspace_root = resolve_workspace_root(
        workspace_root_text if workspace_root_text else None,
        start_paths=[Path(__file__).resolve()],
    )

    os.chdir(workspace_root)

    from engine.configs.settings import settings

    enable_info_logs = True
    if parsed_args.command in {"validate-graphs", "ui-var"} and bool(getattr(parsed_args, "output_json", False)):
        enable_info_logs = False
    settings.NODE_IMPL_LOG_VERBOSE = bool(enable_info_logs)
    init_settings_for_workspace(workspace_root=workspace_root, load_user_settings=False)

    runner = getattr(parsed_args, "_runner", None)
    if runner is None:
        raise SystemExit(f"未知命令: {parsed_args.command}")

    return int(runner(parsed_args, workspace_root))


if __name__ == "__main__":
    sys.exit(main())
