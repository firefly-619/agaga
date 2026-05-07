"""Immediate persist requests emitted by library pages and property panels."""

from __future__ import annotations

from PyQt6 import QtCore

from app.models.view_modes import ViewMode
from app.ui.graph.library_pages.library_scaffold import LibraryChangeEvent


class ImmediatePersistMixin:
    def _refresh_realized_library_page(self, attr_name: str, method_name: str) -> None:
        get_realized_page = getattr(self, "_get_realized_central_page", None)
        page = get_realized_page(attr_name) if callable(get_realized_page) else None
        method = getattr(page, method_name, None) if page is not None else None
        if callable(method):
            method()
            return
        mark_pages = getattr(self, "_mark_pages_needing_refresh", None)
        if callable(mark_pages):
            mark_pages(attr_name)

    def _refresh_library_pages_after_property_panel_update(self) -> None:
        current_view_mode = ViewMode.from_index(self.central_stack.currentIndex())

        if current_view_mode != ViewMode.PLACEMENT:
            self._refresh_realized_library_page("template_widget", "refresh_templates")
        else:
            if getattr(self.property_panel, "object_type", "") != "instance":
                self._refresh_realized_library_page("template_widget", "refresh_templates")

        if current_view_mode == ViewMode.PLACEMENT and getattr(self.property_panel, "object_type", "") == "instance":
            self._refresh_realized_library_page("placement_widget", "refresh_instances")

    def _on_library_page_data_changed(self, event: LibraryChangeEvent) -> None:
        template_id: str | None = None
        instance_id: str | None = None
        management_keys: set[str] | None = None
        combat_dirty = False
        signals_dirty = False
        graph_dirty = False
        index_dirty = False

        kind = getattr(event, "kind", "") or ""
        operation = getattr(event, "operation", "") or ""
        context = getattr(event, "context", None)

        current_package_id = None
        if hasattr(self, "package_controller"):
            current_package_id = getattr(self.package_controller, "current_package_id", None)
        is_special_view = current_package_id == "global_view"

        if kind == "template":
            template_id = event.id
        elif kind == "instance":
            instance_id = event.id
        elif kind == "graph":
            graph_dirty = True
        elif kind == "combat":
            combat_dirty = not is_special_view
            index_dirty = not is_special_view
        elif kind == "management":
            section_key = context.get("section_key") if isinstance(context, dict) else None
            if isinstance(section_key, str) and section_key:
                management_keys = {section_key}
            index_dirty = True
        elif kind == "signal":
            signals_dirty = True
            index_dirty = True

        if operation in {"create", "delete"}:
            index_dirty = True

        self._on_immediate_persist_requested(
            graph_dirty=graph_dirty,
            template_id=template_id,
            instance_id=instance_id,
            management_keys=management_keys,
            combat_dirty=combat_dirty,
            signals_dirty=signals_dirty,
            index_dirty=index_dirty,
        )

    def _on_data_updated(self) -> None:
        self._refresh_library_pages_after_property_panel_update()

        obj = getattr(self.property_panel, "current_object", None)
        object_type = getattr(self.property_panel, "object_type", None)
        template_id: str | None = None
        instance_id: str | None = None
        if object_type == "template" and hasattr(obj, "template_id"):
            template_id = getattr(obj, "template_id")
        elif object_type in ("instance", "level_entity") and hasattr(obj, "instance_id"):
            instance_id = getattr(obj, "instance_id")

        self._on_immediate_persist_requested(
            template_id=template_id,
            instance_id=instance_id,
        )

    def _on_immediate_persist_requested(
        self,
        *,
        graph_dirty: bool = False,
        template_id: str | None = None,
        instance_id: str | None = None,
        management_keys: set[str] | None = None,
        combat_preset_key: tuple[str, str] | None = None,
        combat_dirty: bool = False,
        signals_dirty: bool = False,
        index_dirty: bool = False,
    ) -> None:
        if not hasattr(self, "package_controller"):
            return

        current_package_id = getattr(self.package_controller, "current_package_id", None)
        if not current_package_id:
            return

        controller = getattr(self, "package_controller")
        if controller is not None:
            if graph_dirty:
                controller.mark_graph_dirty()
            if template_id:
                controller.mark_template_dirty(template_id)
            if instance_id:
                controller.mark_instance_dirty(instance_id)
            if management_keys:
                controller.mark_management_dirty(management_keys)
            if combat_preset_key is not None:
                section_key, item_id = combat_preset_key
                controller.mark_combat_preset_dirty(section_key, item_id)
            if combat_dirty:
                controller.mark_combat_dirty()
            if signals_dirty:
                controller.mark_signals_dirty()
            if index_dirty:
                controller.mark_index_dirty()

        set_status = getattr(self, "_set_last_save_status", None)
        if callable(set_status):
            set_status("unsaved")

        timer = getattr(self, "_immediate_persist_timer", None)
        if timer is None or not isinstance(timer, QtCore.QTimer):
            timer = QtCore.QTimer(self)
            timer.setSingleShot(True)

            def _do_persist() -> None:
                controller = getattr(self, "package_controller", None)
                if controller is None:
                    return
                package_id = getattr(controller, "current_package_id", None)
                if not package_id:
                    return

                had_unsaved = False
                has_unsaved_method = getattr(controller, "has_unsaved_changes", None)
                if callable(has_unsaved_method):
                    had_unsaved = bool(has_unsaved_method())
                else:
                    dirty_state = getattr(controller, "dirty_state", None)
                    is_empty_method = getattr(dirty_state, "is_empty", None)
                    if callable(is_empty_method):
                        had_unsaved = not bool(is_empty_method())

                if had_unsaved:
                    set_status = getattr(self, "_set_last_save_status", None)
                    if callable(set_status):
                        set_status("saving")

                if hasattr(controller, "save_dirty_blocks"):
                    controller.save_dirty_blocks()
                else:
                    controller.save_package()

                if had_unsaved:
                    has_unsaved_method = getattr(controller, "has_unsaved_changes", None)
                    if callable(has_unsaved_method) and not bool(has_unsaved_method()):
                        set_status = getattr(self, "_set_last_save_status", None)
                        if callable(set_status):
                            set_status("saved")

            timer.timeout.connect(_do_persist)
            setattr(self, "_immediate_persist_timer", timer)

        timer.start(200)

