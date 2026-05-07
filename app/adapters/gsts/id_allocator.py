from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any


_GRAPH_ID_INT_RE = re.compile(r"_(\d{10})(?:__|$)")
_SCOPE_MASKS: dict[str, int] = {
    "server": 0x40000000,
    "client": 0x40800000,
}


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _ensure_private_extensions_importable() -> None:
    private_extensions_root = (_repo_root() / "private_extensions").resolve()
    if str(private_extensions_root) not in sys.path:
        sys.path.insert(0, str(private_extensions_root))


def extract_graph_id_int_from_resource_key(resource_key: object) -> int | None:
    match = _GRAPH_ID_INT_RE.search(str(resource_key or ""))
    if match is None:
        return None
    return int(match.group(1))


def scope_mask_for(scope: object) -> int:
    scope_text = str(scope or "").strip().lower() or "server"
    if scope_text not in _SCOPE_MASKS:
        raise ValueError(f"未知 graph scope：{scope_text!r}")
    return _SCOPE_MASKS[scope_text]


def _iter_existing_graph_entries_from_gil(gil_path: Path) -> list[dict[str, Any]]:
    _ensure_private_extensions_importable()

    from ugc_file_tools.node_graph_writeback.gil_dump import dump_gil_to_raw_json_object, get_payload_root

    raw_dump = dump_gil_to_raw_json_object(Path(gil_path).resolve())
    payload_root = get_payload_root(raw_dump)
    section10 = payload_root.get("10")
    if not isinstance(section10, dict):
        return []
    groups = section10.get("1")
    if isinstance(groups, dict):
        groups = [groups]
    if not isinstance(groups, list):
        return []

    entries: list[dict[str, Any]] = []
    for group in groups:
        if not isinstance(group, dict):
            continue
        group_entries = group.get("1")
        if isinstance(group_entries, dict):
            group_entries = [group_entries]
        if not isinstance(group_entries, list):
            continue
        for entry in group_entries:
            if isinstance(entry, dict):
                entries.append(entry)
    return entries


def _graph_name_matches(candidate: str, expected: str) -> bool:
    if not candidate or not expected:
        return False
    if candidate == expected:
        return True
    return candidate == f"_GSTS_{expected}"


def find_existing_graph_id_by_name(gil_path: Path, graph_name: str) -> int | None:
    for entry in _iter_existing_graph_entries_from_gil(gil_path):
        entry_name = str(entry.get("2") or "").strip()
        header = entry.get("1")
        if isinstance(header, list) and header and isinstance(header[0], dict):
            header = header[0]
        if not isinstance(header, dict):
            continue
        graph_id = header.get("5")
        if _graph_name_matches(entry_name, graph_name) and isinstance(graph_id, int):
            return int(graph_id)
    return None


def collect_existing_graph_ids(gil_path: Path) -> list[int]:
    ids: list[int] = []
    for entry in _iter_existing_graph_entries_from_gil(gil_path):
        header = entry.get("1")
        if isinstance(header, list) and header and isinstance(header[0], dict):
            header = header[0]
        if not isinstance(header, dict):
            continue
        graph_id = header.get("5")
        if isinstance(graph_id, int):
            ids.append(int(graph_id))
    return ids


def choose_next_graph_id(*, existing_graph_ids: list[int], scope_mask: int) -> int:
    existing_set = {int(value) for value in existing_graph_ids}
    scoped = [int(value) for value in existing_graph_ids if (int(value) & 0xFF800000) == int(scope_mask)]
    if not scoped:
        candidate = int(scope_mask) | 1
        while candidate in existing_set:
            candidate += 1
        return int(candidate)
    candidate = max(scoped) + 1
    while candidate in existing_set:
        candidate += 1
    return int(candidate)


def resolve_graph_id_int(
    *,
    graph_name: str,
    graph_resource_key: str,
    scope: str,
    gil_path: Path | None,
) -> int:
    if gil_path is not None and Path(gil_path).is_file():
        existing = find_existing_graph_id_by_name(Path(gil_path), graph_name)
        if existing is not None:
            return int(existing)

    embedded = extract_graph_id_int_from_resource_key(graph_resource_key)
    if embedded is not None:
        return int(embedded)

    mask = scope_mask_for(scope)
    existing_ids = collect_existing_graph_ids(Path(gil_path)) if gil_path is not None and Path(gil_path).is_file() else []
    return choose_next_graph_id(existing_graph_ids=existing_ids, scope_mask=mask)
