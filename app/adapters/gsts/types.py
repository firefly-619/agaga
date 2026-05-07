from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from engine.graph.models.graph_model import GraphModel


@dataclass(frozen=True, slots=True)
class DictTypeInfo:
    key_source_type: str
    value_source_type: str
    key_ir_type: str
    value_ir_type: str


@dataclass(frozen=True, slots=True)
class ValidatedGraphSnapshot:
    graph_id: str
    graph_scope: str
    graph_model: GraphModel
    graph_data: dict[str, Any]
    graph_config: Any | None = None
    variable_metadata: dict[str, Any] = field(default_factory=dict)
    target_gil_path: Path | None = None
    target_id: int | None = None
    workspace_root: Path | None = None


@dataclass(frozen=True, slots=True)
class IrExportResult:
    ir_path: Path
    graph_id_int: int
    node_id_map: dict[str, int]
    warnings: list[str] = field(default_factory=list)
    unsupported_nodes: list[str] = field(default_factory=list)
    report_path: Path | None = None


@dataclass(frozen=True, slots=True)
class InjectRequest:
    ir_path: Path
    mode: str = "compile-inject"
    gil_path: Path | None = None
    target_id: int | None = None
    report_path: Path | None = None
    out_gia_path: Path | None = None
    cwd: Path | None = None


@dataclass(frozen=True, slots=True)
class InjectJobResult:
    exit_code: int
    gia_path: Path | None = None
    gil_out_path: Path | None = None
    report_path: Path | None = None
    stderr_tail: list[str] = field(default_factory=list)
    diagnostics: list[str] = field(default_factory=list)


class UnsupportedExportError(RuntimeError):
    """Raised when a graph cannot be exported to genshin-ts IR losslessly."""


EventCallback = Callable[[dict[str, Any]], None]
