from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from engine.graph.models.package_model import GraphVariableConfig
from engine.graph.semantic.graph_semantic_pass import GraphSemanticPass
from engine.nodes.node_definition_loader import NodeDef
from engine.utils.graph.graph_utils import is_flow_port_name

from .id_allocator import resolve_graph_id_int
from .type_mapping import (
    StructTypeInfo,
    coerce_literal_value,
    is_flow_type,
    map_port_type_to_ir,
    normalize_type_name,
    parse_struct_type,
    resolve_dict_type_info,
)
from .types import DictTypeInfo, IrExportResult, UnsupportedExportError, ValidatedGraphSnapshot


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _ensure_private_extensions_importable() -> None:
    private_extensions_root = (_repo_root() / "private_extensions").resolve()
    if str(private_extensions_root) not in sys.path:
        sys.path.insert(0, str(private_extensions_root))


def _runtime_cache_root(workspace_root: Path | None) -> Path:
    from engine.configs.settings import settings

    base_root = Path(workspace_root or _repo_root()).resolve()
    configured = str(getattr(settings, "RUNTIME_CACHE_ROOT", "app/runtime/cache") or "app/runtime/cache")
    return (base_root / configured).resolve()


def _default_output_dir(snapshot: ValidatedGraphSnapshot) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    root = (_runtime_cache_root(snapshot.workspace_root) / "gsts_adapter" / snapshot.graph_id / timestamp).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def _load_node_library_maps(workspace_root: Path | None, scope: str) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    if workspace_root is None:
        return {}, {}, {}
    _ensure_private_extensions_importable()
    from ugc_file_tools.graph.port_types import load_node_library_maps_from_registry

    return load_node_library_maps_from_registry(
        workspace_root=Path(workspace_root).resolve(),
        scope=str(scope or "server"),
        include_composite=True,
    )


def _resolve_node_def(
    node_model: Any,
    *,
    node_defs_by_name: dict[str, Any],
    node_defs_by_key: dict[str, Any],
    composite_node_def_by_id: dict[str, Any],
) -> NodeDef | None:
    node_def_ref = getattr(node_model, "node_def_ref", None)
    if node_def_ref is not None:
        kind = str(getattr(node_def_ref, "kind", "") or "").strip()
        key = str(getattr(node_def_ref, "key", "") or "").strip()
        if kind == "builtin" and key:
            hit = node_defs_by_key.get(key)
            if isinstance(hit, NodeDef):
                return hit
        if kind == "composite" and key:
            hit = composite_node_def_by_id.get(key)
            if isinstance(hit, NodeDef):
                return hit
        if kind == "event":
            category = str(getattr(node_model, "category", "") or "").strip()
            title = str(getattr(node_model, "title", "") or "").strip()
            composite_key = f"{category}/{title}" if category and title else ""
            if composite_key:
                hit = node_defs_by_key.get(composite_key)
                if isinstance(hit, NodeDef):
                    return hit
            if category == "事件节点":
                listen_signal = node_defs_by_key.get("事件节点/监听信号")
                if isinstance(listen_signal, NodeDef):
                    return listen_signal
    title = str(getattr(node_model, "title", "") or "").strip()
    hit = node_defs_by_name.get(title)
    return hit if isinstance(hit, NodeDef) else None


