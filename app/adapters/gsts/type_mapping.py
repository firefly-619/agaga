from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from engine.type_registry import (
    TYPE_BOOLEAN,
    TYPE_CAMP,
    TYPE_COMPONENT_ID,
    TYPE_CONFIG_ID,
    TYPE_DICT,
    TYPE_ENTITY,
    TYPE_ENUM,
    TYPE_FLOAT,
    TYPE_FLOW,
    TYPE_GUID,
    TYPE_INTEGER,
    TYPE_STRING,
    TYPE_STRUCT,
    TYPE_SUFFIX_LIST,
    TYPE_VECTOR3,
    parse_typed_dict_alias,
)

from .types import DictTypeInfo, UnsupportedExportError

TYPE_LOCAL_VARIABLE = "局部变量"
TYPE_PREFAB_ID = "预制体ID"

_BASE_TYPE_TO_IR: dict[str, str] = {
    TYPE_BOOLEAN: "bool",
    TYPE_INTEGER: "int",
    TYPE_FLOAT: "float",
    TYPE_STRING: "str",
    TYPE_VECTOR3: "vec3",
    TYPE_GUID: "guid",
    TYPE_ENTITY: "entity",
    TYPE_PREFAB_ID: "prefab_id",
    TYPE_COMPONENT_ID: "prefab_id",
    TYPE_CONFIG_ID: "config_id",
    TYPE_CAMP: "faction",
    TYPE_DICT: "dict",
    TYPE_STRUCT: "struct",
    TYPE_ENUM: "enum",
    TYPE_LOCAL_VARIABLE: "local_variable",
}

_DICT_KEY_TYPES = {
    "str",
    "int",
    "entity",
    "guid",
    "faction",
    "config_id",
    "prefab_id",
}

_DICT_VALUE_TYPES = {
    "bool",
    "int",
    "float",
    "str",
    "vec3",
    "guid",
    "entity",
    "prefab_id",
    "config_id",
    "faction",
    "struct",
    "bool_list",
    "int_list",
    "float_list",
    "str_list",
    "vec3_list",
    "guid_list",
    "entity_list",
    "prefab_id_list",
    "config_id_list",
    "faction_list",
    "struct_list",
}


@dataclass(frozen=True, slots=True)
class StructTypeInfo:
    ir_type: str
    struct_name: str


def normalize_type_name(type_name: object) -> str:
    return str(type_name or "").strip()


def is_flow_type(type_name: object) -> bool:
    return normalize_type_name(type_name) == TYPE_FLOW


def parse_struct_type(type_name: object) -> StructTypeInfo | None:
    text = normalize_type_name(type_name)
    if text.startswith("结构体<") and text.endswith(">"):
        return StructTypeInfo(ir_type="struct", struct_name=text[4:-1].strip())
    if text.startswith("结构体列表<") and text.endswith(">"):
        return StructTypeInfo(ir_type="struct_list", struct_name=text[6:-1].strip())
    return None


def map_port_type_to_ir(type_name: object) -> str:
    text = normalize_type_name(type_name)
    if not text:
        raise UnsupportedExportError("遇到空端口类型，无法导出到 genshin-ts IR。")

    struct_info = parse_struct_type(text)
    if struct_info is not None:
        return struct_info.ir_type

    typed_dict, _, _ = parse_typed_dict_alias(text)
    if typed_dict:
        return "dict"

    base = _BASE_TYPE_TO_IR.get(text)
    if base is not None:
        return base

    if text.endswith(TYPE_SUFFIX_LIST):
        base_name = text[: -len(TYPE_SUFFIX_LIST)].strip()
        base_ir = _BASE_TYPE_TO_IR.get(base_name)
        if base_ir is None:
            raise UnsupportedExportError(f"暂不支持的列表类型：{text}")
        if base_ir in {"dict", "enum", "local_variable"}:
            raise UnsupportedExportError(f"genshin-ts IR 不支持该列表类型：{text}")
        return f"{base_ir}_list"

    raise UnsupportedExportError(f"无法映射到 genshin-ts IR 的类型：{text}")


def resolve_dict_type_info(
    *,
    declared_type: object,
    fallback_key_type: object | None = None,
    fallback_value_type: object | None = None,
) -> DictTypeInfo:
    type_text = normalize_type_name(declared_type)
    parsed, key_type, value_type = parse_typed_dict_alias(type_text)
    if not parsed:
        key_type = normalize_type_name(fallback_key_type)
        value_type = normalize_type_name(fallback_value_type)

    if not key_type or not value_type:
        raise UnsupportedExportError(f"字典类型缺少键值元数据：{type_text or TYPE_DICT}")

    key_ir = map_port_type_to_ir(key_type)
    value_ir = map_port_type_to_ir(value_type)
    if key_ir not in _DICT_KEY_TYPES:
        raise UnsupportedExportError(f"genshin-ts 不支持该字典键类型：{key_type}")
    if value_ir not in _DICT_VALUE_TYPES:
        raise UnsupportedExportError(f"genshin-ts 不支持该字典值类型：{value_type}")

    return DictTypeInfo(
        key_source_type=key_type,
        value_source_type=value_type,
        key_ir_type=key_ir,
        value_ir_type=value_ir,
    )


