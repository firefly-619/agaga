"""Persist and restore lightweight UI session state."""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from PyQt6 import QtCore

from app.models.view_modes import ViewMode
from app.runtime.ui_session_state import load_last_session_state, save_last_session_state
from app.ui.graph.library_pages.library_scaffold import LibrarySelection
from app.ui.todo.runtime.current_todo_resolver import build_context_from_host
from engine.configs.resource_types import ResourceType

_LOGGER = logging.getLogger(__name__)


class UiSessionStateMixin:
    def _peek_last_session_view_mode(self) -> str | None:
        workspace_path = self.app_state.workspace_path
        loaded_state = load_last_session_state(workspace_path)
        if not isinstance(loaded_state, dict):
            return None
        if loaded_state.get("schema_version") != 1:
            return None

        view_mode_identifier = loaded_state.get("view_mode")
        if not isinstance(view_mode_identifier, str):
            return None
        view_mode_text = str(view_mode_identifier).strip()
        return view_mode_text or None

    def _serialize_library_selection(self, selection: Optional[LibrarySelection]) -> Optional[Dict[str, Any]]:
        if selection is None:
            return None
        selection_context: Optional[Dict[str, Any]]
        if isinstance(selection.context, dict):
            selection_context = selection.context
        else:
            selection_context = None
        return {
            "kind": selection.kind,
            "id": selection.id,
            "context": selection_context,
        }

    def _deserialize_library_selection(self, payload: Dict[str, Any]) -> Optional[LibrarySelection]:
        if not isinstance(payload, dict):
            return None
        kind_value = payload.get("kind")
        identifier_value = payload.get("id")
        if not isinstance(kind_value, str) or not isinstance(identifier_value, str):
            return None
        context_value = payload.get("context")
        if context_value is not None and not isinstance(context_value, dict):
            context_value = None
        return LibrarySelection(
            kind=kind_value,
            id=identifier_value,
            context=context_value,
        )

    def _get_realized_page_for_session_state(self, attr_name: str) -> Any | None:
        get_realized_page = getattr(self, "_get_realized_central_page", None)
        if not callable(get_realized_page):
            return None
        return get_realized_page(attr_name)

    def _ensure_page_for_session_restore(self, attr_name: str) -> Any | None:
        ensure_page = getattr(self, "_ensure_central_page_realized", None)
        if not callable(ensure_page):
            return None
        return ensure_page(attr_name)

    def _build_ui_session_state_payload(self) -> Dict[str, Any]:
        state_payload: Dict[str, Any] = {}

        current_view_mode: Optional[ViewMode] = None
        if hasattr(self, "central_stack"):
            mode_index = self.central_stack.currentIndex()
            current_view_mode = ViewMode.from_index(mode_index)
        if current_view_mode is not None:
            state_payload["view_mode"] = current_view_mode.to_string()

        if hasattr(self, "package_controller"):
            current_package_identifier = getattr(self.package_controller, "current_package_id", None)
            if isinstance(current_package_identifier, str) and current_package_identifier:
                state_payload["package_id"] = current_package_identifier

        selections: Dict[str, Any] = {}
        selection_attrs = (
            ("template", "template_widget"),
            ("placement", "placement_widget"),
            ("combat", "combat_widget"),
            ("management", "management_widget"),
            ("graph_library", "graph_library_widget"),
            ("packages", "package_library_widget"),
        )
        for key, attr_name in selection_attrs:
            widget = self._get_realized_page_for_session_state(attr_name)
            get_selection = getattr(widget, "get_selection", None) if widget is not None else None
            if not callable(get_selection):
                continue
            serialized = self._serialize_library_selection(get_selection())
            if serialized is not None:
                selections[key] = serialized

        if selections:
            state_payload["selections"] = selections

        todo_widget = self._get_realized_page_for_session_state("todo_widget")
        if todo_widget is not None:
            todo_context = build_context_from_host(todo_widget)
            state_payload["todo"] = {
                "selected_todo_id": todo_context.selected_todo_id or "",
                "current_todo_id": todo_context.current_todo_id or "",
                "current_detail_info": todo_context.current_detail_info,
            }

        graph_controller = getattr(self, "graph_controller", None)
        if graph_controller is not None:
            current_graph_identifier = getattr(graph_controller, "current_graph_id", None)
            if isinstance(current_graph_identifier, str) and current_graph_identifier:
                state_payload["graph_editor"] = {"graph_id": current_graph_identifier}

        state_payload["schema_version"] = 1
        return state_payload

    def _save_ui_session_state(self) -> None:
        workspace_path = self.app_state.workspace_path
        state_payload = self._build_ui_session_state_payload()
        save_last_session_state(workspace_path, state_payload)

    def _schedule_ui_session_state_save(self) -> None:
        existing_timer = getattr(self, "_ui_session_state_timer", None)
        if not isinstance(existing_timer, QtCore.QTimer):
            timer = QtCore.QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(self._save_ui_session_state)
            setattr(self, "_ui_session_state_timer", timer)
            existing_timer = timer

        existing_timer.start(500)

    def _restore_ui_session_state(self) -> None:
        workspace_path = self.app_state.workspace_path
        loaded_state = load_last_session_state(workspace_path)
        if not isinstance(loaded_state, dict):
            return
        if loaded_state.get("schema_version") != 1:
            return

        package_identifier_in_state = loaded_state.get("package_id")
        if isinstance(package_identifier_in_state, str) and package_identifier_in_state:
            package_controller = getattr(self, "package_controller", None)
            if package_controller is not None:
                current_package_identifier = getattr(package_controller, "current_package_id", None)
                if current_package_identifier != package_identifier_in_state:
                    package_controller.load_package(package_identifier_in_state)

        view_mode_identifier = loaded_state.get("view_mode")
        if isinstance(view_mode_identifier, str) and view_mode_identifier:
            self._restore_view_mode_from_state(view_mode_identifier, loaded_state)
        else:
            graph_editor_state = loaded_state.get("graph_editor")
            if isinstance(graph_editor_state, dict):
                self._restore_graph_editor_from_state(graph_editor_state)

    def _restore_view_mode_from_state(self, mode_identifier: str, full_state: Dict[str, Any]) -> None:
        target_view_mode = ViewMode.from_string(mode_identifier)
        if target_view_mode is None:
            return

        current_view_mode: Optional[ViewMode] = None
        if hasattr(self, "central_stack"):
            current_view_mode = ViewMode.from_index(self.central_stack.currentIndex())
        already_in_target_mode = current_view_mode == target_view_mode

        selection_map: Dict[str, Any]
        raw_selections = full_state.get("selections")
        if isinstance(raw_selections, dict):
            selection_map = raw_selections
        else:
            selection_map = {}

        if target_view_mode == ViewMode.TEMPLATE:
            if not already_in_target_mode:
                self._navigate_to_mode("template")
            template_payload = selection_map.get("template")
            if isinstance(template_payload, dict):
                selection = self._deserialize_library_selection(template_payload)
                template_widget = self._ensure_page_for_session_restore("template_widget")
                if template_widget is not None and hasattr(template_widget, "set_selection"):
                    template_widget.set_selection(selection)
            return

        if target_view_mode == ViewMode.PLACEMENT:
            if not already_in_target_mode:
                self._navigate_to_mode("placement")
            placement_payload = selection_map.get("placement")
            if isinstance(placement_payload, dict):
                selection = self._deserialize_library_selection(placement_payload)
                placement_widget = self._ensure_page_for_session_restore("placement_widget")
                if placement_widget is not None and hasattr(placement_widget, "set_selection"):
                    placement_widget.set_selection(selection)
            return

        if target_view_mode == ViewMode.COMBAT:
            if not already_in_target_mode:
                self._navigate_to_mode("combat")
            combat_payload = selection_map.get("combat")
            if isinstance(combat_payload, dict):
                selection = self._deserialize_library_selection(combat_payload)
                combat_widget = self._ensure_page_for_session_restore("combat_widget")
                if combat_widget is not None and hasattr(combat_widget, "set_selection"):
                    combat_widget.set_selection(selection)
            return

        if target_view_mode == ViewMode.MANAGEMENT:
            if not already_in_target_mode:
                self._navigate_to_mode("management")
            management_payload = selection_map.get("management")
            if isinstance(management_payload, dict):
                selection = self._deserialize_library_selection(management_payload)
                management_widget = self._ensure_page_for_session_restore("management_widget")
                if management_widget is not None and selection is not None:
                    section_key_value: Optional[str] = None
                    if isinstance(selection.context, dict):
                        raw_section_key = selection.context.get("section_key")
                        if isinstance(raw_section_key, str) and raw_section_key:
                            section_key_value = raw_section_key
                    if section_key_value:
                        focus_method = getattr(management_widget, "focus_section_and_item", None)
                        if callable(focus_method):
                            focus_method(section_key_value, selection.id)
                    elif hasattr(management_widget, "set_selection"):
                        management_widget.set_selection(selection)
            return

        if target_view_mode == ViewMode.TODO:
            if not already_in_target_mode:
                self._navigate_to_mode("todo")
            todo_state = full_state.get("todo")
            if isinstance(todo_state, dict):
                self._restore_todo_page_from_state(todo_state)
            return

        if target_view_mode == ViewMode.GRAPH_LIBRARY:
            if not already_in_target_mode:
                self._navigate_to_mode("graph_library")
            graph_library_payload = selection_map.get("graph_library")
            if isinstance(graph_library_payload, dict):
                selection = self._deserialize_library_selection(graph_library_payload)
                graph_library_widget = self._ensure_page_for_session_restore("graph_library_widget")
                if graph_library_widget is not None and hasattr(graph_library_widget, "set_selection"):
                    graph_library_widget.set_selection(selection)
            return

        if target_view_mode == ViewMode.PACKAGES:
            if not already_in_target_mode:
                self._navigate_to_mode("packages")
            packages_payload = selection_map.get("packages")
            if isinstance(packages_payload, dict):
                selection = self._deserialize_library_selection(packages_payload)
                package_library_widget = self._ensure_page_for_session_restore("package_library_widget")
                if package_library_widget is not None and hasattr(package_library_widget, "set_selection"):
                    package_library_widget.set_selection(selection)
            return

        if target_view_mode == ViewMode.VALIDATION:
            if not already_in_target_mode:
                self._navigate_to_mode("validation")
            return

        if target_view_mode == ViewMode.COMPOSITE:
            if not already_in_target_mode:
                self._navigate_to_mode("composite")
            return

        if target_view_mode == ViewMode.GRAPH_EDITOR:
            graph_editor_state = full_state.get("graph_editor")
            if isinstance(graph_editor_state, dict):
                self._restore_graph_editor_from_state(graph_editor_state)
            elif not already_in_target_mode:
                self._navigate_to_mode("graph_editor")

    def _restore_todo_page_from_state(self, todo_state: Dict[str, Any]) -> None:
        todo_widget = self._ensure_page_for_session_restore("todo_widget")
        if todo_widget is None:
            return

        current_todo_identifier_value = todo_state.get("current_todo_id") or ""
        selected_todo_identifier_value = todo_state.get("selected_todo_id") or ""
        detail_information = todo_state.get("current_detail_info")

        todo_identifier_to_use = ""
        if isinstance(current_todo_identifier_value, str) and current_todo_identifier_value:
            todo_identifier_to_use = current_todo_identifier_value
        elif isinstance(selected_todo_identifier_value, str) and selected_todo_identifier_value:
            todo_identifier_to_use = selected_todo_identifier_value

        if not todo_identifier_to_use:
            return

        detail_payload: Optional[Dict[str, Any]]
        if isinstance(detail_information, dict):
            detail_payload = detail_information
        else:
            detail_payload = None

        if hasattr(todo_widget, "focus_task_from_external"):
            todo_widget.focus_task_from_external(todo_identifier_to_use, detail_payload)

    def _restore_graph_editor_from_state(self, graph_editor_state: Dict[str, Any]) -> None:
        graph_identifier_value = graph_editor_state.get("graph_id")
        if not isinstance(graph_identifier_value, str) or not graph_identifier_value:
            return

        resource_manager = self.app_state.resource_manager
        graph_controller = self.graph_controller

        try:
            graph_resource = resource_manager.load_resource(ResourceType.GRAPH, graph_identifier_value)
        except Exception as exception:  # pragma: no cover - best effort restore
            _LOGGER.warning(
                "[UI-SESSION] restore graph editor failed: graph_id=%s, error=%s",
                graph_identifier_value,
                exception,
                exc_info=True,
            )
            return

        if not isinstance(graph_resource, dict):
            return

        graph_data_payload = graph_resource.get("data")
        if not isinstance(graph_data_payload, dict):
            return

        graph_name_value = graph_resource.get("name")
        if isinstance(graph_name_value, str) and graph_name_value:
            graph_display_name = graph_name_value
        else:
            graph_display_name = graph_identifier_value

        graph_controller.open_independent_graph(
            graph_identifier_value,
            graph_resource,
            graph_display_name,
        )