def _coerce_snapshot(
    node_graph: Any,
    *,
    gil_path: Path | None,
    target_id: int | None,
) -> ValidatedGraphSnapshot:
    if isinstance(node_graph, ValidatedGraphSnapshot):
        return ValidatedGraphSnapshot(
            graph_id=node_graph.graph_id,
            graph_scope=node_graph.graph_scope,
            graph_model=node_graph.graph_model,
            graph_data=dict(node_graph.graph_data or {}),
            graph_config=node_graph.graph_config,
            variable_metadata=dict(node_graph.variable_metadata or {}),
            target_gil_path=gil_path if gil_path is not None else node_graph.target_gil_path,
            target_id=target_id if target_id is not None else node_graph.target_id,
            workspace_root=node_graph.workspace_root,
        )

    graph_config = getattr(node_graph, "graph_config", None)
    graph_data = getattr(node_graph, "graph_data", None)
    graph_model = getattr(node_graph, "graph_model", None)
    if graph_model is None or not isinstance(graph_data, dict):
        raise TypeError("export_to_gsts_ir 需要已校验的 graph_model + graph_data 快照。")

    graph_id = str(
        getattr(node_graph, "graph_id", "")
        or getattr(graph_config, "graph_id", "")
        or getattr(graph_model, "graph_id", "")
    ).strip()
    graph_scope = str(
        getattr(node_graph, "graph_scope", "")
        or getattr(graph_config, "graph_type", "")
        or "server"
    ).strip()
    return ValidatedGraphSnapshot(
        graph_id=graph_id,
        graph_scope=graph_scope,
        graph_model=graph_model,
        graph_data=dict(graph_data),
        graph_config=graph_config,
        variable_metadata=dict(getattr(node_graph, "variable_metadata", {}) or {}),
        target_gil_path=gil_path if gil_path is not None else getattr(node_graph, "target_gil_path", None),
        target_id=target_id if target_id is not None else getattr(node_graph, "target_id", None),
        workspace_root=getattr(node_graph, "workspace_root", None),
    )


def _ordered_node_ids(snapshot: ValidatedGraphSnapshot, cloned_model) -> list[str]:
    ordered: list[str] = []
    nodes_payload = snapshot.graph_data.get("nodes")
    if isinstance(nodes_payload, list):
        for item in nodes_payload:
            if not isinstance(item, dict):
                continue
            node_id = str(item.get("id") or "").strip()
            if node_id and node_id in cloned_model.nodes and node_id not in ordered:
                ordered.append(node_id)
    for node_id in sorted(cloned_model.nodes.keys()):
        if node_id not in ordered:
            ordered.append(node_id)
    return ordered


def _graph_variable_map(graph_variables: list[dict[str, Any]]) -> dict[str, GraphVariableConfig]:
    result: dict[str, GraphVariableConfig] = {}
    for item in graph_variables or []:
        if not isinstance(item, dict):
            continue
        variable = GraphVariableConfig.deserialize(item)
        result[str(variable.name)] = variable
    return result


def _build_node_type_id_map(scope: str) -> dict[str, int]:
    mapping_path = (_repo_root() / "private_extensions" / "ugc_file_tools" / "graph_ir" / "node_type_semantic_map.json").resolve()
    if not mapping_path.is_file():
        return {}
    obj = json.loads(mapping_path.read_text(encoding="utf-8"))
    result: dict[str, int] = {}
    for raw_type_id, payload in (obj or {}).items():
        if not isinstance(payload, dict):
            continue
        if str(payload.get("scope") or "").strip().lower() != str(scope or "server").strip().lower():
            continue
        title = str(payload.get("graph_generater_node_name") or "").strip()
        if not title:
            continue
        try:
            result[title] = int(raw_type_id)
        except (TypeError, ValueError):
            continue
    return result


def _build_enum_context(scope: str) -> tuple[dict[str, int], dict[int, dict[str, Any]], dict[int, dict[str, Any]], Any]:
    _ensure_private_extensions_importable()
    from ugc_file_tools.node_graph_semantics.enum_codec import (
        _infer_enum_id_from_node_def_port,  # type: ignore[attr-defined]
        build_entry_by_id_map,
        load_node_data_index_doc,
    )

    node_data_doc = load_node_data_index_doc()
    node_entry_by_id = build_entry_by_id_map(node_data_doc.get("NodesList"))
    enum_entry_by_id = build_entry_by_id_map(node_data_doc.get("EnumList"))
    return _build_node_type_id_map(scope), node_entry_by_id, enum_entry_by_id, _infer_enum_id_from_node_def_port


def _safe_declared_type(node_def: NodeDef | None, port_name: str, *, is_input: bool) -> str:
    if node_def is None:
        return ""
    source = node_def.input_types if is_input else node_def.output_types
    return normalize_type_name(source.get(port_name))