def _coerce_int(value: Any, *, label: str) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float):
        if int(value) != value:
            raise UnsupportedExportError(f"{label} 不是整数：{value!r}")
        return int(value)
    if isinstance(value, str):
        text = value.strip()
        if text.startswith("-") and text[1:].isdigit():
            return int(text)
        if text.isdigit():
            return int(text)
    raise UnsupportedExportError(f"{label} 不是可序列化的整数：{value!r}")


def _coerce_float(value: Any, *, label: str) -> float:
    if isinstance(value, bool):
        return float(int(value))
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        text = value.strip()
        try:
            return float(text)
        except ValueError as exc:
            raise UnsupportedExportError(f"{label} 不是可序列化的浮点数：{value!r}") from exc
    raise UnsupportedExportError(f"{label} 不是可序列化的浮点数：{value!r}")


def _coerce_bool(value: Any, *, label: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return bool(value)
    if isinstance(value, str):
        text = value.strip().lower()
        mapping = {
            "true": True,
            "false": False,
            "1": True,
            "0": False,
            "yes": True,
            "no": False,
            "是": True,
            "否": False,
        }
        if text in mapping:
            return mapping[text]
    raise UnsupportedExportError(f"{label} 不是可序列化的布尔值：{value!r}")


def _coerce_vec3(value: Any, *, label: str) -> list[float]:
    if isinstance(value, dict):
        parts = [value.get("x"), value.get("y"), value.get("z")]
    elif isinstance(value, (list, tuple)):
        parts = list(value)
    else:
        raise UnsupportedExportError(f"{label} 不是可序列化的三维向量：{value!r}")
    if len(parts) != 3:
        raise UnsupportedExportError(f"{label} 不是长度为 3 的三维向量：{value!r}")
    return [
        _coerce_float(parts[0], label=f"{label}.x"),
        _coerce_float(parts[1], label=f"{label}.y"),
        _coerce_float(parts[2], label=f"{label}.z"),
    ]


def _coerce_list_items(base_ir_type: str, value: Any, *, label: str) -> list[Any]:
    if not isinstance(value, list):
        raise UnsupportedExportError(f"{label} 不是可序列化的列表：{value!r}")
    return [coerce_literal_value(base_ir_type, item, label=f"{label}[{index}]") for index, item in enumerate(value)]


def _coerce_dict_value(value: Any, *, dict_info: DictTypeInfo, label: str) -> dict[Any, Any]:
    if not isinstance(value, dict):
        raise UnsupportedExportError(f"{label} 不是可序列化的字典：{value!r}")
    result: dict[Any, Any] = {}
    for raw_key, raw_item in value.items():
        key = coerce_literal_value(dict_info.key_ir_type, raw_key, label=f"{label}.key")
        item = coerce_literal_value(dict_info.value_ir_type, raw_item, label=f"{label}[{raw_key!r}]")
        result[key] = item
    return result


def coerce_literal_value(
    ir_type: str,
    value: Any,
    *,
    label: str,
    dict_info: DictTypeInfo | None = None,
) -> Any:
    if ir_type == "bool":
        return _coerce_bool(value, label=label)
    if ir_type in {"int", "guid", "entity", "prefab_id", "config_id", "faction"}:
        if ir_type == "entity" and value is None:
            return None
        return _coerce_int(value, label=label)
    if ir_type == "float":
        return _coerce_float(value, label=label)
    if ir_type == "str":
        return str(value)
    if ir_type == "vec3":
        return _coerce_vec3(value, label=label)
    if ir_type.endswith("_list"):
        return _coerce_list_items(ir_type[: -len("_list")], value, label=label)
    if ir_type == "dict":
        if dict_info is None:
            raise UnsupportedExportError(f"{label} 缺少字典类型元数据。")
        return _coerce_dict_value(value, dict_info=dict_info, label=label)
    if ir_type == "enum":
        return str(value)
    if ir_type == "struct":
        if value is None:
            return None
        raise UnsupportedExportError(f"{label} 包含结构体字面量，当前 genshin-ts 运行时不支持。")
    if ir_type == "struct_list":
        if not isinstance(value, list):
            raise UnsupportedExportError(f"{label} 不是结构体列表：{value!r}")
        if any(item is not None for item in value):
            raise UnsupportedExportError(f"{label} 包含结构体列表字面量，当前 genshin-ts 运行时不支持。")
        return [None for _ in value]
    if ir_type == "local_variable":
        if value is None:
            return None
        raise UnsupportedExportError(f"{label} 包含局部变量句柄字面量，无法无损导出。")
    raise UnsupportedExportError(f"{label} 的 IR 类型暂不支持：{ir_type}")
