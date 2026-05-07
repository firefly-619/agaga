from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import Any, Callable

from .state import ElectronShellServiceState

_FASTAPI_IMPORT_ERROR: ImportError | None = None

try:
    from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
    from fastapi.middleware.cors import CORSMiddleware
except ImportError as exc:  # pragma: no cover - depends on optional runtime deps
    FastAPI = None  # type: ignore[assignment]
    HTTPException = None  # type: ignore[assignment]
    CORSMiddleware = None  # type: ignore[assignment]

    class WebSocket:  # pragma: no cover - fallback stub for annotations
        query_params: Any

    class WebSocketDisconnect(Exception):  # pragma: no cover - fallback stub for annotations
        pass

    _FASTAPI_IMPORT_ERROR = exc


def create_electron_shell_app(
    state: ElectronShellServiceState,
    *,
    ready_callback: Callable[[dict[str, Any]], None] | None = None,
):
    if _FASTAPI_IMPORT_ERROR is not None or FastAPI is None or HTTPException is None or CORSMiddleware is None:
        raise RuntimeError(
            "Electron shell service requires fastapi and uvicorn. Install them with "
            "`pip install fastapi uvicorn httpx`."
        ) from _FASTAPI_IMPORT_ERROR

    @asynccontextmanager
    async def _lifespan(_app: FastAPI):
        payload = {
            "ok": True,
            "workspace_root": str(state.workspace_root),
        }
        state.event_broker.publish("service.http.ready", payload)
        if callable(ready_callback):
            ready_callback(dict(payload))
        yield

    app = FastAPI(title="Miliastra Electron Shell API", version="0.1.0", lifespan=_lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def _raise_http(exc: Exception) -> None:
        if isinstance(exc, KeyError):
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        if isinstance(exc, ValueError):
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.get("/health")
    async def health() -> dict[str, Any]:
        return {
            "ok": True,
            "service": "electron_shell",
            "workspace_root": str(state.workspace_root),
        }

    @app.get("/api/v1/session")
    async def get_session() -> dict[str, Any]:
        return state.session_payload()

    @app.post("/api/v1/session/package")
    async def set_session_package(body: dict[str, Any]) -> dict[str, Any]:
        try:
            return state.set_current_package(str(body.get("package_id", "") or ""))
        except Exception as exc:
            _raise_http(exc)

    @app.post("/api/v1/session/mode")
    async def set_session_mode(body: dict[str, Any]) -> dict[str, Any]:
        try:
            return state.set_current_mode(str(body.get("mode", "") or ""))
        except Exception as exc:
            _raise_http(exc)

    @app.get("/api/v1/resources")
    async def get_resources() -> dict[str, Any]:
        return {
            "ok": True,
            "session": state.session_payload(),
            "summary": state.resource_summary_payload()["summary"],
            "graphs": state.graph_items_payload()["items"],
        }

    @app.get("/api/v1/resources/summary")
    async def get_resource_summary() -> dict[str, Any]:
        return state.resource_summary_payload()

    @app.get("/api/v1/resources/items")
    async def get_resource_items(kind: str) -> dict[str, Any]:
        try:
            return state.resource_items_payload(kind)
        except Exception as exc:
            _raise_http(exc)

    @app.get("/api/v1/resources/graphs")
    async def get_graph_items() -> dict[str, Any]:
        return state.graph_items_payload()

    @app.get("/api/v1/graphs/{graph_id}/document")
    async def get_graph_document(graph_id: str) -> dict[str, Any]:
        try:
            return state.graph_document_payload(graph_id)
        except Exception as exc:
            _raise_http(exc)

    @app.post("/api/v1/graphs/{graph_id}/focus")
    async def focus_graph(graph_id: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            return state.focus_graph_payload(graph_id, body)
        except Exception as exc:
            _raise_http(exc)

    @app.put("/api/v1/graphs/{graph_id}/document")
    async def save_graph_document(graph_id: str, body: dict[str, Any]) -> dict[str, Any]:
        try:
            return state.save_graph_document_payload(graph_id, body)
        except Exception as exc:
            _raise_http(exc)

    @app.post("/api/v1/graphs/{graph_id}/auto-layout")
    async def auto_layout_graph_document(graph_id: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            return state.auto_layout_graph_payload(graph_id, body)
        except Exception as exc:
            _raise_http(exc)

    @app.get("/api/v1/graphs/{graph_id}/node-catalog")
    async def get_graph_node_catalog(graph_id: str) -> dict[str, Any]:
        try:
            return state.graph_node_catalog_payload(graph_id)
        except Exception as exc:
            _raise_http(exc)

    @app.get("/api/v1/inspectors")
    async def get_inspectors() -> dict[str, Any]:
        return state.inspectors_payload()

    @app.get("/api/v1/inspectors/graph")
    async def get_graph_inspector(graph_id: str) -> dict[str, Any]:
        try:
            return state.inspect_graph_payload(graph_id)
        except Exception as exc:
            _raise_http(exc)

    @app.get("/api/v1/validation")
    async def get_validation() -> dict[str, Any]:
        return state.validation_overview_payload()

    @app.get("/api/v1/migration/status")
    async def get_migration_status() -> dict[str, Any]:
        return state.migration_status_payload()

    @app.get("/api/v1/gsts/status")
    async def get_gsts_review_status() -> dict[str, Any]:
        return state.gsts_review_status_payload()

    @app.get("/api/v1/gsts/projects")
    async def get_gsts_review_projects() -> dict[str, Any]:
        return state.gsts_review_projects_payload()

    @app.get("/api/v1/gsts/source-detail")
    async def get_gsts_source_detail(project_id: str, source_id: str) -> dict[str, Any]:
        try:
            return state.gsts_source_detail_payload(project_id, source_id)
        except Exception as exc:
            _raise_http(exc)

    @app.get("/api/v1/gsts/artifacts")
    async def get_gsts_review_artifacts() -> dict[str, Any]:
        return state.gsts_review_artifacts_payload()

    @app.get("/api/v1/gsts/artifacts/{artifact_id:path}")
    async def get_gsts_artifact_detail(artifact_id: str) -> dict[str, Any]:
        try:
            return state.gsts_artifact_detail_payload(artifact_id)
        except Exception as exc:
            _raise_http(exc)

    @app.get("/api/v1/gsts/compile/jobs")
    async def get_gsts_compile_jobs() -> dict[str, Any]:
        return state.gsts_compile_jobs_payload()

    @app.get("/api/v1/gsts/compile/jobs/{job_id}")
    async def get_gsts_compile_job(job_id: str) -> dict[str, Any]:
        try:
            return state.gsts_compile_job_payload(job_id)
        except Exception as exc:
            _raise_http(exc)

    @app.post("/api/v1/gsts/compile/jobs")
    async def start_gsts_compile_job(body: dict[str, Any]) -> dict[str, Any]:
        try:
            return state.start_gsts_compile_job(str(body.get("project_id", "") or ""))
        except Exception as exc:
            _raise_http(exc)

    @app.get("/api/v1/validation/graph")
    async def get_graph_validation(graph_id: str) -> dict[str, Any]:
        try:
            return state.validate_graph_payload(graph_id)
        except Exception as exc:
            _raise_http(exc)

    @app.get("/api/v1/graphs/{graph_id}/validation")
    async def get_graph_validation_by_id(graph_id: str) -> dict[str, Any]:
        try:
            return state.validate_graph_payload(graph_id)
        except Exception as exc:
            _raise_http(exc)

    @app.get("/api/v1/publish")
    async def get_publish_overview() -> dict[str, Any]:
        return state.publish_overview_payload()

    @app.get("/api/v1/publish/jobs")
    async def get_publish_jobs() -> dict[str, Any]:
        return state.publish_jobs_payload()

    @app.get("/api/v1/publish/jobs/{job_id}")
    async def get_publish_job(job_id: str) -> dict[str, Any]:
        try:
            return state.publish_job_payload(job_id)
        except Exception as exc:
            _raise_http(exc)

    @app.post("/api/v1/publish/jobs")
    async def start_publish_job(body: dict[str, Any]) -> dict[str, Any]:
        try:
            return state.start_publish_job(
                graph_id=str(body.get("graph_id", "") or ""),
                mode=str(body.get("mode", "compile-inject") or "compile-inject"),
                gil_path=body.get("gil_path"),
                target_id=int(body["target_id"]) if body.get("target_id") is not None else None,
            )
        except Exception as exc:
            _raise_http(exc)

    @app.get("/api/v1/monitor")
    async def get_monitor() -> dict[str, Any]:
        return state.monitor_payload()

    @app.get("/api/v1/tools")
    async def get_tools() -> dict[str, Any]:
        return state.tools_payload()

    @app.post("/api/v1/tools/open")
    async def open_tool(body: dict[str, Any]) -> dict[str, Any]:
        try:
            return state.open_tool(str(body.get("tool_id", "") or ""))
        except Exception as exc:
            _raise_http(exc)

    @app.websocket("/ws/events")
    async def ws_events(websocket: WebSocket) -> None:
        after_event_id = int(websocket.query_params.get("after_event_id", "0") or "0")
        await websocket.accept()
        try:
            while True:
                event = await asyncio.to_thread(
                    state.event_broker.wait_for_next,
                    after_event_id,
                    1.0,
                )
                if event is None:
                    await websocket.send_json(
                        {
                            "topic": "service.heartbeat",
                            "payload": {"after_event_id": after_event_id},
                        }
                    )
                    continue
                after_event_id = int(event.get("event_id", after_event_id))
                await websocket.send_json(event)
        except WebSocketDisconnect:
            return

    return app
