from __future__ import annotations

from pathlib import Path

from app.codegen import ExecutableCodeGenerator
from app.runtime.services.graph_data_service import get_shared_graph_data_service
from engine import get_node_registry, validate_graph_model
from engine.resources import build_resource_index_context
from engine.utils.workspace import ensure_settings_workspace_root

from .types import ValidatedGraphSnapshot


def load_validated_graph_snapshot(
    *,
    graph_id: str,
    workspace_root: str | Path | None = None,
    gil_path: str | Path | None = None,
    target_id: int | None = None,
) -> ValidatedGraphSnapshot:
    """加载并校验节点图，返回供导出器使用的稳定快照。"""

    graph_id_text = str(graph_id or "").strip()
    if graph_id_text == "":
        raise ValueError("graph_id 不能为空")

    resolved_workspace = ensure_settings_workspace_root(
        explicit_root=workspace_root,
        start_paths=[Path(__file__).resolve()],
        load_user_settings=False,
    ).resolve()

    registry = get_node_registry(resolved_workspace, include_composite=True)
    node_library = registry.get_library()
    graph_code_generator = ExecutableCodeGenerator(resolved_workspace, node_library)
    resource_manager, package_index_manager = build_resource_index_context(
        resolved_workspace,
        init_settings_first=False,
        graph_code_generator=graph_code_generator,
    )
    graph_data_service = get_shared_graph_data_service(resource_manager, package_index_manager)
    payload = graph_data_service.load_graph_payload(graph_id_text)
    if payload.error:
        raise RuntimeError(str(payload.error))
    if payload.graph_model is None or not isinstance(payload.graph_data, dict):
        raise RuntimeError(f"无法加载节点图快照：{graph_id_text}")

    validation_errors = validate_graph_model(
        payload.graph_model,
        workspace_path=resolved_workspace,
        node_library=node_library,
    )
    if validation_errors:
        formatted_errors = "\n".join(f"- {item}" for item in validation_errors)
        raise RuntimeError(f"节点图校验失败：\n{formatted_errors}")

    graph_config = payload.graph_config
    model = payload.graph_model
    graph_scope = str(
        getattr(graph_config, "graph_type", "")
        or (getattr(model, "metadata", None) or {}).get("graph_type")
        or "server"
    ).strip() or "server"

    resolved_gil_path = Path(gil_path).resolve() if gil_path is not None else None
    variable_metadata = payload.graph_data.get("variable_metadata", {})
    if not isinstance(variable_metadata, dict):
        variable_metadata = {}

    return ValidatedGraphSnapshot(
        graph_id=str(getattr(graph_config, "graph_id", "") or graph_id_text),
        graph_scope=graph_scope,
        graph_model=model,
        graph_data=dict(payload.graph_data),
        graph_config=graph_config,
        variable_metadata=dict(variable_metadata),
        target_gil_path=resolved_gil_path,
        target_id=target_id,
        workspace_root=resolved_workspace,
    )