def _safe_effective_type(node_model: Any, port_name: str, *, is_input: bool) -> str:
    source = getattr(node_model, "effective_input_types" if is_input else "effective_output_types", None)
    if isinstance(source, dict):
        return normalize_type_name(source.get(port_name))
    return ""


def _is_exec_port(node_model: Any, port_name: str, *, is_input: bool) -> bool:
    effective = _safe_effective_type(node_model, port_name, is_input=is_input)
    if is_flow_type(effective):
        return True
    return is_flow_port_name(str(port_name or ""))


def _select_graph_variable_from_node(node_model: Any, variables_by_name: dict[str, GraphVariableConfig]) -> GraphVariableConfig | None:
    constants = getattr(node_model, "input_constants", None)
    if not isinstance(constants, dict) or not variables_by_name:
        return None
    for key, raw_value in constants.items():
        if "变量" not in str(key or ""):
            continue
        candidate = variables_by_name.get(str(raw_value or ""))
        if candidate is not None:
            return candidate
    return None


def _resolve_struct_info(
    *,
    type_text: str,
    variable_config: GraphVariableConfig | None,
    node_model: Any | None,
    cloned_model: Any | None,
) -> StructTypeInfo | None:
    struct_info = parse_struct_type(type_text)
    if struct_info is not None and struct_info.struct_name:
        return struct_info
    if variable_config is not None and variable_config.struct_name:
        ir_type = "struct_list" if map_port_type_to_ir(variable_config.variable_type) == "struct_list" else "struct"
        return StructTypeInfo(ir_type=ir_type, struct_name=str(variable_config.struct_name))
    if node_model is None or cloned_model is None:
        return None
    metadata = getattr(cloned_model, "metadata", {}) or {}
    bindings = metadata.get("struct_bindings")
    if isinstance(bindings, dict):
        binding_payload = bindings.get(str(getattr(node_model, "id", "") or ""))
        if isinstance(binding_payload, dict):
            struct_name = str(binding_payload.get("struct_name") or "").strip()
            if struct_name:
                return StructTypeInfo(ir_type="struct", struct_name=struct_name)
    return None


def _resolve_dict_info(
    *,
    type_text: str,
    node_def: NodeDef | None,
    port_name: str,
    is_input: bool,
    variable_config: GraphVariableConfig | None,
) -> DictTypeInfo:
    declared = _safe_declared_type(node_def, port_name, is_input=is_input)
    if normalize_type_name(declared) and normalize_type_name(declared) != "字典":
        return resolve_dict_type_info(declared_type=declared)
    fallback_key = variable_config.dict_key_type if variable_config is not None else None
    fallback_value = variable_config.dict_value_type if variable_config is not None else None
    return resolve_dict_type_info(
        declared_type=type_text,
        fallback_key_type=fallback_key,
        fallback_value_type=fallback_value,
    )


def _resolve_enum_name(
    *,
    node_model: Any,
    node_def: NodeDef | None,
    port_name: str,
    input_index: int,
    enum_context: tuple[dict[str, int], dict[int, dict[str, Any]], dict[int, dict[str, Any]], Any] | None,
) -> str:
    if enum_context is None:
        raise UnsupportedExportError(f"枚举连线缺少 node_data 元数据：{getattr(node_model, 'title', '')}.{port_name}")
    node_type_id_by_title, node_entry_by_id, enum_entry_by_id, infer_enum_id_from_node_def_port = enum_context
    node_title = str(getattr(node_model, "title", "") or "").strip()
    enum_id: int | None = None
    node_type_id = node_type_id_by_title.get(node_title)
    if isinstance(node_type_id, int):
        node_entry = node_entry_by_id.get(int(node_type_id))
        if isinstance(node_entry, dict):
            inputs = node_entry.get("Inputs")
            if isinstance(inputs, list) and 0 <= int(input_index) < len(inputs):
                raw_token = str(inputs[int(input_index)] or "").strip()
                if raw_token.startswith("E<") and raw_token.endswith(">"):
                    inner = raw_token[2:-1].strip()
                    if inner.lstrip("-").isdigit():
                        enum_id = int(inner)
    if enum_id is None and node_def is not None:
        options = dict(getattr(node_def, "input_enum_options", {}) or {}).get(port_name)
        if isinstance(options, list) and options:
            enum_id = infer_enum_id_from_node_def_port(
                port_name=str(port_name),
                options_text=[str(item) for item in options],
                enum_entry_by_id=enum_entry_by_id,
            )
    if enum_id is None:
        raise UnsupportedExportError(f"无法推断枚举端口类型：{node_title}.{port_name}")
    enum_entry = enum_entry_by_id.get(int(enum_id))
    if not isinstance(enum_entry, dict):
        raise UnsupportedExportError(f"枚举端口映射到了不存在的 enum_id={enum_id}：{node_title}.{port_name}")
    enum_name = str(enum_entry.get("Name") or "").strip().lower()
    if not enum_name:
        raise UnsupportedExportError(f"枚举端口缺少枚举名称：enum_id={enum_id} {node_title}.{port_name}")
    return enum_name


