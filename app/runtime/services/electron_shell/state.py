from __future__ import annotations

import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock, Thread
from typing import Any
from uuid import uuid4

from app.adapters.gsts.exporter import export_to_gsts_ir
from app.adapters.gsts.runner import run_compile_inject
from app.adapters.gsts.snapshot_loader import load_validated_graph_snapshot
from app.adapters.gsts.types import InjectRequest
from app.models.view_modes import VIEW_MODE_CONFIG
from app.runtime.services.electron_shell.events import EventBroker
from app.runtime.services.electron_shell.gsts_review import GstsReviewService
from app.runtime.services.graph_data_service import get_shared_graph_data_service
from app.ui.controllers.ui_pages_browser import EFFECT_PREVIEW_URL
from app.ui.workbench.bridge import UiWorkbenchBridge
from engine import get_node_registry, validate_graph_model
from engine.configs.resource_types import ResourceType
from engine.graph.models.graph_model import GraphModel
from engine.layout import LayoutService
from engine.layout.utils.augmented_layout_merge import apply_augmented_layout_merge
from engine.nodes import get_canonical_node_def_key
from engine.resources import GlobalResourceView, PackageView, build_resource_index_context
from engine.utils.workspace import ensure_settings_workspace_root
from engine.utils.graph.graph_utils import is_flow_port_name
from engine.validate.graph_validation_orchestrator import (
    ValidateGraphsOrchestrationOptions,
    collect_validate_graphs_engine_issues,
)
from engine.validate.issue import EngineIssue
from app.codegen import ExecutableCodeGenerator


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_text(value: object | None) -> str:
    return str(value or "").strip()


def _safe_float(value: object | None) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = _safe_text(value)
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _safe_bool(value: object | None) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    text = _safe_text(value).lower()
    return text in {"1", "true", "yes", "on"}


def _empty_graph_selection() -> dict[str, Any]:
    return {
        "node_ids": [],
        "edge_ids": [],
        "focus_node_id": "",
        "focus_edge_id": "",
    }


@dataclass(slots=True)
class PublishJobState:
    job_id: str
    graph_id: str
    mode: str
    created_at: str
    updated_at: str
    status: str = "queued"
    target_id: int | None = None
    gil_path: str = ""
    ir_path: str = ""
    gia_path: str = ""
    gil_out_path: str = ""
    report_path: str = ""
    diagnostics: list[str] = field(default_factory=list)
    logs: list[str] = field(default_factory=list)
    error: str = ""
    worker: Thread | None = None

    def to_payload(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "graph_id": self.graph_id,
            "mode": self.mode,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "status": self.status,
            "target_id": self.target_id,
            "gil_path": self.gil_path,
            "ir_path": self.ir_path,
            "gia_path": self.gia_path,
            "gil_out_path": self.gil_out_path,
            "report_path": self.report_path,
            "diagnostics": list(self.diagnostics),
            "logs": list(self.logs),
            "error": self.error,
        }


@dataclass(slots=True)
class GraphFocusRequest:
    graph_id: str
    node_id: str = ""
    edge_id: str = ""
    source_node_id: str = ""
    target_node_id: str = ""
    package_id: str = ""
    origin: str = "workspace"
    source_mode: str = ""
    read_only: bool = False

    @classmethod
    def from_mapping(cls, graph_id: str, payload: dict[str, object] | None) -> "GraphFocusRequest":
        body = payload if isinstance(payload, dict) else {}
        return cls(
            graph_id=_safe_text(graph_id) or _safe_text(body.get("graph_id")),
            node_id=_safe_text(body.get("node_id")) or _safe_text(body.get("focus_node_id")),
            edge_id=_safe_text(body.get("edge_id")),
            source_node_id=_safe_text(body.get("source_node_id")),
            target_node_id=_safe_text(body.get("target_node_id")),
            package_id=_safe_text(body.get("package_id")),
            origin=_safe_text(body.get("origin")) or "workspace",
            source_mode=_safe_text(body.get("source_mode")),
            read_only=_safe_bool(body.get("read_only")),
        )

    def to_payload(self) -> dict[str, Any]:
        return {
            "graph_id": self.graph_id,
            "node_id": self.node_id,
            "edge_id": self.edge_id,
            "source_node_id": self.source_node_id,
            "target_node_id": self.target_node_id,
            "package_id": self.package_id,
            "origin": self.origin,
            "source_mode": self.source_mode,
            "read_only": self.read_only,
        }


@dataclass(slots=True)
class GraphEditorViewState:
    selection: dict[str, Any] = field(default_factory=_empty_graph_selection)
    viewport: dict[str, float] = field(
        default_factory=lambda: {"x": 0.0, "y": 0.0, "zoom": 1.0}
    )
    origin: str = ""
    source_mode: str = ""
    read_only: bool = False

    def to_payload(self) -> dict[str, Any]:
        return {
            "selection": {
                "node_ids": list(self.selection.get("node_ids", [])),
                "edge_ids": list(self.selection.get("edge_ids", [])),
                "focus_node_id": _safe_text(self.selection.get("focus_node_id")),
                "focus_edge_id": _safe_text(self.selection.get("focus_edge_id")),
            },
            "viewport": {
                "x": float(self.viewport.get("x", 0.0)),
                "y": float(self.viewport.get("y", 0.0)),
                "zoom": float(self.viewport.get("zoom", 1.0)),
            },
            "origin": self.origin,
            "source_mode": self.source_mode,
            "read_only": self.read_only,
        }


class _WorkbenchPackageControllerProxy:
    def __init__(self, state: "ElectronShellServiceState") -> None:
        self._state = state

    @property
    def current_package_id(self) -> str:
        return self._state.current_package_id

    @property
    def current_package(self) -> object:
        return self._state.get_current_package_view()

    @property
    def resource_manager(self) -> object:
        return self._state.resource_manager


class _WorkbenchMainWindowProxy:
    def __init__(self, state: "ElectronShellServiceState") -> None:
        self.package_controller = _WorkbenchPackageControllerProxy(state)


