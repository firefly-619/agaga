"""Package load/save and package switch UI handling."""

from __future__ import annotations

from app.models.view_modes import ViewMode
from app.ui.foundation import dialog_utils
from app.ui.graph.library_pages.library_scaffold import LibrarySelection


class PackageLoadSaveMixin:
    def _set_pending_combat_selection(self, section_key: str, item_id: str) -> None:
        if section_key and item_id:
            setattr(self, "_pending_combat_selection", (section_key, item_id))
        else:
            setattr(self, "_pending_combat_selection", None)

        view_state = getattr(self, "view_state", None)
        combat_state = getattr(view_state, "combat", None)
        if combat_state is not None:
            setattr(combat_state, "pending_section_key", str(section_key or ""))
            setattr(combat_state, "pending_item_id", str(item_id or ""))

    def _consume_pending_combat_selection(self) -> tuple[str, str] | None:
        pending = getattr(self, "_pending_combat_selection", None)
        setattr(self, "_pending_combat_selection", None)

        view_state = getattr(self, "view_state", None)
        combat_state = getattr(view_state, "combat", None)
        if combat_state is not None:
            setattr(combat_state, "pending_section_key", "")
            setattr(combat_state, "pending_item_id", "")
        return pending

    def _set_context_for_realized_page(self, attr_name: str, package: object) -> None:
        get_realized_page = getattr(self, "_get_realized_central_page", None)
        page = get_realized_page(attr_name) if callable(get_realized_page) else None
        set_context = getattr(page, "set_context", None) if page is not None else None
        if callable(set_context):
            set_context(package)
            return
        mark_pages = getattr(self, "_mark_pages_needing_refresh", None)
        if callable(mark_pages):
            mark_pages(attr_name)

    def _on_package_loaded(self, package_id: str) -> None:
        package = self.package_controller.current_package

        from app.runtime.services.graph_data_service import get_shared_graph_data_service

        provider = get_shared_graph_data_service(
            self.app_state.resource_manager,
            self.app_state.package_index_manager,
        )
        provider.invalidate_graph()
        provider.invalidate_package_cache()

        file_watcher_manager = getattr(self, "file_watcher_manager", None)
        set_scope = getattr(file_watcher_manager, "set_resource_watch_active_package_id", None)
        if callable(set_scope):
            set_scope(package_id)

        refresh_nodes = getattr(self, "_refresh_node_library_and_sync_composites", None)
        if callable(refresh_nodes):
            refresh_nodes(reload_composite_widget_from_disk=True)

        for attr_name in (
            "template_widget",
            "placement_widget",
            "combat_widget",
            "management_widget",
            "graph_library_widget",
        ):
            self._set_context_for_realized_page(attr_name, package)

        composite_widget = getattr(self, "_get_realized_central_page", lambda _attr: None)("composite_widget")
        set_context = getattr(composite_widget, "set_context", None) if composite_widget is not None else None
        if callable(set_context):
            current_package_index = getattr(self.package_controller, "current_package_index", None)
            set_context(package_id, current_package_index)
        else:
            mark_pages = getattr(self, "_mark_pages_needing_refresh", None)
            if callable(mark_pages):
                mark_pages("composite_widget")

        self._refresh_package_list()

        current_view_mode = ViewMode.from_index(self.central_stack.currentIndex())
        if current_view_mode == ViewMode.TODO:
            self._refresh_todo_list(force=True)
        else:
            mark_pages = getattr(self, "_mark_pages_needing_refresh", None)
            if callable(mark_pages):
                mark_pages("todo_widget", "package_library_widget")

    def _on_package_saved(self) -> None:
        file_watcher_manager = getattr(self, "file_watcher_manager", None)
        update_method = getattr(file_watcher_manager, "update_last_resource_write_time", None)
        if callable(update_method):
            update_method()

        self._trigger_validation()

        get_realized_page = getattr(self, "_get_realized_central_page", None)
        package_library_widget = get_realized_page("package_library_widget") if callable(get_realized_page) else None
        if package_library_widget is not None:
            package_library_widget.reload()
        else:
            mark_pages = getattr(self, "_mark_pages_needing_refresh", None)
            if callable(mark_pages):
                mark_pages("package_library_widget")

        set_status = getattr(self, "_set_last_save_status", None)
        if callable(set_status):
            set_status("saved")

    def _refresh_package_list(self) -> None:
        self.package_combo.blockSignals(True)
        self.package_combo.clear()

        self.package_combo.addItem("<共享资源>", "global_view")

        packages = self.package_controller.get_package_list()
        for pkg_info in packages:
            self.package_combo.addItem(pkg_info["name"], pkg_info["package_id"])

        current_package_id = self.package_controller.current_package_id
        if current_package_id:
            for i in range(self.package_combo.count()):
                if self.package_combo.itemData(i) == current_package_id:
                    self.package_combo.setCurrentIndex(i)
                    break

        self.package_combo.blockSignals(False)

    def _on_package_combo_changed(self, index: int) -> None:
        if index < 0:
            return

        package_id = self.package_combo.itemData(index)
        if package_id != self.package_controller.current_package_id:
            self._request_load_package(str(package_id))

    def _set_package_combo_to_package_id(self, package_id: str) -> None:
        if not hasattr(self, "package_combo"):
            return
        self.package_combo.blockSignals(True)
        try:
            for i in range(self.package_combo.count()):
                if self.package_combo.itemData(i) == package_id:
                    self.package_combo.setCurrentIndex(i)
                    break
        finally:
            self.package_combo.blockSignals(False)

    def _request_load_package(self, package_id: str) -> None:
        if not package_id:
            return
        if not hasattr(self, "package_controller"):
            return

        current_package_id = getattr(self.package_controller, "current_package_id", None)
        if package_id == current_package_id:
            return

        has_unsaved = False
        has_unsaved_method = getattr(self.package_controller, "has_unsaved_changes", None)
        if callable(has_unsaved_method):
            has_unsaved = bool(has_unsaved_method())
        else:
            dirty_state = getattr(self.package_controller, "dirty_state", None)
            is_empty_method = getattr(dirty_state, "is_empty", None)
            if callable(is_empty_method):
                has_unsaved = not bool(is_empty_method())

        if has_unsaved:
            current_name = ""
            current_package = getattr(self.package_controller, "current_package", None)
            name_value = getattr(current_package, "name", "")
            current_name = str(name_value or "")

            choice = dialog_utils.ask_choice_dialog(
                self,
                "切换项目存档",
                "检测到未保存的修改。\n\n"
                f"- 当前项目存档：{current_name or '<未命名>'}\n"
                f"- 目标项目存档：{package_id}\n\n"
                "请选择要执行的操作：",
                icon="question",
                choices=[
                    ("save", "保存并切换", "accept"),
                    ("discard", "不保存切换", "destructive"),
                    ("cancel", "取消", "reject"),
                ],
                default_choice_key="save",
                escape_choice_key="cancel",
            )
            if choice == "cancel":
                if isinstance(current_package_id, str) and current_package_id:
                    self._set_package_combo_to_package_id(current_package_id)
                    package_library_widget = getattr(self, "package_library_widget", None)
                    set_selection = getattr(package_library_widget, "set_selection", None)
                    if callable(set_selection):
                        set_selection(LibrarySelection(kind="package", id=current_package_id, context=None))
                return
            if choice == "save":
                set_status = getattr(self, "_set_last_save_status", None)
                if callable(set_status):
                    set_status("saving")
                if hasattr(self.package_controller, "save_now"):
                    self.package_controller.save_now()
                else:
                    self.package_controller.save_package()
            elif choice == "discard":
                self.package_controller.reset_dirty_state()
                set_status = getattr(self, "_set_last_save_status", None)
                if callable(set_status):
                    set_status("saved")

            self.package_controller.load_package(package_id, save_before_switch=False)
            return

        self.package_controller.load_package(package_id)