def _build_literal_argument(
    *,
    port_type_text: str,
    raw_value: Any,
    label: str,
    dict_info: DictTypeInfo | None,
) -> dict[str, Any] | None:
    ir_type = map_port_type_to_ir(port_type_text)
    if raw_value is None and ir_type in {"entity", "struct", "local_variable"}:
        return {"type": ir_type, "value": None}
    if raw_value is None:
        return None
    value = coerce_literal_value(ir_type, raw_value, label=label, dict_info=dict_info)
    payload = {"type": ir_type, "value": value}
    if ir_type == "dict":
        if dict_info is None:
            raise UnsupportedExportError(f"{label} 缺少字典元数据。")
        payload["dict"] = {"k": dict_info.key_ir_type, "v": dict_info.value_ir_type}
    return payload


def _build_variable_ir(variable: GraphVariableConfig) -> dict[str, Any]:
    label = f"节点图变量<{variable.name}>"
    type_text = normalize_type_name(variable.variable_type)
    ir_type = map_port_type_to_ir(type_text)
    payload: dict[str, Any] = {
        "name": str(variable.name),
        "type": ir_type,
    }
    dict_info: DictTypeInfo | None = None
    if ir_type == "dict":
        dict_info = resolve_dict_type_info(
            declared_type=type_text,
            fallback_key_type=variable.dict_key_type,
            fallback_value_type=variable.dict_value_type,
        )
        payload["dict"] = {"k": dict_info.key_ir_type, "v": dict_info.value_ir_type}

    struct_info = _resolve_struct_info(
        type_text=type_text,
        variable_config=variable,
        node_model=None,
        cloned_model=None,
    )
    if ir_type in {"struct", "struct_list"} and struct_info is None:
        raise UnsupportedExportError(f"{label} 缺少结构体元数据，无法无损导出。")

    if variable.default_value is not None or ir_type in {"entity", "struct", "local_variable"}:
        payload["value"] = coerce_literal_value(ir_type, variable.default_value, label=label, dict_info=dict_info)
    if ir_type.endswith("_list"):
        default_list = variable.default_value if isinstance(variable.default_value, list) else []
        payload["length"] = len(default_list)
    return payload


