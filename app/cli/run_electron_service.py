from __future__ import annotations

import argparse
import os
import socket
import sys
from pathlib import Path
from typing import Sequence

from engine.resources.atomic_json import atomic_write_json
from engine.utils.logging.console_sanitizer import install_ascii_safe_print
from engine.utils.workspace import init_settings_for_workspace, resolve_workspace_root

from app.runtime.services.electron_shell.app_factory import create_electron_shell_app
from app.runtime.services.electron_shell.state import ElectronShellServiceState


_DEFAULT_PORT = 17911
_PORT_ENV = "MWW_ELECTRON_SERVICE_PORT"


def _parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the local Electron shell API service.")
    parser.add_argument("--root", default="", help="Workspace root. Defaults to repository root.")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind.")
    parser.add_argument("--port", type=int, default=-1, help="Port to bind. Defaults to auto-select.")
    parser.add_argument("--ready-file", default="", help="Optional JSON file written after startup.")
    parser.add_argument("--log-level", default="warning", help="uvicorn log level.")
    return parser.parse_args(list(argv))


def _pick_port(host: str, requested_port: int) -> int:
    if requested_port > 0:
        return int(requested_port)
    env_value = str(os.environ.get(_PORT_ENV, "") or "").strip()
    preferred = int(env_value) if env_value.isdigit() else _DEFAULT_PORT
    for port in range(preferred, preferred + 64):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.05)
            if sock.connect_ex((host, int(port))) != 0:
                return int(port)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    install_ascii_safe_print()
    args = _parse_args(sys.argv[1:] if argv is None else argv)
    workspace = resolve_workspace_root(str(args.root or "").strip()) if str(args.root).strip() else resolve_workspace_root(start_paths=[Path(__file__).resolve()])
    init_settings_for_workspace(workspace_root=workspace, load_user_settings=False)

    host = str(args.host or "127.0.0.1")
    port = _pick_port(host, int(args.port))
    ready_file_text = str(args.ready_file or "").strip()
    ready_file = Path(ready_file_text).resolve() if ready_file_text else None

    state = ElectronShellServiceState(workspace)

    def _on_ready(payload: dict[str, object]) -> None:
        if ready_file is None:
            return
        atomic_write_json(
            ready_file,
            {
                **payload,
                "host": host,
                "port": int(port),
                "url": f"http://{host}:{int(port)}",
                "pid": int(os.getpid()),
            },
        )

    try:
        import uvicorn
    except ImportError as exc:  # pragma: no cover - depends on optional runtime deps
        raise RuntimeError("Missing uvicorn. Install with `pip install fastapi uvicorn httpx`.") from exc

    app = create_electron_shell_app(state, ready_callback=_on_ready)
    uvicorn.run(app, host=host, port=int(port), log_level=str(args.log_level or "warning"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
