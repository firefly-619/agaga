"""Mode presenters for central-page entry side effects."""

from __future__ import annotations

from typing import Any

from PyQt6 import QtCore

from app.models.view_modes import ViewMode

from .requests import ModeEnterRequest


def _get_realized_right_panel_widget(main_window: Any, tab_id: str) -> Any | None:
    getter = getattr(main_window, "_get_realized_right_panel_widget", None)
    if not callable(getter):
        return None
    return getter(tab_id)


def _clear_property_panel_if_realized(main_window: Any) -> None:
    property_panel = _get_realized_right_panel_widget(main_window, "property")
    clear = getattr(property_panel, "clear", None) if property_panel is not None else None
    if callable(clear):
        clear()


def _ensure_property_panel(main_window: Any) -> Any:
    ensure_panel = getattr(main_window, "_ensure_right_panel_widget", None)
    if not callable(ensure_panel):
        raise RuntimeError("main_window._ensure_right_panel_widget is required")
    return ensure_panel("property")


class BaseModePresenter:
    def enter(self, main_window: Any, *, request: ModeEnterRequest) -> str | None:
        raise NotImplementedError


class GraphLibraryModePresenter(BaseModePresenter):
    def enter(self, main_window: Any, *, request: ModeEnterRequest) -> str:
        _ = request
        _clear_property_panel_if_realized(main_window)

        graph_library_widget = main_window._ensure_central_page_realized("graph_library_widget")
        refresh_for_mode_enter = getattr(graph_library_widget, "refresh_for_mode_enter", None)
        should_refresh = bool(main_window._should_refresh_page("graph_library_widget"))
        if should_refresh:
            if callable(refresh_for_mode_enter):
                refresh_for_mode_enter()
            else:
                graph_library_widget.reload()
            main_window._sync_page_refresh_snapshot("graph_library_widget")
        elif callable(refresh_for_mode_enter):
            refresh_for_mode_enter()

        graph_property_panel = main_window._ensure_right_panel_widget("graph_property")

        def _sync_graph_library_selection() -> None:
            selected_graph_id = graph_library_widget.get_selected_graph_id()
            if not selected_graph_id:
                graph_library_widget.ensure_default_selection()
                selected_graph_id = graph_library_widget.get_selected_graph_id()

            if not selected_graph_id:
                graph_property_panel.set_empty_state()
                if hasattr(main_window, "file_watcher_manager"):
                    main_window.file_watcher_manager.setup_file_watcher("")
                return

            current_panel_graph_id = getattr(graph_property_panel, "current_graph_id", None)
            if current_panel_graph_id != selected_graph_id:
                main_window._on_graph_library_selected(selected_graph_id)

        QtCore.QTimer.singleShot(0, _sync_graph_library_selection)
        return "graph_property"


class GraphEditorModePresenter(BaseModePresenter):
    def enter(self, main_window: Any, *, request: ModeEnterRequest) -> str:
        _ = request
        _clear_property_panel_if_realized(main_window)

        from app.ui.graph.graph_view.shared_graph_view_lease import get_shared_graph_view_lease_manager

        graph_editor_canvas_host = getattr(main_window, "graph_editor_canvas_host", None)
        graph_controller = getattr(main_window, "graph_controller", None)
        todo_widget = main_window._get_realized_central_page("todo_widget")
        todo_preview_panel = getattr(todo_widget, "preview_panel", None) if todo_widget is not None else None
        preview_edit_button = getattr(todo_preview_panel, "preview_edit_button", None)

        if graph_editor_canvas_host is not None and hasattr(graph_editor_canvas_host, "attach_view"):
            lease_manager = get_shared_graph_view_lease_manager()
            lease_manager.release_to_graph_editor(
                graph_view=main_window.app_state.graph_view,
                graph_editor_host=graph_editor_canvas_host,
                graph_controller=graph_controller,
                graph_editor_todo_button=getattr(main_window, "graph_editor_todo_button", None),
                todo_preview_edit_button=preview_edit_button,
            )

        graph_property_panel = main_window._ensure_right_panel_widget("graph_property")
        if main_window.graph_controller.current_graph_id:
            graph_property_panel.set_graph(main_window.graph_controller.current_graph_id)
        else:
            graph_property_panel.set_empty_state()

        main_window._update_graph_editor_todo_button_visibility()
        return "graph_property"