def export_to_gsts_ir(
    node_graph: Any,
    *,
    out_dir: Path | None = None,
    gil_path: Path | None = None,
    target_id: int | None = None,
) -> IrExportResult:
    snapshot = _coerce_snapshot(node_graph, gil_path=gil_path, target_id=target_id)
    export_dir = Path(out_dir).resolve() if out_dir is not None else _default_output_dir(snapshot)
    export_dir.mkdir(parents=True, exist_ok=True)

    cloned_model = snapshot.graph_model.clone()
    GraphSemanticPass.apply(cloned_model)

    graph_name = str(
        getattr(snapshot.graph_config, "name", "")
        or getattr(cloned_model, "graph_name", "")
        or snapshot.graph_id
    ).strip() or snapshot.graph_id
    graph_scope = str(snapshot.graph_scope or "server").strip().lower() or "server"
    graph_id_int = resolve_graph_id_int(
        graph_name=graph_name,
        graph_resource_key=snapshot.graph_id,
        scope=graph_scope,
        gil_path=Path(gil_path).resolve() if gil_path is not None else snapshot.target_gil_path,
    )

    node_defs_by_name, node_defs_by_key, composite_node_def_by_id = _load_node_library_maps(
        snapshot.workspace_root,
        graph_scope,
    )
    ordered_node_ids = _ordered_node_ids(snapshot, cloned_model)
    node_id_map = {node_id: index for index, node_id in enumerate(ordered_node_ids, start=1)}
    variables_by_name = _graph_variable_map(list(getattr(cloned_model, "graph_variables", []) or []))

    enum_context = None
    try:
        enum_context = _build_enum_context(graph_scope)
    except Exception:
        enum_context = None

    incoming_edges: dict[tuple[str, str], Any] = {}
    outgoing_edges_by_port: dict[tuple[str, str], list[Any]] = {}
    for edge in cloned_model.edges.values():
        incoming_edges[(str(edge.dst_node), str(edge.dst_port))] = edge
        outgoing_edges_by_port.setdefault((str(edge.src_node), str(edge.src_port)), []).append(edge)

    ir_nodes: list[dict[str, Any]] = []
    warnings: list[str] = []
    unsupported_nodes: list[str] = []

    for node_id in ordered_node_ids:
        node_model = cloned_model.nodes[node_id]
        node_def = _resolve_node_def(
            node_model,
            node_defs_by_name=node_defs_by_name,
            node_defs_by_key=node_defs_by_key,
            composite_node_def_by_id=composite_node_def_by_id,
        )
        if node_def is not None and bool(getattr(node_def, "is_composite", False)):
            unsupported_nodes.append(f"{node_model.title}<{node_id}>")
            continue

        data_input_ports = [port.name for port in (node_model.inputs or []) if not _is_exec_port(node_model, port.name, is_input=True)]
        data_output_ports = [port.name for port in (node_model.outputs or []) if not _is_exec_port(node_model, port.name, is_input=False)]
        exec_input_ports = [port.name for port in (node_model.inputs or []) if _is_exec_port(node_model, port.name, is_input=True)]
        exec_output_ports = [port.name for port in (node_model.outputs or []) if _is_exec_port(node_model, port.name, is_input=False)]

        output_data_index_by_name = {port_name: index for index, port_name in enumerate(data_output_ports)}
        output_exec_index_by_name = {port_name: index for index, port_name in enumerate(exec_output_ports)}
        variable_config = _select_graph_variable_from_node(node_model, variables_by_name)

        args: list[dict[str, Any] | None] = []
        for input_index, port_name in enumerate(data_input_ports):
            edge = incoming_edges.get((str(node_model.id), str(port_name)))
            input_type_text = _safe_effective_type(node_model, port_name, is_input=True) or _safe_declared_type(node_def, port_name, is_input=True)
            if not input_type_text:
                raise UnsupportedExportError(f"节点输入端口缺少类型信息：{node_model.title}.{port_name}")

            dict_info = None
            ir_type = map_port_type_to_ir(input_type_text)
            if ir_type == "dict":
                dict_info = _resolve_dict_info(
                    type_text=input_type_text,
                    node_def=node_def,
                    port_name=port_name,
                    is_input=True,
                    variable_config=variable_config,
                )
            if ir_type in {"struct", "struct_list"}:
                struct_info = _resolve_struct_info(
                    type_text=input_type_text,
                    variable_config=variable_config,
                    node_model=node_model,
                    cloned_model=cloned_model,
                )
                if struct_info is None:
                    raise UnsupportedExportError(f"结构体端口缺少绑定元数据：{node_model.title}.{port_name}")

            if edge is not None:
                src_node = cloned_model.nodes.get(str(edge.src_node))
                if src_node is None:
                    raise UnsupportedExportError(f"连线引用了不存在的源节点：{edge.src_node}")
                src_output_ports = [port.name for port in (src_node.outputs or []) if not _is_exec_port(src_node, port.name, is_input=False)]
                source_index_map = {name: idx for idx, name in enumerate(src_output_ports)}
                source_index = source_index_map.get(str(edge.src_port))
                if source_index is None:
                    raise UnsupportedExportError(f"无法确定数据输出端口索引：{src_node.title}.{edge.src_port}")

                conn_value: dict[str, Any] = {
                    "node_id": node_id_map[str(src_node.id)],
                    "index": int(source_index),
                    "type": ir_type,
                }
                if ir_type == "dict":
                    if dict_info is None:
                        raise UnsupportedExportError(f"字典连线缺少元数据：{node_model.title}.{port_name}")
                    conn_value["dict"] = {"k": dict_info.key_ir_type, "v": dict_info.value_ir_type}
                if ir_type == "enum":
                    conn_value["enum"] = _resolve_enum_name(
                        node_model=node_model,
                        node_def=node_def,
                        port_name=port_name,
                        input_index=input_index,
                        enum_context=enum_context,
                    )
                args.append({"type": "conn", "value": conn_value})
                continue

            constants = getattr(node_model, "input_constants", {}) or {}
            if port_name not in constants:
                args.append(None)
                continue
            args.append(
                _build_literal_argument(
                    port_type_text=input_type_text,
                    raw_value=constants.get(port_name),
                    label=f"{node_model.title}.{port_name}",
                    dict_info=dict_info,
                )
            )

        next_edges: list[dict[str, Any]] = []
        for port_name in exec_output_ports:
            for edge in outgoing_edges_by_port.get((str(node_model.id), str(port_name)), []):
                dst_node = cloned_model.nodes.get(str(edge.dst_node))
                if dst_node is None:
                    raise UnsupportedExportError(f"流程连线引用了不存在的目标节点：{edge.dst_node}")
                dst_exec_inputs = [port.name for port in (dst_node.inputs or []) if _is_exec_port(dst_node, port.name, is_input=True)]
                target_index_map = {name: idx for idx, name in enumerate(dst_exec_inputs)}
                target_index = target_index_map.get(str(edge.dst_port))
                if target_index is None:
                    raise UnsupportedExportError(f"无法确定执行输入端口索引：{dst_node.title}.{edge.dst_port}")
                next_edges.append(
                    {
                        "node_id": node_id_map[str(dst_node.id)],
                        "source_index": int(output_exec_index_by_name[port_name]),
                        "target_index": int(target_index),
                    }
                )

        ir_node: dict[str, Any] = {
            "id": node_id_map[node_id],
            "type": str(node_model.title),
            "position": [float(node_model.pos[0]), float(node_model.pos[1])],
        }
        if args:
            ir_node["args"] = args
        if next_edges:
            ir_node["next"] = next_edges
        ir_nodes.append(ir_node)

    if unsupported_nodes:
        raise UnsupportedExportError(
            "当前直编链路暂不支持复合节点实例，请先展开或替换这些节点："
            + "、".join(unsupported_nodes)
        )

    variables_ir = [_build_variable_ir(variable) for variable in variables_by_name.values()]
    ir_payload: dict[str, Any] = {
        "ir_version": 1,
        "ir_type": "node_graph",
        "graph": {
            "id": int(graph_id_int),
            "name": graph_name,
            "type": graph_scope,
        },
        "nodes": ir_nodes,
    }
    if variables_ir:
        ir_payload["variables"] = variables_ir

    ir_path = (export_dir / f"{snapshot.graph_id}.gsts.ir.json").resolve()
    ir_path.write_text(json.dumps(ir_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    report_payload = {
        "graph_id": snapshot.graph_id,
        "graph_scope": graph_scope,
        "graph_name": graph_name,
        "graph_id_int": int(graph_id_int),
        "ir_path": str(ir_path),
        "node_id_map": node_id_map,
        "warnings": warnings,
        "unsupported_nodes": unsupported_nodes,
    }
    report_path = (export_dir / f"{snapshot.graph_id}.gsts.export.report.json").resolve()
    report_path.write_text(json.dumps(report_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    return IrExportResult(
        ir_path=ir_path,
        graph_id_int=int(graph_id_int),
        node_id_map=node_id_map,
        warnings=warnings,
        unsupported_nodes=unsupported_nodes,
        report_path=report_path,
    )