class ElectronShellServiceState:
    def __init__(self, workspace_root: str | Path) -> None:
        self.workspace_root = ensure_settings_workspace_root(
            explicit_root=workspace_root,
            start_paths=[Path(__file__).resolve()],
            load_user_settings=False,
        ).resolve()
        self.gsts_review = GstsReviewService(self.workspace_root)
        self.node_registry = get_node_registry(self.workspace_root, include_composite=True)
        self.node_library = self.node_registry.get_library()
        self.graph_code_generator = ExecutableCodeGenerator(self.workspace_root, self.node_library)
        self.resource_manager, self.package_index_manager = build_resource_index_context(
            self.workspace_root,
            init_settings_first=False,
            graph_code_generator=self.graph_code_generator,
        )
        self.graph_data_service = get_shared_graph_data_service(
            self.resource_manager,
            self.package_index_manager,
        )
        self.event_broker = EventBroker()
        self._lock = RLock()
        self._publish_jobs: dict[str, PublishJobState] = {}
        self._graph_editor_views: dict[str, GraphEditorViewState] = {}
        self._current_mode = "template"
        self._current_package_id = self._resolve_initial_package_id()
        self._package_view_cache: dict[str, object] = {}
        self._builtin_bridge: UiWorkbenchBridge | None = None
        self._apply_package_scope(self._current_package_id)
        self.event_broker.publish(
            "service.ready",
            {
                "workspace_root": str(self.workspace_root),
                "current_package_id": self._current_package_id,
                "current_mode": self._current_mode,
            },
        )

    @property
    def current_mode(self) -> str:
        return self._current_mode

    @property
    def current_package_id(self) -> str:
        return self._current_package_id

    def _resolve_initial_package_id(self) -> str:
        last_opened = _safe_text(self.package_index_manager.get_last_opened_package())
        if last_opened == "global_view":
            return last_opened
        packages = self.package_index_manager.list_packages()
        package_ids = [_safe_text(item.get("package_id")) for item in packages if isinstance(item, dict)]
        package_ids = [item for item in package_ids if item]
        if last_opened and last_opened in package_ids:
            return last_opened
        if package_ids:
            return package_ids[0]
        return "global_view"

    def _apply_package_scope(self, package_id: str) -> None:
        normalized = _safe_text(package_id) or "global_view"
        if normalized == "global_view":
            self.resource_manager.rebuild_index(active_package_id=None)
        else:
            self.resource_manager.rebuild_index(active_package_id=normalized)
            self.package_index_manager.invalidate_package_index_cache(normalized)
        self._package_view_cache.clear()

    def get_current_package_view(self) -> object:
        return self.get_package_view(self._current_package_id)

    def get_package_view(self, package_id: str) -> object:
        normalized = _safe_text(package_id) or "global_view"
        with self._lock:
            cached = self._package_view_cache.get(normalized)
            if cached is not None:
                return cached
            if normalized == "global_view":
                view = GlobalResourceView(self.resource_manager)
            else:
                package_index = self.package_index_manager.load_package_index(normalized)
                if package_index is None:
                    raise KeyError(f"unknown package_id: {normalized}")
                view = PackageView(package_index, self.resource_manager)
            self._package_view_cache[normalized] = view
            return view

    def set_current_package(self, package_id: str) -> dict[str, Any]:
        normalized = _safe_text(package_id) or "global_view"
        if normalized != "global_view":
            available = {
                _safe_text(item.get("package_id"))
                for item in self.package_index_manager.list_packages()
                if isinstance(item, dict)
            }
            if normalized not in available:
                raise KeyError(f"unknown package_id: {normalized}")

        with self._lock:
            if normalized == self._current_package_id:
                return self.session_payload()
            self._apply_package_scope(normalized)
            self._current_package_id = normalized
            self.package_index_manager.set_last_opened_package(normalized)

        payload = self.session_payload()
        self.event_broker.publish("session.package.changed", payload)
        return payload

    def set_current_mode(self, mode: str) -> dict[str, Any]:
        normalized = _safe_text(mode) or "template"
        with self._lock:
            self._current_mode = normalized
        payload = self.session_payload()
        self.event_broker.publish("session.mode.changed", payload)
        return payload

    def _current_package_name(self) -> str:
        package_id = self._current_package_id
        if package_id == "global_view":
            return "<共享资源>"
        package_info = self.package_index_manager.get_package_info(package_id)
        if isinstance(package_info, dict):
            name = _safe_text(package_info.get("name"))
            if name:
                return name
        return package_id

    def list_package_payloads(self) -> list[dict[str, Any]]:
        result = [
            {
                "package_id": "global_view",
                "name": "<共享资源>",
                "description": "仅浏览共享根目录中的资源",
                "is_global_view": True,
            }
        ]
        for item in self.package_index_manager.list_packages():
            if not isinstance(item, dict):
                continue
            package_id = _safe_text(item.get("package_id"))
            if not package_id:
                continue
            result.append(
                {
                    "package_id": package_id,
                    "name": _safe_text(item.get("name")) or package_id,
                    "description": _safe_text(item.get("description")),
                    "updated_at": _safe_text(item.get("updated_at")),
                    "is_global_view": False,
                }
            )
        return result

    def session_payload(self) -> dict[str, Any]:
        return {
            "ok": True,
            "workspace_root": str(self.workspace_root),
            "current_package_id": self._current_package_id,
            "current_package_name": self._current_package_name(),
            "current_mode": self._current_mode,
            "packages": self.list_package_payloads(),
            "available_modes": [
                {
                    "id": mode.to_string(),
                    "index": int(mode.value),
                    "label": getattr(config, "display_name", mode.to_string()),
                }
                for mode, config in VIEW_MODE_CONFIG.items()
            ],
        }

    def _list_resource_ids(self, resource_type: ResourceType) -> list[str]:
        values = self.resource_manager.list_resources(resource_type)
        return sorted([_safe_text(item) for item in values if _safe_text(item)], key=str.casefold)

    def resource_summary_payload(self) -> dict[str, Any]:
        summary = {
            "templates": len(self._list_resource_ids(ResourceType.TEMPLATE)),
            "instances": len(self._list_resource_ids(ResourceType.INSTANCE)),
            "graphs": len(self._list_resource_ids(ResourceType.GRAPH)),
            "player_templates": len(self._list_resource_ids(ResourceType.PLAYER_TEMPLATE)),
            "player_classes": len(self._list_resource_ids(ResourceType.PLAYER_CLASS)),
            "skills": len(self._list_resource_ids(ResourceType.SKILL)),
            "items": len(self._list_resource_ids(ResourceType.ITEM)),
            "signals": len(self._list_resource_ids(ResourceType.SIGNAL)),
            "ui_layouts": len(self._list_resource_ids(ResourceType.UI_LAYOUT)),
        }
        return {
            "ok": True,
            "current_package_id": self._current_package_id,
            "current_package_name": self._current_package_name(),
            "summary": summary,
        }

    def graph_items_payload(self) -> dict[str, Any]:
        items: list[dict[str, Any]] = []
        for graph_id in self._list_resource_ids(ResourceType.GRAPH):
            metadata = self.resource_manager.load_graph_metadata(graph_id) or {}
            owner_root = _safe_text(
                self.package_index_manager.get_resource_owner_root_id(
                    resource_type="graph",
                    resource_id=graph_id,
                )
            )
            items.append(
                {
                    "graph_id": graph_id,
                    "name": _safe_text(metadata.get("name")) or graph_id,
                    "graph_type": _safe_text(metadata.get("graph_type")) or "server",
                    "description": _safe_text(metadata.get("description")),
                    "folder_path": _safe_text(metadata.get("folder_path")),
                    "owner_root": owner_root,
                    "is_shared": owner_root == "shared",
                    "modified_time": metadata.get("modified_time"),
                }
            )
        return {
            "ok": True,
            "current_package_id": self._current_package_id,
            "items": items,
        }

    def _graph_file_mtime(self, graph_id: str) -> float | None:
        graph_id_text = _safe_text(graph_id)
        if not graph_id_text:
            return None
        resource_paths = self.resource_manager.list_resource_file_paths(ResourceType.GRAPH)
        graph_file = resource_paths.get(graph_id_text)
        if graph_file is None or not graph_file.exists():
            return None
        return float(graph_file.stat().st_mtime)

    def _graph_file_path(self, graph_id: str) -> Path | None:
        graph_id_text = _safe_text(graph_id)
        if not graph_id_text:
            return None
        resource_paths = self.resource_manager.list_resource_file_paths(ResourceType.GRAPH)
        graph_file = resource_paths.get(graph_id_text)
        if graph_file is None or not graph_file.exists():
            return None
        return graph_file.resolve()

    def _sanitize_graph_selection(
        self,
        document: dict[str, Any],
        selection: dict[str, Any] | None,
    ) -> dict[str, Any]:
        node_ids = {
            _safe_text(item.get("id"))
            for item in document.get("nodes", [])
            if isinstance(item, dict) and _safe_text(item.get("id"))
        }
        edge_by_id = {
            _safe_text(item.get("id")): item
            for item in document.get("edges", [])
            if isinstance(item, dict) and _safe_text(item.get("id"))
        }
        raw = selection if isinstance(selection, dict) else {}
        clean_node_ids = [
            _safe_text(item)
            for item in raw.get("node_ids", [])
            if _safe_text(item) in node_ids
        ]
        clean_edge_ids = [
            _safe_text(item)
            for item in raw.get("edge_ids", [])
            if _safe_text(item) in edge_by_id
        ]
        focus_node_id = _safe_text(raw.get("focus_node_id"))
        focus_edge_id = _safe_text(raw.get("focus_edge_id"))

        if focus_edge_id and focus_edge_id in edge_by_id:
            edge_payload = edge_by_id[focus_edge_id]
            clean_edge_ids = [focus_edge_id]
            clean_node_ids = [
                node_id
                for node_id in (
                    _safe_text(edge_payload.get("src_node")),
                    _safe_text(edge_payload.get("dst_node")),
                )
                if node_id in node_ids
            ]
            focus_node_id = ""
        elif focus_node_id and focus_node_id in node_ids:
            clean_node_ids = [focus_node_id]
            clean_edge_ids = []
            focus_edge_id = ""
        else:
            focus_node_id = ""
            focus_edge_id = ""

        return {
            "node_ids": clean_node_ids,
            "edge_ids": clean_edge_ids,
            "focus_node_id": focus_node_id,
            "focus_edge_id": focus_edge_id,
        }

    def _focus_viewport_for_selection(
        self,
        document: dict[str, Any],
        selection: dict[str, Any],
    ) -> dict[str, float]:
        focus_node_id = _safe_text(selection.get("focus_node_id"))
        focus_edge_id = _safe_text(selection.get("focus_edge_id"))
        nodes_by_id = {
            _safe_text(item.get("id")): item
            for item in document.get("nodes", [])
            if isinstance(item, dict) and _safe_text(item.get("id"))
        }
        edges_by_id = {
            _safe_text(item.get("id")): item
            for item in document.get("edges", [])
            if isinstance(item, dict) and _safe_text(item.get("id"))
        }

        if focus_node_id and focus_node_id in nodes_by_id:
            target = nodes_by_id[focus_node_id]
            pos = target.get("pos")
            x_val = _safe_float(pos[0]) if isinstance(pos, (list, tuple)) and len(pos) >= 2 else None
            y_val = _safe_float(pos[1]) if isinstance(pos, (list, tuple)) and len(pos) >= 2 else None
            if x_val is not None and y_val is not None:
                return {
                    "x": round(-float(x_val) + 220.0, 3),
                    "y": round(-float(y_val) + 150.0, 3),
                    "zoom": 0.95,
                }

        if focus_edge_id and focus_edge_id in edges_by_id:
            edge_payload = edges_by_id[focus_edge_id]
            src_node = nodes_by_id.get(_safe_text(edge_payload.get("src_node")))
            dst_node = nodes_by_id.get(_safe_text(edge_payload.get("dst_node")))
            positions: list[tuple[float, float]] = []
            for node_payload in (src_node, dst_node):
                if not isinstance(node_payload, dict):
                    continue
                pos = node_payload.get("pos")
                if not isinstance(pos, (list, tuple)) or len(pos) < 2:
                    continue
                x_val = _safe_float(pos[0])
                y_val = _safe_float(pos[1])
                if x_val is None or y_val is None:
                    continue
                positions.append((float(x_val), float(y_val)))
            if positions:
                center_x = sum(item[0] for item in positions) / len(positions)
                center_y = sum(item[1] for item in positions) / len(positions)
                return {
                    "x": round(-center_x + 220.0, 3),
                    "y": round(-center_y + 150.0, 3),
                    "zoom": 0.86,
                }

        return self._build_graph_viewport(document)

    def _resolve_focus_selection(
        self,
        document: dict[str, Any],
        request: GraphFocusRequest,
    ) -> dict[str, Any]:
        nodes_by_id = {
            _safe_text(item.get("id")): item
            for item in document.get("nodes", [])
            if isinstance(item, dict) and _safe_text(item.get("id"))
        }
        edges = [
            item
            for item in document.get("edges", [])
            if isinstance(item, dict) and _safe_text(item.get("id"))
        ]
        edges_by_id = {_safe_text(item.get("id")): item for item in edges}

        if request.edge_id:
            edge_payload = edges_by_id.get(request.edge_id)
            if edge_payload is None:
                raise ValueError(f"unknown edge target: {request.edge_id}")
            return self._sanitize_graph_selection(
                document,
                {
                    "edge_ids": [request.edge_id],
                    "focus_edge_id": request.edge_id,
                },
            )

        if request.source_node_id and request.target_node_id:
            for edge_payload in edges:
                if (
                    _safe_text(edge_payload.get("src_node")) == request.source_node_id
                    and _safe_text(edge_payload.get("dst_node")) == request.target_node_id
                ):
                    edge_id = _safe_text(edge_payload.get("id"))
                    return self._sanitize_graph_selection(
                        document,
                        {
                            "edge_ids": [edge_id],
                            "focus_edge_id": edge_id,
                        },
                    )
            raise ValueError(
                f"unknown edge target: {request.source_node_id} -> {request.target_node_id}"
            )

        if request.node_id:
            if request.node_id not in nodes_by_id:
                raise ValueError(f"unknown node target: {request.node_id}")
            return self._sanitize_graph_selection(
                document,
                {
                    "node_ids": [request.node_id],
                    "focus_node_id": request.node_id,
                },
            )

        return _empty_graph_selection()

    def _resolve_graph_editor_view_state(
        self,
        graph_id: str,
        document: dict[str, Any],
        *,
        request: GraphFocusRequest | None = None,
    ) -> GraphEditorViewState:
        stored = self._graph_editor_views.get(graph_id)
        if request is not None:
            selection = self._resolve_focus_selection(document, request)
            viewport = self._focus_viewport_for_selection(document, selection)
            return GraphEditorViewState(
                selection=selection,
                viewport=viewport,
                origin=request.origin,
                source_mode=request.source_mode,
                read_only=request.read_only,
            )

        if stored is not None:
            selection = self._sanitize_graph_selection(document, stored.selection)
            viewport = (
                self._focus_viewport_for_selection(document, selection)
                if _safe_text(selection.get("focus_node_id")) or _safe_text(selection.get("focus_edge_id"))
                else {
                    "x": float(stored.viewport.get("x", 0.0)),
                    "y": float(stored.viewport.get("y", 0.0)),
                    "zoom": float(stored.viewport.get("zoom", 1.0)),
                }
            )
            return GraphEditorViewState(
                selection=selection,
                viewport=viewport,
                origin=stored.origin,
                source_mode=stored.source_mode,
                read_only=stored.read_only,
            )

        return GraphEditorViewState(
            selection=_empty_graph_selection(),
            viewport=self._build_graph_viewport(document),
        )

    def _store_graph_editor_view_state(self, graph_id: str, state: GraphEditorViewState) -> None:
        self._graph_editor_views[_safe_text(graph_id)] = state

    def _load_graph_for_document(self, graph_id: str):
        graph_id_text = _safe_text(graph_id)
        if not graph_id_text:
            raise ValueError("graph_id is required")
        payload = self.graph_data_service.load_graph_payload(graph_id_text)
        if payload.error:
            raise RuntimeError(payload.error)
        if payload.graph_model is None:
            raise RuntimeError(f"unable to load graph model: {graph_id_text}")
        if payload.graph_config is None:
            raise RuntimeError(f"unable to load graph config: {graph_id_text}")
        return payload

    def _serialize_graph_document(
        self,
        *,
        graph_id: str,
        graph_model: GraphModel,
        graph_config: object | None,
    ) -> dict[str, Any]:
        document = graph_model.serialize()
        document["graph_id"] = graph_id
        if not _safe_text(document.get("graph_name")):
            document["graph_name"] = _safe_text(getattr(graph_config, "name", None)) or graph_id
        if not _safe_text(document.get("description")):
            document["description"] = _safe_text(getattr(graph_config, "description", None))
        if not isinstance(document.get("metadata"), dict):
            document["metadata"] = {}
        if not isinstance(document.get("graph_variables"), list):
            document["graph_variables"] = []
        if not isinstance(document.get("basic_blocks"), list):
            document["basic_blocks"] = []
        return document

    def _build_graph_viewport(self, document: dict[str, Any]) -> dict[str, float]:
        nodes = document.get("nodes")
        if not isinstance(nodes, list) or not nodes:
            return {"x": 0.0, "y": 0.0, "zoom": 1.0}

        min_x = 0.0
        max_x = 0.0
        min_y = 0.0
        max_y = 0.0
        initialized = False
        for item in nodes:
            if not isinstance(item, dict):
                continue
            pos = item.get("pos")
            if not isinstance(pos, (list, tuple)) or len(pos) < 2:
                continue
            x_val = _safe_float(pos[0])
            y_val = _safe_float(pos[1])
            if x_val is None or y_val is None:
                continue
            if not initialized:
                min_x = max_x = float(x_val)
                min_y = max_y = float(y_val)
                initialized = True
                continue
            min_x = min(min_x, float(x_val))
            max_x = max(max_x, float(x_val))
            min_y = min(min_y, float(y_val))
            max_y = max(max_y, float(y_val))

        if not initialized:
            return {"x": 0.0, "y": 0.0, "zoom": 1.0}

        center_x = (min_x + max_x) / 2.0
        center_y = (min_y + max_y) / 2.0
        return {"x": round(-center_x + 220.0, 3), "y": round(-center_y + 160.0, 3), "zoom": 0.78}

    def _graph_owner_payload(self, graph_id: str) -> tuple[str, bool]:
        owner_root = _safe_text(
            self.package_index_manager.get_resource_owner_root_id(
                resource_type="graph",
                resource_id=graph_id,
            )
        )
        return owner_root, owner_root == "shared"

    def _graph_document_envelope(
        self,
        *,
        graph_id: str,
        graph_config: object | None,
        graph_model: GraphModel,
        references: list[tuple[str, str, str, str]],
        document_mtime: float | None,
    ) -> dict[str, Any]:
        owner_root, is_shared = self._graph_owner_payload(graph_id)
        document = self._serialize_graph_document(
            graph_id=graph_id,
            graph_model=graph_model,
            graph_config=graph_config,
        )
        view_state = self._resolve_graph_editor_view_state(graph_id, document)
        self._store_graph_editor_view_state(graph_id, view_state)
        return {
            "ok": True,
            "graph_id": graph_id,
            "name": _safe_text(getattr(graph_config, "name", None)) or graph_id,
            "graph_type": _safe_text(getattr(graph_config, "graph_type", None)) or "server",
            "description": _safe_text(getattr(graph_config, "description", None)),
            "folder_path": _safe_text(getattr(graph_config, "folder_path", None)),
            "owner_root": owner_root,
            "is_shared": is_shared,
            "document_mtime": document_mtime,
            "document": document,
            "references": [
                {
                    "entity_type": item[0],
                    "entity_id": item[1],
                    "entity_name": item[2],
                    "package_id": item[3],
                }
                for item in references
            ],
            "viewport": view_state.viewport,
            "selection": view_state.selection,
            "capabilities": {
                "can_edit": True,
                "can_save": True,
                "can_auto_layout": True,
            },
        }

    def graph_document_payload(self, graph_id: str) -> dict[str, Any]:
        graph_id_text = _safe_text(graph_id)
        payload = self._load_graph_for_document(graph_id_text)
        return self._graph_document_envelope(
            graph_id=graph_id_text,
            graph_config=payload.graph_config,
            graph_model=payload.graph_model,
            references=payload.references,
            document_mtime=self._graph_file_mtime(graph_id_text),
        )

    def focus_graph_payload(self, graph_id: str, body: dict[str, object] | None = None) -> dict[str, Any]:
        graph_id_text = _safe_text(graph_id)
        if not graph_id_text:
            raise ValueError("graph_id is required")
        payload = self._load_graph_for_document(graph_id_text)
        document = self._serialize_graph_document(
            graph_id=graph_id_text,
            graph_model=payload.graph_model,
            graph_config=payload.graph_config,
        )
        request = GraphFocusRequest.from_mapping(graph_id_text, body)
        view_state = self._resolve_graph_editor_view_state(
            graph_id_text,
            document,
            request=request,
        )
        self._store_graph_editor_view_state(graph_id_text, view_state)
        response = {
            "ok": True,
            "graph_id": graph_id_text,
            "selection": view_state.selection,
            "viewport": view_state.viewport,
            "request": request.to_payload(),
        }
        self.event_broker.publish(
            "graphs.focus.requested",
            {
                "graph_id": graph_id_text,
                "selection": view_state.selection,
                "viewport": view_state.viewport,
                "origin": request.origin,
                "source_mode": request.source_mode,
                "package_id": request.package_id,
                "read_only": request.read_only,
            },
        )
        return response

    def _node_catalog_seed_payload(self, node_def: object) -> dict[str, Any]:
        is_composite = bool(getattr(node_def, "is_composite", False))
        node_ref_kind = "composite" if is_composite else "builtin"
        node_ref_key = (
            _safe_text(getattr(node_def, "composite_id", None))
            if is_composite
            else _safe_text(get_canonical_node_def_key(node_def))
        )
        inputs = [str(item or "") for item in list(getattr(node_def, "inputs", []) or []) if str(item or "")]
        outputs = [str(item or "") for item in list(getattr(node_def, "outputs", []) or []) if str(item or "")]
        input_types = {
            str(key): str(value)
            for key, value in dict(getattr(node_def, "input_types", {}) or {}).items()
            if str(key or "")
        }
        output_types = {
            str(key): str(value)
            for key, value in dict(getattr(node_def, "output_types", {}) or {}).items()
            if str(key or "")
        }
        input_defaults = dict(getattr(node_def, "input_defaults", {}) or {})
        first_input = next((item for item in inputs if not is_flow_port_name(item)), inputs[0] if inputs else "")
        first_output = next((item for item in outputs if not is_flow_port_name(item)), outputs[0] if outputs else "")
        search_fields = [
            _safe_text(getattr(node_def, "name", None)),
            _safe_text(getattr(node_def, "category", None)),
            _safe_text(getattr(node_def, "description", None)),
            node_ref_key,
            " ".join(str(item) for item in list(getattr(node_def, "scopes", []) or [])),
        ]
        return {
            "node_type_id": f"{node_ref_kind}:{node_ref_key}",
            "title": _safe_text(getattr(node_def, "name", None)) or node_ref_key,
            "category": _safe_text(getattr(node_def, "category", None)) or "Node",
            "description": _safe_text(getattr(node_def, "description", None)),
            "search_fields": [item for item in search_fields if item],
            "scopes": [str(item) for item in list(getattr(node_def, "scopes", []) or []) if str(item or "")],
            "is_composite": is_composite,
            "composite_id": _safe_text(getattr(node_def, "composite_id", None)),
            "node_def_ref": {
                "kind": node_ref_kind,
                "key": node_ref_key,
            },
            "inputs": [
                {
                    "name": port_name,
                    "type": input_types.get(port_name, ""),
                    "has_default": port_name in input_defaults,
                }
                for port_name in inputs
            ],
            "outputs": [
                {
                    "name": port_name,
                    "type": output_types.get(port_name, ""),
                }
                for port_name in outputs
            ],
            "default_node_seed": {
                "title": _safe_text(getattr(node_def, "name", None)) or node_ref_key,
                "category": _safe_text(getattr(node_def, "category", None)) or "Node",
                "inputs": inputs,
                "outputs": outputs,
                "node_def_ref": {
                    "kind": node_ref_kind,
                    "key": node_ref_key,
                },
                "composite_id": _safe_text(getattr(node_def, "composite_id", None)),
                "effective_input_types": input_types,
                "effective_output_types": output_types,
                "input_constants": input_defaults,
                "custom_var_names": {},
                "custom_comment": "",
                "inline_comment": "",
            },
            "auto_connect": {
                "allowed": bool(first_input or first_output),
                "preferred_input": first_input,
                "preferred_output": first_output,
            },
        }

    def graph_node_catalog_payload(self, graph_id: str) -> dict[str, Any]:
        graph_id_text = _safe_text(graph_id)
        if not graph_id_text:
            raise ValueError("graph_id is required")
        self._load_graph_for_document(graph_id_text)
        seen: set[str] = set()
        items: list[dict[str, Any]] = []
        category_counts: dict[str, int] = {}

        for node_def in self.node_library.values():
            try:
                catalog_item = self._node_catalog_seed_payload(node_def)
            except Exception:
                continue
            node_type_id = _safe_text(catalog_item.get("node_type_id"))
            if not node_type_id or node_type_id in seen:
                continue
            seen.add(node_type_id)
            items.append(catalog_item)
            category = _safe_text(catalog_item.get("category")) or "Node"
            category_counts[category] = category_counts.get(category, 0) + 1

        items.sort(
            key=lambda item: (
                _safe_text(item.get("category")).casefold(),
                _safe_text(item.get("title")).casefold(),
            )
        )
        categories = [
            {"category": category, "count": count}
            for category, count in sorted(category_counts.items(), key=lambda item: item[0].casefold())
        ]
        return {
            "ok": True,
            "graph_id": graph_id_text,
            "categories": categories,
            "items": items,
        }

    def save_graph_document_payload(self, graph_id: str, body: dict[str, Any]) -> dict[str, Any]:
        graph_id_text = _safe_text(graph_id)
        if not graph_id_text:
            raise ValueError("graph_id is required")
        existing_payload = self._load_graph_for_document(graph_id_text)
        document_payload = body.get("document") if isinstance(body.get("document"), dict) else body
        if not isinstance(document_payload, dict):
            raise ValueError("document payload is required")

        expected_mtime = _safe_float(body.get("document_mtime"))
        current_mtime = self._graph_file_mtime(graph_id_text)
        if (
            expected_mtime is not None
            and current_mtime is not None
            and abs(float(expected_mtime) - float(current_mtime)) >= 0.001
        ):
            raise RuntimeError("graph document changed on disk; reload the workspace document before saving")

        normalized_document = dict(document_payload)
        normalized_document["graph_id"] = graph_id_text
        if not _safe_text(normalized_document.get("graph_name")):
            normalized_document["graph_name"] = (
                _safe_text(getattr(existing_payload.graph_config, "name", None)) or graph_id_text
            )
        if "description" not in normalized_document:
            normalized_document["description"] = _safe_text(getattr(existing_payload.graph_config, "description", None))

        graph_model = GraphModel.deserialize(normalized_document)
        graph_data = graph_model.serialize()
        if not _safe_text(graph_data.get("graph_id")) or not _safe_text(graph_data.get("graph_name")):
            raise ValueError("graph document is incomplete and cannot be saved")

        save_ok = self.resource_manager.save_resource(
            ResourceType.GRAPH,
            graph_id_text,
            graph_data,
            expected_mtime=expected_mtime,
        )
        if not save_ok:
            raise RuntimeError(f"failed to save graph document: {graph_id_text}")

        self.graph_data_service.invalidate_graph(graph_id_text)
        saved_document = self.graph_document_payload(graph_id_text)
        validation_payload = self.validate_graph_payload(graph_id_text)
        response = {
            "ok": True,
            "graph_id": graph_id_text,
            "saved_at": _utcnow_iso(),
            "document_mtime": saved_document.get("document_mtime"),
            "document": saved_document["document"],
            "validation": validation_payload,
        }
        self.event_broker.publish(
            "graphs.document.saved",
            {
                "graph_id": graph_id_text,
                "saved_at": response["saved_at"],
                "document_mtime": response["document_mtime"],
            },
        )
        return response

    def auto_layout_graph_payload(self, graph_id: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        graph_id_text = _safe_text(graph_id)
        payload = self._load_graph_for_document(graph_id_text)
        document_payload = (
            body.get("document")
            if isinstance(body, dict) and isinstance(body.get("document"), dict)
            else None
        )
        if document_payload is not None:
            normalized_document = dict(document_payload)
            normalized_document["graph_id"] = graph_id_text
            if not _safe_text(normalized_document.get("graph_name")):
                normalized_document["graph_name"] = (
                    _safe_text(getattr(payload.graph_config, "name", None)) or graph_id_text
                )
            graph_model = GraphModel.deserialize(normalized_document)
        else:
            graph_model = payload.graph_model.clone()

        layout_result = LayoutService.compute_layout(
            graph_model,
            node_library=self.node_library,
            include_augmented_model=True,
            workspace_path=self.workspace_root,
        )
        layouted_model = graph_model.clone()
        apply_augmented_layout_merge(
            layouted_model,
            layout_result,
            allow_fallback_without_augmented=True,
        )

        return self._graph_document_envelope(
            graph_id=graph_id_text,
            graph_config=payload.graph_config,
            graph_model=layouted_model,
            references=payload.references,
            document_mtime=self._graph_file_mtime(graph_id_text),
        )

    def _resource_type_from_kind(self, kind: str) -> ResourceType:
        normalized = _safe_text(kind).lower()
        mapping = {
            "template": ResourceType.TEMPLATE,
            "instance": ResourceType.INSTANCE,
            "graph": ResourceType.GRAPH,
            "signal": ResourceType.SIGNAL,
            "ui_layout": ResourceType.UI_LAYOUT,
        }
        resource_type = mapping.get(normalized)
        if resource_type is None:
            raise ValueError(f"unsupported resource kind: {kind}")
        return resource_type

    def resource_items_payload(self, kind: str) -> dict[str, Any]:
        resource_type = self._resource_type_from_kind(kind)
        items: list[dict[str, Any]] = []
        for resource_id in self._list_resource_ids(resource_type):
            owner_root = _safe_text(
                self.package_index_manager.get_resource_owner_root_id(
                    resource_type=resource_type.value,
                    resource_id=resource_id,
                )
            )
            if resource_type is ResourceType.GRAPH:
                metadata = self.resource_manager.load_graph_metadata(resource_id) or {}
            else:
                metadata = self.resource_manager.get_resource_metadata(resource_type, resource_id) or {}
            items.append(
                {
                    "id": resource_id,
                    "kind": resource_type.value,
                    "name": _safe_text(metadata.get("name")) or resource_id,
                    "description": _safe_text(metadata.get("description")),
                    "owner_root": owner_root,
                    "is_shared": owner_root == "shared",
                }
            )
        return {
            "ok": True,
            "kind": resource_type.value,
            "items": items,
        }

    def inspect_graph_payload(self, graph_id: str) -> dict[str, Any]:
        graph_id_text = _safe_text(graph_id)
        if not graph_id_text:
            raise ValueError("graph_id is required")
        payload = self.graph_data_service.load_graph_payload(graph_id_text)
        if payload.error:
            raise RuntimeError(payload.error)
        model = payload.graph_model
        graph_config = payload.graph_config
        graph_data = payload.graph_data if isinstance(payload.graph_data, dict) else {}
        variable_metadata = graph_data.get("variable_metadata", {})
        owner_root = _safe_text(
            self.package_index_manager.get_resource_owner_root_id(
                resource_type="graph",
                resource_id=graph_id_text,
            )
        )
        return {
            "ok": True,
            "graph_id": graph_id_text,
            "name": _safe_text(getattr(graph_config, "name", None)) or graph_id_text,
            "graph_type": _safe_text(getattr(graph_config, "graph_type", None)) or "server",
            "node_count": len(getattr(model, "nodes", {}) or {}),
            "edge_count": len(getattr(model, "edges", {}) or {}),
            "reference_count": len(payload.references),
            "variable_count": len(variable_metadata) if isinstance(variable_metadata, dict) else 0,
            "references": [
                {
                    "entity_type": item[0],
                    "entity_id": item[1],
                    "entity_name": item[2],
                    "package_id": item[3],
                }
                for item in payload.references
            ],
            "owner_root": owner_root,
            "is_shared": owner_root == "shared",
        }

    def validation_overview_payload(self) -> dict[str, Any]:
        return {
            "ok": True,
            "available_graph_count": len(self._list_resource_ids(ResourceType.GRAPH)),
            "current_package_id": self._current_package_id,
        }

    def migration_status_payload(self) -> dict[str, Any]:
        view_modes: list[dict[str, Any]] = []
        for mode, config in VIEW_MODE_CONFIG.items():
            mode_id = mode.to_string()
            status = "planned"
            if mode_id in {"graph_editor", "graph_library", "validation"}:
                status = "active_foundation"
            elif mode_id in {"template", "placement", "combat", "management", "todo", "composite", "packages"}:
                status = "api_scaffold_required"
            view_modes.append(
                {
                    "id": mode_id,
                    "index": int(mode.value),
                    "label": getattr(config, "display_name", mode_id),
                    "status": status,
                    "pyqt_parallel": True,
                }
            )

        return {
            "ok": True,
            "strategy": {
                "visual_gate": "archived_stitch_visual_baseline",
                "pyqt_rollout": "companion_preserved",
                "source_of_truth": "genshin_ts_review_workspace",
            },
            "stitch_screens": [
                {
                    "id": "startup-connection",
                    "route": "/",
                    "reference": "stitch_exports/design_system_implementation/startup-connection/screenshot.png",
                    "status": "visual_gate_added",
                },
                {
                    "id": "service-configuration",
                    "route": "/service",
                    "reference": "stitch_exports/design_system_implementation/service-configuration/screenshot.png",
                    "status": "visual_gate_added",
                },
                {
                    "id": "workshop-dashboard-tools",
                    "route": "/tools",
                    "reference": "stitch_exports/design_system_implementation/workshop-dashboard-tools/screenshot.png",
                    "status": "visual_gate_added",
                },
                {
                    "id": "blueprint-editor-workspace",
                    "route": "/workspace",
                    "reference": "stitch_exports/design_system_implementation/blueprint-editor-workspace/screenshot.png",
                    "status": "visual_gate_added",
                },
                {
                    "id": "node-inspector-detail",
                    "route": "/workspace",
                    "reference": "stitch_exports/design_system_implementation/node-inspector-detail/screenshot.png",
                    "status": "visual_gate_added",
                },
            ],
            "api_surfaces": [
                {"id": "resources", "prefix": "/api/v1/resources", "status": "partial_existing"},
                {"id": "todos", "prefix": "/api/v1/todos", "status": "planned"},
                {"id": "management", "prefix": "/api/v1/management", "status": "planned"},
                {"id": "execution", "prefix": "/api/v1/execution", "status": "planned"},
                {"id": "settings", "prefix": "/api/v1/settings", "status": "planned"},
            ],
            "view_modes": view_modes,
        }

    def gsts_review_status_payload(self) -> dict[str, Any]:
        return self.gsts_review.status_payload()

    def gsts_review_projects_payload(self) -> dict[str, Any]:
        return self.gsts_review.projects_payload()

    def gsts_review_artifacts_payload(self) -> dict[str, Any]:
        return self.gsts_review.artifacts_payload()

    def gsts_artifact_detail_payload(self, artifact_id: str) -> dict[str, Any]:
        return self.gsts_review.artifact_detail_payload(artifact_id)

    def gsts_source_detail_payload(self, project_id: str, source_id: str) -> dict[str, Any]:
        return self.gsts_review.source_detail_payload(project_id, source_id)

    def gsts_compile_jobs_payload(self) -> dict[str, Any]:
        return self.gsts_review.compile_jobs_payload()

    def gsts_compile_job_payload(self, job_id: str) -> dict[str, Any]:
        return self.gsts_review.compile_job_payload(job_id)

    def start_gsts_compile_job(self, project_id: str) -> dict[str, Any]:
        return self.gsts_review.start_compile_job(project_id)

    def _structured_validation_issues(self, graph_id: str) -> list[EngineIssue]:
        graph_file = self._graph_file_path(graph_id)
        if graph_file is None:
            return []
        try:
            return collect_validate_graphs_engine_issues(
                [graph_file],
                self.workspace_root,
                options=ValidateGraphsOrchestrationOptions(
                    strict_entity_wire_only=False,
                    use_cache=True,
                    enable_composite_struct_check=True,
                ),
            )
        except Exception:
            return []

    def _engine_issue_owner_payload(self, issue: EngineIssue) -> tuple[str, str]:
        detail = issue.detail if isinstance(issue.detail, dict) else {}
        owner_type = _safe_text(detail.get("owner_type")) or _safe_text(detail.get("type"))
        owner_id = _safe_text(detail.get("owner_id"))
        if owner_type and owner_id:
            return owner_type, owner_id

        if _safe_text(detail.get("template_id")):
            return owner_type or "template", _safe_text(detail.get("template_id"))
        if _safe_text(detail.get("instance_id")):
            return owner_type or "instance", _safe_text(detail.get("instance_id"))
        if _safe_text(detail.get("composite_id")):
            return owner_type or "composite_node", _safe_text(detail.get("composite_id"))
        if _safe_text(detail.get("graph_id")):
            return owner_type or "graph", _safe_text(detail.get("graph_id"))
        return owner_type, owner_id

    def _validation_issue_detail_payload(
        self,
        graph_id: str,
        issue: EngineIssue,
    ) -> dict[str, Any]:
        detail = issue.detail if isinstance(issue.detail, dict) else {}
        owner_type, owner_id = self._engine_issue_owner_payload(issue)
        node_id = _safe_text(getattr(issue, "node_id", None)) or _safe_text(detail.get("node_id"))
        edge_id = _safe_text(detail.get("edge_id"))
        source_node_id = (
            _safe_text(detail.get("source_node_id"))
            or _safe_text(detail.get("src_node_id"))
            or _safe_text(detail.get("src_node"))
        )
        target_node_id = (
            _safe_text(detail.get("target_node_id"))
            or _safe_text(detail.get("dst_node_id"))
            or _safe_text(detail.get("dst_node"))
        )
        return {
            "message": _safe_text(getattr(issue, "message", None)) or str(issue),
            "severity": _safe_text(getattr(issue, "level", None)) or "error",
            "graph_id": _safe_text(getattr(issue, "graph_id", None)) or graph_id,
            "node_id": node_id,
            "edge_id": edge_id,
            "source_node_id": source_node_id,
            "target_node_id": target_node_id,
            "owner_type": owner_type,
            "owner_id": owner_id,
        }

    def validate_graph_payload(self, graph_id: str) -> dict[str, Any]:
        graph_id_text = _safe_text(graph_id)
        if not graph_id_text:
            raise ValueError("graph_id is required")
        payload = self.graph_data_service.load_graph_payload(graph_id_text)
        if payload.error:
            raise RuntimeError(payload.error)
        if payload.graph_model is None:
            raise RuntimeError(f"unable to load graph model: {graph_id_text}")
        issues = validate_graph_model(
            payload.graph_model,
            workspace_path=self.workspace_root,
            node_library=self.node_library,
        )
        issue_details = [
            self._validation_issue_detail_payload(graph_id_text, issue)
            for issue in self._structured_validation_issues(graph_id_text)
        ]
        issue_messages = [_safe_text(item.get("message")) for item in issue_details if _safe_text(item.get("message"))]
        if not issue_messages:
            issue_messages = [str(item) for item in issues]
        return {
            "ok": True,
            "graph_id": graph_id_text,
            "issue_count": len(issue_messages),
            "issues": issue_messages,
            "issue_details": issue_details,
        }

    def _ensure_builtin_workbench_bridge(self) -> UiWorkbenchBridge | None:
        if self._builtin_bridge is not None:
            return self._builtin_bridge
        workbench_dir = (self.workspace_root / "assets" / "ui_workbench").resolve()
        if not workbench_dir.is_dir():
            return None
        bridge = UiWorkbenchBridge(
            workspace_root=self.workspace_root,
            workbench_dir=workbench_dir,
        )
        bridge.attach_main_window(_WorkbenchMainWindowProxy(self))
        self._builtin_bridge = bridge
        return bridge

    def tools_payload(self) -> dict[str, Any]:
        bridge = self._ensure_builtin_workbench_bridge()
        ui_preview_url = bridge.get_ui_preview_url() if bridge is not None else ""
        ui_workbench_url = bridge.get_workbench_url() if bridge is not None else ""
        ui_preview_available = bool(ui_preview_url)
        ui_workbench_available = bool(ui_workbench_url)
        tools = [
            {
                "tool_id": "ui_preview",
                "title": "UI预览",
                "description": "打开内置 UI 预览页，快速查看页面与控件组结果。",
                "group": "preview",
                "surface": "embedded",
                "sort_order": 10,
                "availability_reason": "" if ui_preview_available else "当前工作区缺少内置 UI Workbench 静态资源。",
                "kind": "embedded_url",
                "url": ui_preview_url,
                "available": ui_preview_available,
            },
            {
                "tool_id": "ui_workbench",
                "title": "UI拼图",
                "description": "打开内置 UI 拼图工作台，浏览页面与控件组合。",
                "group": "authoring",
                "surface": "embedded",
                "sort_order": 20,
                "availability_reason": "" if ui_workbench_available else "当前工作区缺少内置 UI Workbench 静态资源。",
                "kind": "embedded_url",
                "url": ui_workbench_url,
                "available": ui_workbench_available,
            },
            {
                "tool_id": "collage_preview",
                "title": "拼贴预览",
                "description": "当前仍走本地测试链路。Electron 首版先保留入口与说明，后续接入独立上下文启动。",
                "group": "preview",
                "surface": "planned",
                "sort_order": 30,
                "availability_reason": "首期仍复用本地测试链路，尚未接入独立 Web 启动协议。",
                "kind": "native_hint",
                "command": [
                    sys.executable,
                    "-X",
                    "utf8",
                    "-m",
                    "app.cli.local_graph_sim",
                    "--help",
                ],
                "available": False,
            },
            {
                "tool_id": "effect_preview",
                "title": "特效预览",
                "description": "在系统浏览器中打开特效预览站点。",
                "group": "preview",
                "surface": "external",
                "sort_order": 40,
                "availability_reason": "",
                "kind": "external_url",
                "url": EFFECT_PREVIEW_URL,
                "available": True,
            },
            {
                "tool_id": "local_sim",
                "title": "本地测试",
                "description": "沿用现有本地测试链路，后续会迁入 Electron 工作台。",
                "group": "runtime",
                "surface": "native",
                "sort_order": 50,
                "availability_reason": "当前通过复制命令进入现有本地测试链路。",
                "kind": "native_command",
                "command": [
                    sys.executable,
                    "-X",
                    "utf8",
                    "-m",
                    "app.cli.local_graph_sim",
                    "--help",
                ],
                "available": True,
            },
        ]
        return {"ok": True, "tools": tools}

    def open_tool(self, tool_id: str) -> dict[str, Any]:
        normalized = _safe_text(tool_id)
        for item in self.tools_payload()["tools"]:
            if _safe_text(item.get("tool_id")) != normalized:
                continue
            payload = dict(item)
            payload["ok"] = True
            self.event_broker.publish("tools.open.requested", payload)
            return payload
        raise KeyError(f"unknown tool_id: {normalized}")

    def publish_overview_payload(self) -> dict[str, Any]:
        return {
            "ok": True,
            "jobs": self.publish_jobs_payload()["jobs"],
            "capabilities": {
                "compile": True,
                "inject": True,
                "compile_inject": True,
            },
        }

    def publish_jobs_payload(self) -> dict[str, Any]:
        with self._lock:
            jobs = [job.to_payload() for job in self._publish_jobs.values()]
        jobs.sort(key=lambda item: str(item.get("created_at", "")), reverse=True)
        return {"ok": True, "jobs": jobs}

    def publish_job_payload(self, job_id: str) -> dict[str, Any]:
        normalized = _safe_text(job_id)
        with self._lock:
            job = self._publish_jobs.get(normalized)
            if job is None:
                raise KeyError(f"unknown job_id: {normalized}")
            return {"ok": True, "job": job.to_payload()}

    def _update_job(self, job_id: str, **changes: object) -> PublishJobState:
        with self._lock:
            job = self._publish_jobs[job_id]
            for key, value in changes.items():
                setattr(job, key, value)
            job.updated_at = _utcnow_iso()
            return job

    def _append_job_log(self, job_id: str, message: str) -> None:
        text = _safe_text(message)
        if not text:
            return
        with self._lock:
            job = self._publish_jobs[job_id]
            job.logs.append(text)
            if len(job.logs) > 200:
                del job.logs[:-200]
            job.updated_at = _utcnow_iso()

    def _append_job_diagnostic(self, job_id: str, message: str) -> None:
        text = _safe_text(message)
        if not text:
            return
        with self._lock:
            job = self._publish_jobs[job_id]
            job.diagnostics.append(text)
            if len(job.diagnostics) > 200:
                del job.diagnostics[:-200]
            job.updated_at = _utcnow_iso()

    def start_publish_job(
        self,
        *,
        graph_id: str,
        mode: str = "compile-inject",
        gil_path: str | Path | None = None,
        target_id: int | None = None,
    ) -> dict[str, Any]:
        graph_id_text = _safe_text(graph_id)
        if not graph_id_text:
            raise ValueError("graph_id is required")

        gil_text = _safe_text(gil_path)
        job_id = uuid4().hex
        job = PublishJobState(
            job_id=job_id,
            graph_id=graph_id_text,
            mode=_safe_text(mode) or "compile-inject",
            created_at=_utcnow_iso(),
            updated_at=_utcnow_iso(),
            target_id=target_id,
            gil_path=gil_text,
        )
        worker = Thread(
            target=self._run_publish_job,
            name=f"electron-shell-publish-{job_id[:8]}",
            args=(job_id, graph_id_text, job.mode, gil_text, target_id),
            daemon=True,
        )
        job.worker = worker
        with self._lock:
            self._publish_jobs[job_id] = job
        self.event_broker.publish("publish.job.queued", job.to_payload())
        worker.start()
        return {"ok": True, "job": job.to_payload()}

    def _run_publish_job(
        self,
        job_id: str,
        graph_id: str,
        mode: str,
        gil_path: str,
        target_id: int | None,
    ) -> None:
        try:
            self._update_job(job_id, status="validating")
            self.event_broker.publish("publish.job.started", {"job_id": job_id, "graph_id": graph_id})
            snapshot = load_validated_graph_snapshot(
                graph_id=graph_id,
                workspace_root=self.workspace_root,
                gil_path=gil_path or None,
                target_id=target_id,
            )
            self._append_job_log(job_id, f"validated graph: {graph_id}")

            export_result = export_to_gsts_ir(
                snapshot,
                gil_path=Path(gil_path).resolve() if gil_path else None,
                target_id=target_id,
            )
            self._update_job(job_id, status="compiled_ir", ir_path=str(export_result.ir_path))
            for warning in export_result.warnings:
                self._append_job_diagnostic(job_id, warning)
            self.event_broker.publish(
                "publish.ir.exported",
                {
                    "job_id": job_id,
                    "graph_id": graph_id,
                    "ir_path": str(export_result.ir_path),
                },
            )

            inject_result = run_compile_inject(
                InjectRequest(
                    ir_path=export_result.ir_path,
                    mode=mode,
                    gil_path=Path(gil_path).resolve() if gil_path else None,
                    target_id=target_id,
                    cwd=self.workspace_root,
                ),
                on_event=lambda event: self._handle_publish_bridge_event(job_id, event),
            )

            if inject_result.exit_code != 0:
                error_text = "\n".join(inject_result.diagnostics or inject_result.stderr_tail[-20:]).strip()
                raise RuntimeError(error_text or "genshin-ts compile/inject failed")

            self._update_job(
                job_id,
                status="completed",
                gia_path=str(inject_result.gia_path or ""),
                gil_out_path=str(inject_result.gil_out_path or ""),
                report_path=str(inject_result.report_path or ""),
            )
            for line in inject_result.diagnostics:
                self._append_job_diagnostic(job_id, line)
            self.event_broker.publish(
                "publish.job.completed",
                self._publish_jobs[job_id].to_payload(),
            )
        except Exception as exc:
            job = self._update_job(job_id, status="failed", error=str(exc))
            self.event_broker.publish("publish.job.failed", job.to_payload())

    def _handle_publish_bridge_event(self, job_id: str, event: dict[str, object]) -> None:
        kind = _safe_text(event.get("kind"))
        if kind == "log":
            message = _safe_text(event.get("message"))
            self._append_job_log(job_id, message)
            self.event_broker.publish(
                "publish.job.log",
                {"job_id": job_id, "message": message},
            )
            return
        if kind == "progress":
            payload = {
                "job_id": job_id,
                "current": int(event.get("current", 0) or 0),
                "total": int(event.get("total", 0) or 0),
                "label": _safe_text(event.get("label")),
            }
            self._update_job(job_id, status="running")
            self.event_broker.publish("publish.job.progress", payload)

    def monitor_payload(self) -> dict[str, Any]:
        return {
            "ok": True,
            "recent_events": self.event_broker.list_since(0, limit=50),
            "jobs": self.publish_jobs_payload()["jobs"],
        }

    def inspectors_payload(self) -> dict[str, Any]:
        return {
            "ok": True,
            "tabs": [
                {"id": "graph_property", "title": "图属性"},
                {"id": "execution_monitor", "title": "执行监控"},
                {"id": "validation_detail", "title": "校验详情"},
            ],
        }