class CompositeModePresenter(BaseModePresenter):
    def enter(self, main_window: Any, *, request: ModeEnterRequest) -> str:
        _ = request
        _clear_property_panel_if_realized(main_window)

        composite_widget = main_window._ensure_central_page_realized("composite_widget")
        set_context = getattr(composite_widget, "set_context", None)
        if callable(set_context):
            set_context(
                getattr(main_window.package_controller, "current_package_id", None),
                getattr(main_window.package_controller, "current_package_index", None),
            )

        reset_to_list = getattr(composite_widget, "reset_to_library_list_view", None)
        if callable(reset_to_list):
            reset_to_list()

        composite_property_panel = main_window._ensure_right_panel_widget("composite_property")
        composite_pin_panel = main_window._ensure_right_panel_widget("composite_pins")

        current_composite = composite_widget.get_current_composite()
        if current_composite:
            composite_property_panel.load_composite(current_composite)
            composite_pin_panel.load_composite(current_composite)
        else:
            composite_property_panel.clear()
            composite_pin_panel.clear()

        return "composite_pins"


class ValidationModePresenter(BaseModePresenter):
    def enter(self, main_window: Any, *, request: ModeEnterRequest) -> str | None:
        _ = request
        _clear_property_panel_if_realized(main_window)
        return "validation_detail"


class PackagesModePresenter(BaseModePresenter):
    def enter(self, main_window: Any, *, request: ModeEnterRequest) -> None:
        _ = request
        _clear_property_panel_if_realized(main_window)

        package_library_widget = main_window._ensure_central_page_realized("package_library_widget")
        if main_window._should_refresh_page("package_library_widget"):
            refresh = getattr(package_library_widget, "refresh", None)
            if callable(refresh):
                refresh()
            else:
                package_library_widget.reload()
            main_window._sync_page_refresh_snapshot("package_library_widget")

        current_package_id = getattr(main_window.package_controller, "current_package_id", None)
        if isinstance(current_package_id, str) and current_package_id:
            from app.ui.graph.library_pages.library_scaffold import LibrarySelection

            package_library_widget.set_selection(
                LibrarySelection(kind="package", id=current_package_id, context=None)
            )
        return None


class TodoModePresenter(BaseModePresenter):
    def enter(self, main_window: Any, *, request: ModeEnterRequest) -> None:
        _clear_property_panel_if_realized(main_window)
        main_window._ensure_central_page_realized("todo_widget")

        if request.previous_mode == ViewMode.GRAPH_LIBRARY:
            selected_graph_id = ""
            graph_library_widget = main_window._get_realized_central_page("graph_library_widget")
            if graph_library_widget is not None:
                get_selected_graph_id = getattr(graph_library_widget, "get_selected_graph_id", None)
                if callable(get_selected_graph_id):
                    selected_graph_id = str(get_selected_graph_id() or "")
                else:
                    selected_graph_id = str(getattr(graph_library_widget, "selected_graph_id", "") or "")
            selected_graph_id = selected_graph_id.strip()
            if selected_graph_id:
                from app.ui.main_window.todo_events_mixin import _PendingTodoFocusRequest

                setattr(
                    main_window,
                    "_pending_todo_focus_request",
                    _PendingTodoFocusRequest(
                        todo_id="",
                        detail_info=None,
                        graph_id=selected_graph_id,
                    ),
                )

        force_refresh = bool(main_window._should_refresh_page("todo_widget"))
        main_window._refresh_todo_list(force=force_refresh)
        main_window._sync_page_refresh_snapshot("todo_widget")
        return None


class ManagementModePresenter(BaseModePresenter):
    def enter(self, main_window: Any, *, request: ModeEnterRequest) -> None:
        _ = request
        _clear_property_panel_if_realized(main_window)

        management_widget = main_window._ensure_central_page_realized("management_widget")
        if main_window._should_refresh_page("management_widget"):
            reload_method = getattr(management_widget, "reload", None)
            if callable(reload_method):
                reload_method()
            main_window._sync_page_refresh_snapshot("management_widget")

        selection = main_window._get_management_current_selection()
        section_key = selection[0] if selection is not None else None
        has_selection = bool(selection and selection[1])

        main_window.right_panel.apply_management_selection(section_key, has_selection=has_selection)
        main_window._update_signal_property_panel_for_selection(selection)
        main_window._update_struct_property_panel_for_selection(selection)
        main_window._update_main_camera_panel_for_selection(selection)
        main_window._update_peripheral_system_panel_for_selection(selection)
        main_window._update_equipment_entry_panel_for_selection(selection)
        main_window._update_equipment_tag_panel_for_selection(selection)
        main_window._update_equipment_type_panel_for_selection(selection)
        return None


