"""Controller setup and signal wiring for the main window."""

from __future__ import annotations

from engine.graph.models.graph_model import GraphModel

from app.models.edit_session_capabilities import EditSessionCapabilities
from app.models.view_modes import ViewMode
from app.runtime.services.graph_data_service import get_shared_graph_data_service
from app.ui.controllers import (
    FileWatcherManager,
    GraphEditorController,
    NavigationCoordinator,
    PackageController,
)
from app.ui.graph.graph_scene import GraphScene


class ControllerSetupMixin:
    """Initialize controllers and attach stable signal wiring."""

    def _setup_controllers(self) -> None:
        app_state = self.app_state

        self.package_controller = PackageController(
            app_state.workspace_path,
            app_state.resource_manager,
            app_state.package_index_manager,
            self,
        )
        self.package_controller.get_current_graph_container = self._get_current_resource_container
        self.package_controller.get_property_panel_object_type = self._get_property_panel_object_type
        if hasattr(self, "refresh_resource_library"):
            self.package_controller.on_external_resource_change = self.refresh_resource_library

        graph_view = app_state.graph_view
        initial_scene = graph_view.scene()
        if initial_scene is None:
            raise ValueError("GraphView has no scene")
        if not isinstance(initial_scene, GraphScene):
            raise TypeError(f"GraphView.scene() is not GraphScene: {type(initial_scene)}")

        initial_model = getattr(initial_scene, "model", None)
        if not isinstance(initial_model, GraphModel):
            raise TypeError(f"GraphScene.model is not GraphModel: {type(initial_model)}")

        self.graph_controller = GraphEditorController(
            app_state.resource_manager,
            initial_model,
            initial_scene,
            graph_view,
            app_state.node_library,
            edit_session_capabilities=EditSessionCapabilities.interactive_preview(),
            parent=self,
        )
        if hasattr(graph_view, "on_auto_layout_completed"):
            graph_view.on_auto_layout_completed = self.graph_controller.refresh_persistent_cache_after_layout
        graph_view.on_before_auto_layout = self.graph_controller.prepare_for_auto_layout
        self.graph_controller.get_current_package = lambda: self.package_controller.current_package
        self.graph_controller.get_property_panel_object_type = self._get_property_panel_object_type
        graph_view.jump_to_graph_element.connect(self._on_jump_to_graph_element)

        self.nav_coordinator = NavigationCoordinator(self)
        self.nav_coordinator.get_current_package = lambda: self.package_controller.current_package
        self.nav_coordinator.get_current_package_id = lambda: self.package_controller.current_package_id
        self.nav_coordinator.get_graph_data_service = lambda: get_shared_graph_data_service(
            app_state.resource_manager,
            app_state.package_index_manager,
        )

        self.file_watcher_manager = FileWatcherManager(
            app_state.resource_manager,
            self,
        )
        self.file_watcher_manager.get_current_graph_id = lambda: self.graph_controller.current_graph_id
        self.file_watcher_manager.get_scene = self.graph_controller.get_current_scene
        self.file_watcher_manager.get_view = lambda: self.graph_controller.view
        if hasattr(self, "refresh_resource_library"):
            self.file_watcher_manager.on_resource_library_changed = self.refresh_resource_library

    def _get_current_resource_container(self):
        current_mode = None
        if hasattr(self, "central_stack"):
            current_mode = ViewMode.from_index(self.central_stack.currentIndex())

        get_realized_panel = getattr(self, "_get_realized_right_panel_widget", None)
        property_panel = get_realized_panel("property") if callable(get_realized_panel) else None
        if current_mode is not ViewMode.GRAPH_EDITOR and property_panel is not None:
            panel_object = getattr(property_panel, "current_object", None)
            if panel_object is not None:
                return panel_object

        return getattr(self.graph_controller, "current_graph_container", None)

    def _get_property_panel_object_type(self) -> str:
        get_realized_panel = getattr(self, "_get_realized_right_panel_widget", None)
        property_panel = get_realized_panel("property") if callable(get_realized_panel) else None
        if property_panel is None:
            return ""
        return str(getattr(property_panel, "object_type", "") or "")

    def _connect_controller_signals(self) -> None:
        self.package_controller.package_loaded.connect(self._on_package_loaded)
        self.package_controller.package_saved.connect(self._on_package_saved)
        self.package_controller.package_list_changed.connect(self._refresh_package_list)
        self.package_controller.title_update_requested.connect(self._update_window_title)
        self.package_controller.request_save_current_graph.connect(self.graph_controller.save_current_graph)

        self.graph_controller.graph_loaded.connect(self._on_graph_loaded)
        self.graph_controller.graph_saved.connect(self._on_graph_saved)
        self.graph_controller.graph_runtime_cache_updated.connect(self._on_graph_runtime_cache_updated)
        self.graph_controller.validation_triggered.connect(self._trigger_validation)
        self.graph_controller.switch_to_editor_requested.connect(lambda: self._navigate_to_mode("graph_editor"))
        self.graph_controller.title_update_requested.connect(self._update_window_title)
        self.graph_controller.save_status_changed.connect(self._on_save_status_changed)

        self.nav_coordinator.navigate_to_mode.connect(self._navigate_to_mode)
        self.nav_coordinator.select_template.connect(
            lambda template_id: self._ensure_central_page_realized("template_widget").select_template(template_id)
        )
        self.nav_coordinator.select_instance.connect(
            lambda instance_id: self._ensure_central_page_realized("placement_widget").select_instance(instance_id)
        )
        self.nav_coordinator.select_level_entity.connect(self._on_level_entity_selected)
        self.nav_coordinator.open_graph.connect(self._on_open_graph_request)
        self.nav_coordinator.focus_node.connect(self._focus_node)
        self.nav_coordinator.focus_edge.connect(self._focus_edge)

        request_load_package = getattr(self, "_request_load_package", None)
        if callable(request_load_package):
            self.nav_coordinator.load_package.connect(request_load_package)
        else:
            self.nav_coordinator.load_package.connect(self.package_controller.load_package)

        self.nav_coordinator.switch_to_editor.connect(lambda: self._navigate_to_mode("graph_editor"))
        self.nav_coordinator.open_player_editor.connect(self._open_player_editor)
        self.nav_coordinator.select_player_template.connect(self._on_player_template_selected)
        self.nav_coordinator.select_player_class.connect(self._on_player_class_selected)
        self.nav_coordinator.select_skill.connect(self._on_skill_selected)
        self.nav_coordinator.select_composite_name.connect(self._on_select_composite_name)
        self.nav_coordinator.focus_management_section_and_item.connect(
            lambda section_key, item_id: self._ensure_central_page_realized("management_widget").focus_section_and_item(
                section_key,
                item_id,
            )
        )

        self.file_watcher_manager.show_toast.connect(self._show_toast)
        self.file_watcher_manager.graph_reloaded.connect(self._on_graph_reloaded)
        self.file_watcher_manager.force_save_requested.connect(self.graph_controller.save_current_graph)

        payload_loaded_handler = getattr(self, "_on_graph_property_panel_payload_loaded", None)
        if callable(payload_loaded_handler):
            self.register_right_panel_realize_hook(
                "graph_property",
                lambda graph_property_panel: self._connect_optional_signal(
                    graph_property_panel,
                    "graph_data_loaded",
                    payload_loaded_handler,
                ),
            )

