from __future__ import annotations

from typing import Any, Callable

from app.models.view_modes import ViewMode
from app.ui.execution.monitor import ExecutionMonitorPanel
from app.ui.main_window.features.feature_protocol import MainWindowFeature
from app.ui.main_window.management_right_panel_registry import MANAGEMENT_RIGHT_PANEL_DYNAMIC_TABS
from app.ui.main_window.right_panel_controller import build_right_panel_controller
from app.ui.main_window.wiring.right_panel_binder import (
    bind_composite_panels,
    bind_graph_property_panel,
    bind_template_instance_panel,
    bind_validation_detail_panel,
)


class RightPanelAssemblyFeature(MainWindowFeature):
    """Assemble right-panel tabs using lazy factories."""

    feature_id = "right_panel_assembly"

    _TAB_ATTRS: dict[str, str] = {
        "property": "property_panel",
        "management_property": "management_property_panel",
        "execution_monitor": "execution_monitor_panel",
        "graph_property": "graph_property_panel",
        "graph_used_definitions": "graph_used_definitions_panel",
        "composite_property": "composite_property_panel",
        "composite_pins": "composite_pin_panel",
        "validation_detail": "validation_detail_panel",
        "ui_settings": "ui_control_settings_panel",
        "signal_editor": "signal_management_panel",
        "struct_editor": "struct_definition_panel",
        "main_camera_editor": "main_camera_panel",
        "peripheral_system_editor": "peripheral_system_panel",
        "equipment_entry_editor": "equipment_entry_panel",
        "equipment_tag_editor": "equipment_tag_panel",
        "equipment_type_editor": "equipment_type_panel",
        "player_editor": "player_editor_panel",
        "player_class_editor": "player_class_panel",
        "skill_editor": "skill_panel",
        "item_editor": "item_panel",
    }

    _TAB_BUILDERS: dict[str, str] = {
        "property": "_build_property_panel",
        "management_property": "_build_management_property_panel",
        "graph_property": "_build_graph_property_panel",
        "graph_used_definitions": "_build_graph_used_definitions_panel",
        "composite_property": "_build_composite_property_panel",
        "composite_pins": "_build_composite_pin_panel",
        "validation_detail": "_build_validation_detail_panel",
        "ui_settings": "_build_ui_control_settings_panel",
        "signal_editor": "_build_signal_management_panel",
        "struct_editor": "_build_struct_definition_panel",
        "main_camera_editor": "_build_main_camera_panel",
        "peripheral_system_editor": "_build_peripheral_system_panel",
        "equipment_entry_editor": "_build_equipment_entry_panel",
        "equipment_tag_editor": "_build_equipment_tag_panel",
        "equipment_type_editor": "_build_equipment_type_panel",
        "player_editor": "_build_player_editor_panel",
        "player_class_editor": "_build_player_class_panel",
        "skill_editor": "_build_skill_panel",
        "item_editor": "_build_item_panel",
    }

    def install(self, *, main_window: Any) -> None:
        side_tab = getattr(main_window, "side_tab", None)
        if side_tab is None:
            raise RuntimeError("RightPanelAssemblyFeature requires side_tab")

        registry = getattr(main_window, "right_panel_registry", None)
        if registry is None:
            raise RuntimeError("RightPanelAssemblyFeature requires right_panel_registry")

        self._create_lazy_panel_proxies(main_window)
        self._register_right_panel_tabs(main_window)
        self._register_cross_panel_bindings(main_window)

        main_window.right_panel = build_right_panel_controller(
            main_window=main_window,
            registry=registry,
        )

    def _create_lazy_panel_proxies(self, main_window: Any) -> None:
        for tab_id, attr_name in self._TAB_ATTRS.items():
            main_window._create_lazy_right_panel_proxy(attr_name, tab_id)

    def _panel_factory(self, main_window: Any, tab_id: str) -> Callable[[], object]:
        builder_name = self._TAB_BUILDERS.get(tab_id)
        if not builder_name:
            raise KeyError(f"missing builder for right-panel tab {tab_id!r}")
        builder = getattr(main_window, builder_name, None)
        if not callable(builder):
            raise RuntimeError(f"main_window.{builder_name} must be callable")
        return builder

    def _register_right_panel_tabs(self, main_window: Any) -> None:
        registry = main_window.right_panel_registry

        registry.register_static(
            "graph_property",
            title="图属性",
            widget_factory=self._panel_factory(main_window, "graph_property"),
            on_instantiated=lambda widget: self._bind_graph_property_panel(main_window, widget),
        )
        registry.register_static(
            "graph_used_definitions",
            title="信号 / 结构体 / 变量",
            widget_factory=self._panel_factory(main_window, "graph_used_definitions"),
        )
        registry.register_static(
            "composite_property",
            title="复合节点属性",
            widget_factory=self._panel_factory(main_window, "composite_property"),
            on_instantiated=lambda widget: bind_composite_panels(
                composite_property_panel=widget,
                on_composite_package_membership_changed=self._require_callable(
                    main_window,
                    "_on_composite_package_membership_changed",
                ),
            ),
        )
        registry.register_static(
            "composite_pins",
            title="虚拟引脚",
            widget_factory=self._panel_factory(main_window, "composite_pins"),
        )
        registry.register_static(
            "validation_detail",
            title="详细信息",
            widget_factory=self._panel_factory(main_window, "validation_detail"),
        )

        registry.register_dynamic(
            "property",
            title="属性",
            allowed_modes=(ViewMode.TEMPLATE, ViewMode.PLACEMENT, ViewMode.PACKAGES, ViewMode.TODO),
            widget_factory=self._panel_factory(main_window, "property"),
            on_instantiated=lambda widget: self._bind_property_panel(main_window, widget),
        )
        registry.register_dynamic(
            "management_property",
            title="属性",
            allowed_modes=(ViewMode.MANAGEMENT, ViewMode.PACKAGES),
            widget_factory=self._panel_factory(main_window, "management_property"),
            on_instantiated=lambda widget: self._bind_management_property_panel(main_window, widget),
        )
        registry.register_dynamic(
            "execution_monitor",
            title="执行监控",
            allowed_modes=(ViewMode.TODO, ViewMode.GRAPH_EDITOR, ViewMode.PACKAGES),
            widget_factory=lambda: self._build_execution_monitor_panel(main_window),
        )

        for tab_spec in MANAGEMENT_RIGHT_PANEL_DYNAMIC_TABS:
            registry.register_dynamic(
                tab_spec.tab_id,
                title=tab_spec.title,
                allowed_modes=tab_spec.allowed_modes,
                widget_factory=self._panel_factory(main_window, tab_spec.tab_id),
                on_instantiated=lambda widget, tab_id=tab_spec.tab_id: self._bind_management_editor_panel(
                    main_window,
                    tab_id,
                    widget,
                ),
            )

        registry.register_dynamic(
            "player_editor",
            title="玩家模板",
            allowed_modes=(ViewMode.COMBAT, ViewMode.PACKAGES),
            widget_factory=self._panel_factory(main_window, "player_editor"),
            on_instantiated=lambda widget: self._bind_combat_panel(main_window, "player_editor", widget),
        )
        registry.register_dynamic(
            "player_class_editor",
            title="职业",
            allowed_modes=(ViewMode.COMBAT, ViewMode.PACKAGES),
            widget_factory=self._panel_factory(main_window, "player_class_editor"),
            on_instantiated=lambda widget: self._bind_combat_panel(
                main_window,
                "player_class_editor",
                widget,
            ),
        )
        registry.register_dynamic(
            "skill_editor",
            title="技能",
            allowed_modes=(ViewMode.COMBAT, ViewMode.PACKAGES),
            widget_factory=self._panel_factory(main_window, "skill_editor"),
            on_instantiated=lambda widget: self._bind_combat_panel(main_window, "skill_editor", widget),
        )
        registry.register_dynamic(
            "item_editor",
            title="道具",
            allowed_modes=(ViewMode.COMBAT, ViewMode.PACKAGES),
            widget_factory=self._panel_factory(main_window, "item_editor"),
            on_instantiated=lambda widget: self._bind_combat_panel(main_window, "item_editor", widget),
        )

    def _register_cross_panel_bindings(self, main_window: Any) -> None:
        def _try_bind_validation_detail() -> None:
            validation_panel = main_window._get_realized_central_page("validation_panel")
            validation_detail_panel = main_window._get_realized_right_panel_widget("validation_detail")
            if validation_panel is None or validation_detail_panel is None:
                return
            bind_validation_detail_panel(
                validation_panel=validation_panel,
                validation_detail_panel=validation_detail_panel,
            )

        main_window.register_central_page_realize_hook(
            "validation_panel",
            lambda _widget: _try_bind_validation_detail(),
        )
        main_window.register_right_panel_realize_hook(
            "validation_detail",
            lambda _widget: _try_bind_validation_detail(),
        )

    def _require_callable(self, main_window: Any, attribute_name: str) -> Callable[..., Any]:
        target = getattr(main_window, attribute_name, None)
        if not callable(target):
            raise RuntimeError(f"main_window.{attribute_name} must be callable")
        return target

    def _build_execution_monitor_panel(self, main_window: Any) -> ExecutionMonitorPanel:
        panel = ExecutionMonitorPanel(main_window.side_tab)
        panel.hide()
        panel.graph_view = main_window.app_state.graph_view
        panel.current_workspace_path = main_window.app_state.workspace_path

        graph_controller = getattr(main_window, "graph_controller", None)
        getter = getattr(graph_controller, "get_current_model", None) if graph_controller is not None else None
        if callable(getter):
            panel.get_current_graph_model = getter
        return panel

    def _bind_property_panel(self, main_window: Any, widget: Any) -> None:
        bind_template_instance_panel(
            property_panel=widget,
            package_controller=getattr(main_window, "package_controller", None),
            on_data_updated=self._require_callable(main_window, "_on_data_updated"),
            on_graph_selected=self._require_callable(main_window, "_on_graph_selected"),
            on_template_package_membership_changed=self._require_callable(
                main_window,
                "_on_template_package_membership_changed",
            ),
            on_instance_package_membership_changed=self._require_callable(
                main_window,
                "_on_instance_package_membership_changed",
            ),
        )

    def _bind_graph_property_panel(self, main_window: Any, widget: Any) -> None:
        bind_graph_property_panel(
            graph_property_panel=widget,
            nav_coordinator=getattr(main_window, "nav_coordinator", None),
            graph_controller=getattr(main_window, "graph_controller", None),
            on_graph_updated_from_property=self._require_callable(main_window, "_on_graph_updated_from_property"),
            on_graph_package_membership_changed=self._require_callable(
                main_window,
                "_on_graph_package_membership_changed",
            ),
        )

    def _bind_combat_panel(self, main_window: Any, tab_id: str, widget: Any) -> None:
        on_immediate_persist_requested = self._require_callable(main_window, "_on_immediate_persist_requested")
        on_player_editor_graph_selected = self._require_callable(main_window, "_on_player_editor_graph_selected")
        connect_optional_signal = self._require_callable(main_window, "_connect_optional_signal")

        if tab_id == "player_editor":
            widget.data_changed.connect(
                lambda: self._persist_combat_preset(
                    on_immediate_persist_requested,
                    "player_template",
                    getattr(widget, "current_template_id", None),
                )
            )
            connect_optional_signal(widget, "graph_selected", on_player_editor_graph_selected)
            return

        if tab_id == "player_class_editor":
            widget.data_changed.connect(
                lambda: self._persist_combat_preset(
                    on_immediate_persist_requested,
                    "player_class",
                    getattr(widget, "current_class_id", None),
                )
            )
            connect_optional_signal(widget, "graph_selected", on_player_editor_graph_selected)
            return

        if tab_id == "skill_editor":
            widget.data_changed.connect(
                lambda: self._persist_combat_preset(
                    on_immediate_persist_requested,
                    "skill",
                    getattr(widget, "current_skill_id", None),
                )
            )
            connect_optional_signal(widget, "graph_selected", on_player_editor_graph_selected)
            return

        if tab_id == "item_editor":
            widget.data_changed.connect(
                lambda: self._persist_combat_preset(
                    on_immediate_persist_requested,
                    "item",
                    getattr(widget, "current_item_id", None),
                )
            )

    def _persist_combat_preset(
        self,
        callback: Callable[..., Any],
        section_key: str,
        item_id: object,
    ) -> None:
        normalized = str(item_id or "").strip()
        if not normalized:
            return
        callback(combat_preset_key=(section_key, normalized))

    def _bind_management_property_panel(self, main_window: Any, widget: Any) -> None:
        connect_optional_signal = self._require_callable(main_window, "_connect_optional_signal")
        connect_optional_signal(
            widget,
            "management_package_membership_changed",
            self._require_callable(main_window, "_on_management_property_panel_membership_changed"),
        )

    def _bind_management_editor_panel(self, main_window: Any, tab_id: str, widget: Any) -> None:
        connect_optional_signal = self._require_callable(main_window, "_connect_optional_signal")
        on_management_edit_page_data_updated = self._require_callable(
            main_window,
            "_on_management_edit_page_data_updated",
        )

        if tab_id == "ui_settings":
            management_widget = main_window._get_realized_central_page("management_widget")
            ui_control_group_manager = getattr(management_widget, "ui_control_group_manager", None)
            bind_method = getattr(widget, "bind_manager", None)
            if ui_control_group_manager is not None and callable(bind_method):
                bind_method(ui_control_group_manager)
            return

        if tab_id == "signal_editor":
            editor = getattr(widget, "editor", None)
            if editor is not None and hasattr(editor, "signal_changed"):
                editor.signal_changed.connect(
                    self._require_callable(main_window, "_on_signal_property_panel_changed")
                )
            connect_optional_signal(
                widget,
                "signal_package_membership_changed",
                self._require_callable(main_window, "_on_signal_property_panel_package_membership_changed"),
            )
            return

        if tab_id == "struct_editor":
            editor = getattr(widget, "editor", None)
            if editor is not None and hasattr(editor, "struct_changed"):
                editor.struct_changed.connect(
                    self._require_callable(main_window, "_on_struct_property_panel_struct_changed")
                )
            if hasattr(widget, "struct_package_membership_changed"):
                widget.struct_package_membership_changed.connect(
                    self._require_callable(main_window, "_on_struct_property_panel_membership_changed")
                )
            return

        if tab_id == "main_camera_editor":
            widget.data_updated.connect(on_management_edit_page_data_updated)
            connect_optional_signal(
                widget,
                "camera_package_membership_changed",
                self._require_callable(main_window, "_on_main_camera_panel_package_membership_changed"),
            )
            return

        if tab_id == "peripheral_system_editor":
            widget.data_updated.connect(on_management_edit_page_data_updated)
            connect_optional_signal(
                widget,
                "system_package_membership_changed",
                self._require_callable(main_window, "_on_peripheral_system_panel_package_membership_changed"),
            )
            return

        if tab_id == "equipment_entry_editor":
            widget.data_updated.connect(on_management_edit_page_data_updated)
            connect_optional_signal(
                widget,
                "package_membership_changed",
                self._require_callable(main_window, "_on_equipment_entry_package_membership_changed"),
            )
            return

        if tab_id == "equipment_tag_editor":
            widget.data_updated.connect(on_management_edit_page_data_updated)
            connect_optional_signal(
                widget,
                "package_membership_changed",
                self._require_callable(main_window, "_on_equipment_tag_package_membership_changed"),
            )
            return

        if tab_id == "equipment_type_editor":
            widget.data_updated.connect(on_management_edit_page_data_updated)
            connect_optional_signal(
                widget,
                "package_membership_changed",
                self._require_callable(main_window, "_on_equipment_type_package_membership_changed"),
            )