class TemplateModePresenter(BaseModePresenter):
    def enter(self, main_window: Any, *, request: ModeEnterRequest) -> str | None:
        _ = request
        property_panel = _ensure_property_panel(main_window)
        if hasattr(property_panel, "set_read_only"):
            property_panel.set_read_only(False)

        template_widget = main_window._ensure_central_page_realized("template_widget")
        if main_window._should_refresh_page("template_widget"):
            template_widget.refresh_templates()
            main_window._sync_page_refresh_snapshot("template_widget")

        main_window.right_panel.ensure_visible("property", visible=bool(property_panel.isEnabled()))
        return "property"


class PlacementModePresenter(BaseModePresenter):
    def enter(self, main_window: Any, *, request: ModeEnterRequest) -> str | None:
        _ = request
        property_panel = _ensure_property_panel(main_window)
        if hasattr(property_panel, "set_read_only"):
            property_panel.set_read_only(False)

        placement_widget = main_window._ensure_central_page_realized("placement_widget")
        if main_window._should_refresh_page("placement_widget"):
            rebuild_instances = getattr(placement_widget, "_rebuild_instances", None)
            if callable(rebuild_instances):
                rebuild_instances()
            else:
                reload_method = getattr(placement_widget, "reload", None)
                if callable(reload_method):
                    reload_method()
            main_window._sync_page_refresh_snapshot("placement_widget")

        main_window.right_panel.ensure_visible("property", visible=bool(property_panel.isEnabled()))
        return "property"


class CombatModePresenter(BaseModePresenter):
    def enter(self, main_window: Any, *, request: ModeEnterRequest) -> None:
        _clear_property_panel_if_realized(main_window)

        combat_widget = main_window._ensure_central_page_realized("combat_widget")
        if main_window._should_refresh_page("combat_widget"):
            reload_method = getattr(combat_widget, "reload", None)
            if callable(reload_method):
                reload_method()
            main_window._sync_page_refresh_snapshot("combat_widget")

        from app.ui.graph.library_pages.library_scaffold import LibrarySelection

        def _normalize_combat_selection(selection: object | None) -> tuple[str, str] | None:
            if not isinstance(selection, LibrarySelection):
                return None
            if selection.kind != "combat":
                return None
            item_id = selection.id
            if not item_id:
                return None
            section_key = ""
            if isinstance(selection.context, dict):
                raw_section_key = selection.context.get("section_key")
                if isinstance(raw_section_key, str):
                    section_key = raw_section_key
            if not section_key:
                return None
            return (section_key, item_id)

        selection_before: tuple[str, str] | None = None
        get_selection = getattr(combat_widget, "get_selection", None)
        if callable(get_selection):
            selection_before = _normalize_combat_selection(get_selection())

        consume_pending = getattr(main_window, "_consume_pending_combat_selection", None)
        if callable(consume_pending):
            pending_selection = consume_pending()
            if pending_selection is not None:
                section_key, item_id = pending_selection
                if section_key and item_id and selection_before is None:
                    set_selection = getattr(combat_widget, "set_selection", None)
                    if callable(set_selection):
                        set_selection(
                            LibrarySelection(
                                kind="combat",
                                id=item_id,
                                context={"section_key": section_key},
                            )
                        )

        ensure_default_selection = getattr(combat_widget, "ensure_default_selection", None)
        if callable(ensure_default_selection):
            ensure_default_selection()

        selection_after: tuple[str, str] | None = None
        if callable(get_selection):
            selection_after = _normalize_combat_selection(get_selection())

        if selection_after is not None and selection_after == selection_before:
            section_key, item_id = selection_after
            if section_key == "player_template":
                main_window._on_player_template_selected(item_id)
            elif section_key == "player_class":
                main_window._on_player_class_selected(item_id)
            elif section_key == "skill":
                main_window._on_skill_selected(item_id)
            elif section_key == "item":
                main_window._on_item_selected(item_id)

        return None

