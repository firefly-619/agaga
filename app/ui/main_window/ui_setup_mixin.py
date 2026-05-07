"""UI设置 Mixin - 负责UI组件的创建和布局"""
from __future__ import annotations

import sys

from dataclasses import dataclass
from typing import Callable, Iterable

from PyQt6 import QtCore, QtGui, QtWidgets

from app.models.view_modes import ViewMode
from engine.configs.settings import settings
from app.ui.graph.graph_scene import GraphScene
from app.ui.graph.graph_view import GraphView
from app.ui.foundation.navigation_bar import NavigationBar
from app.ui.graph.library_pages.template_library_widget import TemplateLibraryWidget
from app.ui.graph.library_pages.entity_placement_widget import EntityPlacementWidget
from app.ui.graph.library_pages.combat_presets_widget import CombatPresetsWidget
from app.ui.graph.library_pages.management_library_widget import ManagementLibraryWidget
from app.ui.panels.template_instance_panel import TemplateInstancePanel
from app.ui.panels.management_property_panel import ManagementPropertyPanel
from app.ui.panels.signal_management_panel import SignalManagementPanel
from app.ui.panels.struct_definition_management_panel import StructDefinitionManagementPanel
from app.ui.panels.main_camera_panel import MainCameraManagementPanel
from app.ui.panels.peripheral_system_panel import PeripheralSystemManagementPanel
from app.ui.todo.list.todo_list_widget import TodoListWidget
from app.ui.panels.validation_panel import ValidationPanel
from app.ui.panels.validation_detail_panel import ValidationDetailPanel
from app.ui.composite.composite_node_property_panel import CompositeNodePropertyPanel
from app.ui.composite.composite_node_pin_panel import CompositeNodePinPanel
from app.ui.graph.library_pages.graph_library_widget import GraphLibraryWidget
from app.ui.panels.graph.graph_property_panel import GraphPropertyPanel
from app.ui.panels.ui.ui_control_settings_panel import UIControlSettingsPanel
from app.ui.graph.library_pages.package_library_widget import PackageLibraryWidget
from app.ui.panels.combat.combat_player_panel import CombatPlayerEditorPanel
from app.ui.panels.combat.combat_class_panel import CombatPlayerClassPanel
from app.ui.panels.combat.combat_skill_panel import CombatSkillPanel
from app.ui.panels.combat.combat_item_panel import CombatItemPanel
from app.ui.management.section_registry import MANAGEMENT_SECTIONS, ManagementSectionSpec
from app.ui.main_window.right_panel_registry import RightPanelRegistry
from app.ui.foundation.performance_monitor import get_shared_performance_monitor
from app.ui.foundation.performance_panel import AppPerformanceOverlay
from app.ui.foundation.theme_manager import ThemeManager
from app.ui.main_window.lazy_widgets import LazyPageHost, LazyWidgetProxy


@dataclass
class StackPageSpec:
    """描述中央堆叠中的页面构建与后置处理。"""

    view_mode: ViewMode
    attribute_name: str | None
    builder: Callable[[], QtWidgets.QWidget]
    after_create: Callable[[QtWidgets.QWidget], None] | None = None
    placeholder_title: str = ""
    placeholder_description: str = ""
    eager: bool = False
    cache_policy: str = "retain"


class UISetupMixin:
    """UI设置相关方法的Mixin"""

    def _apply_keymap_shortcuts(self) -> None:
        """将 KeymapStore 中的快捷键绑定应用到已创建的 QAction / 页面快捷键。"""
        keymap_store = getattr(self.app_state, "keymap_store", None)
        if keymap_store is None:
            return

        # ---- 主窗口级 QAction
        command_palette_action = getattr(self, "command_palette_action", None)
        if isinstance(command_palette_action, QtGui.QAction):
            shortcuts = keymap_store.get_shortcuts("global.command_palette")
            command_palette_action.setShortcuts([QtGui.QKeySequence(s) for s in shortcuts if s])

        validate_action = getattr(self, "validate_action", None)
        if isinstance(validate_action, QtGui.QAction):
            validate_action.setShortcut(keymap_store.get_primary_shortcut("global.validate"))

        dev_tools_action = getattr(self, "dev_tools_action", None)
        if isinstance(dev_tools_action, QtGui.QAction):
            dev_tools_action.setShortcut(keymap_store.get_primary_shortcut("global.dev_tools_toggle"))

        app_perf_overlay_action = getattr(self, "app_perf_overlay_action", None)
        if isinstance(app_perf_overlay_action, QtGui.QAction):
            app_perf_overlay_action.setShortcut(keymap_store.get_primary_shortcut("global.app_perf_overlay_toggle"))

        navigation_back_action = getattr(self, "navigation_back_action", None)
        if isinstance(navigation_back_action, QtGui.QAction):
            navigation_back_action.setShortcut(
                QtGui.QKeySequence(keymap_store.get_primary_shortcut("global.nav_back"))
            )
            navigation_back_action.setToolTip(
                f"后退（{keymap_store.get_primary_shortcut('global.nav_back') or '未绑定'}）"
            )

        navigation_forward_action = getattr(self, "navigation_forward_action", None)
        if isinstance(navigation_forward_action, QtGui.QAction):
            navigation_forward_action.setShortcut(
                QtGui.QKeySequence(keymap_store.get_primary_shortcut("global.nav_forward"))
            )
            navigation_forward_action.setToolTip(
                f"前进（{keymap_store.get_primary_shortcut('global.nav_forward') or '未绑定'}）"
            )

        # ---- 库页标准快捷键
        for attr_name in ("template_widget", "placement_widget", "combat_widget", "graph_library_widget"):
            widget = self._get_realized_central_page(attr_name) if hasattr(self, "_get_realized_central_page") else None
            apply_method = getattr(widget, "apply_keymap_shortcuts", None) if widget is not None else None
            if callable(apply_method):
                apply_method(keymap_store)

        # ---- 节点图画布快捷键
        graph_view = getattr(self.app_state, "graph_view", None)
        apply_graph_view = getattr(graph_view, "apply_keymap_shortcuts", None) if graph_view is not None else None
        if callable(apply_graph_view):
            apply_graph_view(keymap_store)

    def _connect_optional_signal(
        self, sender: object, signal_name: str, handler: Callable[..., None]
    ) -> None:
        """安全连接可选信号，避免到处散落的 hasattr 判断。"""
        optional_signal = getattr(sender, signal_name, None)
        if optional_signal is None:
            return
        optional_signal.connect(handler)

    def _apply_global_theme(self) -> None:
        """应用全局主题样式"""
        # 设置主窗口背景色
        self.setObjectName("mainWindowShell")

    def _setup_ui(self) -> None:
        """设置UI"""
        main_widget = QtWidgets.QWidget()
        main_widget.setObjectName("mainWindowCentral")
        self.setCentralWidget(main_widget)

        main_layout = QtWidgets.QHBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self._setup_nav_bar(main_layout)

        self.main_splitter = QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal)
        self.main_splitter.setObjectName("mainWindowSplitter")
        self._create_central_stack()
        self._create_right_panel_container()

        self.main_splitter.addWidget(self.central_stack)
        self.main_splitter.addWidget(self.right_panel_container)
        self.main_splitter.setStretchFactor(0, 3)
        self.main_splitter.setStretchFactor(1, 1)
        # 初始分栏宽度：右侧面板默认更宽，以便属性表格类页面有足够空间展示。
        # Qt 会按当前窗口总宽度按比例缩放这两个值。
        self.main_splitter.setSizes([1340, 560])

        main_layout.addWidget(self.main_splitter)

        # 全局性能悬浮面板（可选）：用于在任意页面定位 UI 卡顿来源。
        self._app_perf_monitor = get_shared_performance_monitor()
        self._app_perf_overlay = AppPerformanceOverlay(main_widget, monitor=self._app_perf_monitor)
        self._app_perf_overlay.requested_open_details.connect(self.open_performance_monitor_dialog)
        self.refresh_app_performance_monitor_visibility()

    def open_performance_monitor_dialog(self) -> None:
        """打开全局性能监控面板（非模态，可保持在所有页面）。"""
        dialog = getattr(self, "_app_perf_dialog", None)
        if isinstance(dialog, QtWidgets.QDialog):
            dialog.show()
            dialog.raise_()
            dialog.activateWindow()
            return

        from app.ui.dialogs.performance_monitor_dialog import PerformanceMonitorDialog

        dlg = PerformanceMonitorDialog(monitor=self._app_perf_monitor, parent=self)
        setattr(self, "_app_perf_dialog", dlg)

        def _clear_dialog(*_args) -> None:
            setattr(self, "_app_perf_dialog", None)

        dlg.finished.connect(_clear_dialog)
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()

    def refresh_app_performance_monitor_visibility(self) -> None:
        """根据 settings 刷新全局性能监控（立即生效，无需重启）。"""
        monitor_enabled = bool(getattr(settings, "APP_PERF_MONITOR_ENABLED", False))
        overlay_enabled = bool(getattr(settings, "APP_PERF_OVERLAY_ENABLED", False))
        stall_threshold_ms = float(getattr(settings, "APP_PERF_STALL_THRESHOLD_MS", 250.0))
        capture_stacks = bool(getattr(settings, "APP_PERF_CAPTURE_STACKS_ENABLED", True))

        # 若悬浮面板已被关闭（可能来自设置页），则不再保留“由快捷键临时强制开启监控”的标记。
        forced = bool(getattr(self, "_app_perf_monitor_forced_by_hotkey", False))
        if forced and not overlay_enabled:
            setattr(self, "_app_perf_monitor_forced_by_hotkey", False)

        monitor = getattr(self, "_app_perf_monitor", None)
        if monitor is not None and hasattr(monitor, "configure"):
            monitor.configure(
                stall_threshold_ms=stall_threshold_ms,
                capture_stacks=capture_stacks,
            )

        if monitor is not None and hasattr(monitor, "start") and hasattr(monitor, "stop"):
            if monitor_enabled or overlay_enabled:
                monitor.start()
            else:
                monitor.stop()

        overlay = getattr(self, "_app_perf_overlay", None)
        if isinstance(overlay, AppPerformanceOverlay):
            if overlay_enabled and (monitor_enabled or overlay_enabled):
                overlay.start()
            else:
                overlay.stop()

        # 同步菜单动作的勾选态（避免设置页修改后动作状态不一致）
        action = getattr(self, "app_perf_overlay_action", None)
        if isinstance(action, QtGui.QAction):
            desired = bool(overlay_enabled)
            if action.isChecked() != desired:
                action.blockSignals(True)
                action.setChecked(desired)
                action.blockSignals(False)

    def _on_app_perf_overlay_toggled(self, enabled: bool) -> None:
        """F11 开关：显示/隐藏“全局性能悬浮面板”（卡顿定位）。"""
        will_enable = bool(enabled)
        if will_enable:
            settings.APP_PERF_OVERLAY_ENABLED = True
            was_monitor_enabled = bool(getattr(settings, "APP_PERF_MONITOR_ENABLED", False))
            if not was_monitor_enabled:
                settings.APP_PERF_MONITOR_ENABLED = True
                setattr(self, "_app_perf_monitor_forced_by_hotkey", True)
        else:
            settings.APP_PERF_OVERLAY_ENABLED = False
            forced = bool(getattr(self, "_app_perf_monitor_forced_by_hotkey", False))
            if forced:
                settings.APP_PERF_MONITOR_ENABLED = False
                setattr(self, "_app_perf_monitor_forced_by_hotkey", False)

        self.refresh_app_performance_monitor_visibility()

        toast = getattr(self, "_show_toast", None)
        if callable(toast):
            toast("性能悬浮面板：已显示" if will_enable else "性能悬浮面板：已隐藏", "info")

    def _setup_nav_bar(self, main_layout: QtWidgets.QHBoxLayout) -> None:
        """创建左侧导航栏并挂载到主布局。"""
        self.nav_bar = NavigationBar()
        self.nav_bar.mode_changed.connect(self._on_mode_changed)
        open_ui_preview = getattr(self, "_open_ui_preview_browser", None)
        if callable(open_ui_preview):
            self.nav_bar.ensure_extension_button(
                key="ui_preview",
                icon_text="UI",
                label="UI预览",
                on_click=open_ui_preview,
                tooltip="打开 UI 控件组预览页，查看当前项目的页面与控件组合效果。",
            )
        open_ui_workbench = getattr(self, "_open_ui_workbench_browser", None)
        if callable(open_ui_workbench):
            self.nav_bar.ensure_extension_button(
                key="ui_workbench",
                icon_text="拼",
                label="UI拼图",
                on_click=open_ui_workbench,
                tooltip="打开 UI 拼图工作台，查看内置 Workbench 与页面拼装入口。",
            )
        open_collage_preview = getattr(self, "_open_collage_preview", None)
        if callable(open_collage_preview):
            self.nav_bar.ensure_extension_button(
                key="collage_preview",
                icon_text="拼贴",
                label="拼贴预览",
                on_click=open_collage_preview,
                tooltip="打开扁平化拼贴视图；若本地测试服务未启动，会先带你进入本地测试窗口。",
            )
        open_local_sim = getattr(self, "_open_local_graph_sim_dialog", None)
        if callable(open_local_sim):
            self.nav_bar.ensure_extension_button(
                key="local_graph_sim",
                icon_text="🧪",
                label="本地测试",
                on_click=open_local_sim,
                tooltip="节点图 + UI（HTML）本地测试：浏览器预览 + 点击注入 + 状态回显",
            )
        open_effect_preview = getattr(self, "_open_effect_preview", None)
        if callable(open_effect_preview):
            self.nav_bar.ensure_extension_button(
                key="effect_preview",
                icon_text="⚡",
                label="特效预览",
                on_click=open_effect_preview,
                tooltip="打开“千星沙箱全特效预览”（Web）",
            )
        main_layout.addWidget(self.nav_bar)

    def _create_central_stack(self) -> None:
        """Create lazy central pages while keeping the ViewMode index order stable."""
        self.central_stack = QtWidgets.QStackedWidget()
        self._central_page_specs_by_attr: dict[str, StackPageSpec] = {}
        self._central_page_attrs_by_mode: dict[ViewMode, str] = {}
        self._central_page_hosts: dict[str, LazyPageHost] = {}
        self._central_page_widgets: dict[str, QtWidgets.QWidget] = {}
        self._central_page_realize_hooks: dict[str, list[Callable[[QtWidgets.QWidget], None]]] = {}

        for expected_index, page_spec in enumerate(self._central_page_specs()):
            if page_spec.attribute_name is None:
                raise ValueError("central pages must expose a stable attribute name")
            if page_spec.view_mode.value != expected_index:
                raise ValueError(
                    f"central page order mismatch: expected ViewMode index {expected_index}, got {page_spec.view_mode}"
                )

            attr_name = page_spec.attribute_name
            placeholder_title = page_spec.placeholder_title or page_spec.view_mode.to_string()
            host = LazyPageHost(
                title=placeholder_title,
                description=page_spec.placeholder_description,
            )
            host.setProperty("viewMode", page_spec.view_mode.to_string())
            host.setProperty("pageAttr", attr_name)

            self._central_page_specs_by_attr[attr_name] = page_spec
            self._central_page_attrs_by_mode[page_spec.view_mode] = attr_name
            self._central_page_hosts[attr_name] = host
            self.central_stack.addWidget(host)
            setattr(
                self,
                attr_name,
                LazyWidgetProxy(
                    label=attr_name,
                    resolver=lambda attr_name=attr_name: self._ensure_central_page_realized(attr_name),
                ),
            )

            if page_spec.eager:
                self._ensure_central_page_realized(attr_name)

    def register_central_page_realize_hook(
        self,
        attr_name: str,
        callback: Callable[[QtWidgets.QWidget], None],
    ) -> None:
        hooks = self._central_page_realize_hooks.setdefault(str(attr_name), [])
        hooks.append(callback)
        widget = self._central_page_widgets.get(str(attr_name))
        if widget is not None:
            callback(widget)

    def _run_central_page_realize_hooks(self, attr_name: str, widget: QtWidgets.QWidget) -> None:
        for callback in list(self._central_page_realize_hooks.get(str(attr_name), [])):
            callback(widget)

    def _central_page_attr_for_mode(self, view_mode: ViewMode) -> str:
        attr_name = self._central_page_attrs_by_mode.get(view_mode)
        if not attr_name:
            raise KeyError(f"missing central page for mode: {view_mode}")
        return attr_name

    def _get_realized_central_page(self, attr_name: str) -> QtWidgets.QWidget | None:
        return self._central_page_widgets.get(str(attr_name))

    def _is_central_page_realized(self, attr_name: str) -> bool:
        return self._get_realized_central_page(attr_name) is not None

    def _ensure_view_mode_page_realized(self, view_mode: ViewMode) -> QtWidgets.QWidget:
        return self._ensure_central_page_realized(self._central_page_attr_for_mode(view_mode))

    def _ensure_central_page_realized(self, attr_name: str) -> QtWidgets.QWidget:
        normalized_attr = str(attr_name or "").strip()
        if not normalized_attr:
            raise ValueError("central page attribute name cannot be empty")

        existing = self._central_page_widgets.get(normalized_attr)
        if existing is not None:
            return existing

        page_spec = self._central_page_specs_by_attr.get(normalized_attr)
        if page_spec is None:
            raise KeyError(f"unknown central page attribute: {normalized_attr}")

        host = self._central_page_hosts[normalized_attr]
        page_widget = page_spec.builder()
        host.install_page_widget(page_widget)
        self._central_page_widgets[normalized_attr] = page_widget
        setattr(self, normalized_attr, page_widget)
        if page_spec.after_create is not None:
            page_spec.after_create(page_widget)
        keymap_store = getattr(self.app_state, "keymap_store", None)
        apply_shortcuts = getattr(page_widget, "apply_keymap_shortcuts", None)
        if keymap_store is not None and callable(apply_shortcuts):
            apply_shortcuts(keymap_store)
        self._apply_default_context_to_page(normalized_attr, page_widget)
        self._run_central_page_realize_hooks(normalized_attr, page_widget)
        self.view_state.mark_page_realized(normalized_attr)
        return page_widget

    def _current_package_id_for_view_state(self) -> str:
        package_controller = getattr(self, "package_controller", None)
        return str(getattr(package_controller, "current_package_id", "") or "")

    def _current_resource_library_fingerprint(self) -> str:
        resource_manager = getattr(self.app_state, "resource_manager", None)
        get_fingerprint = getattr(resource_manager, "get_resource_library_fingerprint", None)
        if callable(get_fingerprint):
            return str(get_fingerprint() or "")
        return ""

    def _should_refresh_page(self, attr_name: str) -> bool:
        return self.view_state.should_refresh_page(
            str(attr_name),
            package_id=self._current_package_id_for_view_state(),
            resource_fingerprint=self._current_resource_library_fingerprint(),
        )

    def _sync_page_refresh_snapshot(self, attr_name: str) -> None:
        self.view_state.sync_page_refresh_snapshot(
            str(attr_name),
            package_id=self._current_package_id_for_view_state(),
            resource_fingerprint=self._current_resource_library_fingerprint(),
        )

    def _mark_pages_needing_refresh(self, *attr_names: str) -> None:
        self.view_state.mark_page_needs_refresh(*[str(attr_name) for attr_name in attr_names if attr_name])

    def _apply_default_context_to_page(self, attr_name: str, widget: QtWidgets.QWidget) -> None:
        if attr_name in {
            "template_widget",
            "placement_widget",
            "combat_widget",
            "management_widget",
            "graph_library_widget",
        }:
            package = getattr(getattr(self, "package_controller", None), "current_package", None)
            set_context = getattr(widget, "set_context", None)
            if package is not None and callable(set_context):
                set_context(package)
            return

        if attr_name == "composite_widget":
            set_context = getattr(widget, "set_context", None)
            if callable(set_context):
                set_context(
                    getattr(getattr(self, "package_controller", None), "current_package_id", None),
                    getattr(getattr(self, "package_controller", None), "current_package_index", None),
                )

    def _central_page_specs(self) -> Iterable[StackPageSpec]:
        """集中描述中央堆叠页，新增模式时只需扩展此列表。"""
        return (
            StackPageSpec(
                ViewMode.TEMPLATE,
                "template_widget",
                self._create_template_page,
                placeholder_title="模板库",
                placeholder_description="首次进入时再加载模板列表与详情区。",
            ),
            StackPageSpec(
                ViewMode.PLACEMENT,
                "placement_widget",
                self._create_placement_page,
                placeholder_title="实体摆放",
                placeholder_description="首次进入时再构建实例列表与层级面板。",
            ),
            StackPageSpec(
                ViewMode.COMBAT,
                "combat_widget",
                self._create_combat_page,
                placeholder_title="战斗预设",
                placeholder_description="首次进入时再加载战斗预设工作区。",
            ),
            StackPageSpec(
                ViewMode.MANAGEMENT,
                "management_widget",
                self._create_management_page,
                placeholder_title="管理",
                placeholder_description="首次进入时再装配管理总览与创作入口。",
            ),
            StackPageSpec(
                ViewMode.TODO,
                "todo_widget",
                self._create_todo_page,
                placeholder_title="任务清单",
                placeholder_description="首次进入时再创建任务树、预览和执行上下文。",
            ),
            StackPageSpec(
                ViewMode.COMPOSITE,
                "composite_widget",
                self._create_composite_page,
                placeholder_title="复合节点",
                placeholder_description="首次进入时再加载复合节点目录与详情页。",
            ),
            StackPageSpec(
                ViewMode.GRAPH_LIBRARY,
                "graph_library_widget",
                self._create_graph_library_page,
                placeholder_title="节点图库",
                placeholder_description="首次进入时再构建图库列表与引用摘要。",
            ),
            StackPageSpec(
                ViewMode.VALIDATION,
                "validation_panel",
                self._create_validation_page,
                placeholder_title="校验",
                placeholder_description="首次进入时再装配校验结果面板。",
            ),
            # 节点图编辑器视图由 AppState 持有，不在主窗口上再暴露兼容别名（避免多真源）。
            StackPageSpec(
                ViewMode.GRAPH_EDITOR,
                "graph_editor_canvas_host",
                self._create_graph_editor_page,
                placeholder_title="节点图编辑器",
                placeholder_description="首次进入时再挂接共享画布与顶部操作带。",
            ),
            StackPageSpec(
                ViewMode.PACKAGES,
                "package_library_widget",
                self._create_package_library_page,
                placeholder_title="项目存档",
                placeholder_description="首次进入时再构建存档目录与资源总览。",
            ),
        )

    def _create_template_page(self) -> TemplateLibraryWidget:
        """元件库页面（ViewMode.TEMPLATE）。"""
        template_widget = TemplateLibraryWidget()
        return template_widget

    def _create_placement_page(self) -> EntityPlacementWidget:
        """实体摆放页面（ViewMode.PLACEMENT）。"""
        placement_widget = EntityPlacementWidget()
        return placement_widget

    def _create_combat_page(self) -> CombatPresetsWidget:
        """战斗预设页面（ViewMode.COMBAT）。"""
        combat_widget = CombatPresetsWidget()
        return combat_widget

    def _create_management_page(self) -> ManagementLibraryWidget:
        """管理面板页面（ViewMode.MANAGEMENT）。"""
        management_widget = ManagementLibraryWidget()
        return management_widget

    def _create_todo_page(self) -> TodoListWidget:
        """任务清单页面（ViewMode.TODO）。"""
        todo_widget = TodoListWidget()
        return todo_widget

    def _create_composite_page(self) -> QtWidgets.QWidget:
        """复合节点页面（ViewMode.COMPOSITE）。"""
        from app.ui.composite.composite_node_manager_widget import CompositeNodeManagerWidget

        return CompositeNodeManagerWidget(
            self.app_state.workspace_path,
            self.app_state.node_library,
            resource_manager=self.app_state.resource_manager,
            package_index_manager=self.app_state.package_index_manager,
        )

    def _create_graph_library_page(self) -> GraphLibraryWidget:
        """节点图库页面（ViewMode.GRAPH_LIBRARY）。"""
        graph_library_widget = GraphLibraryWidget(
            self.app_state.resource_manager,
            self.app_state.package_index_manager,
        )
        return graph_library_widget

    def _create_validation_page(self) -> ValidationPanel:
        """验证面板页面（ViewMode.VALIDATION）。"""
        validation_panel = ValidationPanel()
        validation_panel.setMinimumWidth(600)
        return validation_panel

    def _create_graph_editor_page(self) -> QtWidgets.QWidget:
        """节点图编辑页面（ViewMode.GRAPH_EDITOR）。

        注意：中央堆叠页使用“Host 容器”承载全局唯一的 `app_state.graph_view`，
        以便同一张画布可以在 TODO 预览与编辑器之间移动复用。
        """
        from app.ui.graph.graph_canvas_host import GraphCanvasHost
        from app.ui.gsts_publish import create_graph_editor_publish_button

        graph_view = self.app_state.graph_view
        graph_view.setMinimumWidth(400)

        host = GraphCanvasHost()
        host.setObjectName("graphEditorCanvasHost")
        host.attach_view(graph_view)
        if host.layout() is not None:
            host.layout().setContentsMargins(18, 18, 18, 18)
            host.layout().setSpacing(0)

        self.graph_editor_todo_button = QtWidgets.QPushButton("前往执行", graph_view)
        self.graph_editor_todo_button.setObjectName("graphEditorTodoButton")
        self.graph_editor_todo_button.setCursor(QtGui.QCursor(QtCore.Qt.CursorShape.PointingHandCursor))
        self.graph_editor_todo_button.setProperty("kind", "graph_accent")
        self.graph_editor_todo_button.setProperty("graphControlSlot", "todo")
        todo_icon = ThemeManager.asset_icon("graph-command-run")
        if not todo_icon.isNull():
            self.graph_editor_todo_button.setIcon(todo_icon)
            self.graph_editor_todo_button.setIconSize(QtCore.QSize(16, 16))
        self.graph_editor_todo_button.setToolTip("前往任务清单并定位/生成当前图对应的执行步骤")
        self.graph_editor_todo_button.setVisible(False)
        self.graph_editor_todo_button.clicked.connect(self._on_graph_editor_execute_from_todo)
        graph_view.set_extra_top_right_button(self.graph_editor_todo_button)
        graph_view.ensure_top_right_extension_widget(
            "gsts_compile_inject",
            create_widget=lambda view: create_graph_editor_publish_button(self, view),
            visible=True,
        )
        return host

    def _create_package_library_page(self) -> PackageLibraryWidget:
        """存档页面（ViewMode.PACKAGES）。"""
        package_library_widget = PackageLibraryWidget(
            self.app_state.resource_manager,
            self.app_state.package_index_manager,
        )
        return package_library_widget

    def _ensure_right_panel_widget(self, tab_id: str) -> QtWidgets.QWidget:
        return self.right_panel_registry.ensure_instantiated(tab_id)

    def _get_realized_right_panel_widget(self, tab_id: str) -> QtWidgets.QWidget | None:
        return self.right_panel_registry.get_existing_widget(tab_id)

    def register_right_panel_realize_hook(
        self,
        tab_id: str,
        callback: Callable[[QtWidgets.QWidget], None],
    ) -> None:
        self.right_panel_registry.add_instantiation_hook(tab_id, callback)

    def _create_lazy_right_panel_proxy(self, attr_name: str, tab_id: str) -> None:
        setattr(
            self,
            attr_name,
            LazyWidgetProxy(
                label=attr_name,
                resolver=lambda tab_id=tab_id: self._ensure_right_panel_widget(tab_id),
            ),
        )

    def _create_right_panel_container(self) -> None:
        """创建右侧标签面板及属性相关组件。"""
        self.right_panel_container = QtWidgets.QWidget()
        self.right_panel_container.setObjectName("rightPanelContainer")
        right_panel_layout = QtWidgets.QVBoxLayout(self.right_panel_container)
        right_panel_layout.setContentsMargins(0, 0, 0, 0)
        right_panel_layout.setSpacing(0)

        self.side_tab = QtWidgets.QTabWidget(self.right_panel_container)
        self.side_tab.setObjectName("sideTab")
        # 右侧 tab 切换/增删时刷新右上角保存状态提示，确保只读页签不残留“已保存”文案
        if hasattr(self, "_on_right_panel_tab_changed"):
            self.side_tab.currentChanged.connect(self._on_right_panel_tab_changed)  # type: ignore[arg-type]
        right_panel_layout.addWidget(self.side_tab, 1)

        # 右侧标签注册表：集中管理 tab_id -> widget/标题/模式约束
        self.right_panel_registry = RightPanelRegistry(
            side_tab=self.side_tab,
            right_panel_container=self.right_panel_container,
        )

        # 安装主窗口 Feature（渐进迁移的单点扩展口）
        self._install_main_window_features()

        # 初始状态下可能没有任何可见 tab：统一由 RightPanelRegistry 决定容器可见性。
        self.right_panel_registry.update_visibility()

        self.right_panel_container.setMinimumWidth(340)
        # 右侧属性面板允许更宽：部分表格/多列编辑面板在窄宽度下可用性较差。
        self.right_panel_container.setMaximumWidth(980)

    def _install_main_window_features(self) -> None:
        """安装默认主窗口 Feature 集合。

        约定：在 `side_tab` 与 `right_panel_registry` 初始化完成后调用，
        让 Feature 可以创建自己的控件并注册到右侧标签注册表中。
        """
        from app.ui.main_window.features import install_default_main_window_features

        self.main_window_features = install_default_main_window_features(main_window=self)

    def _panel_resources(self) -> tuple[object, object]:
        resource_manager = self.app_state.resource_manager
        package_index_manager = self.app_state.package_index_manager
        return resource_manager, package_index_manager

    def _build_property_panel(self) -> TemplateInstancePanel:
        resource_manager, package_index_manager = self._panel_resources()
        panel = TemplateInstancePanel(resource_manager, package_index_manager)
        panel.setMinimumWidth(300)
        return panel

    def _build_player_editor_panel(self) -> CombatPlayerEditorPanel:
        resource_manager, package_index_manager = self._panel_resources()
        return CombatPlayerEditorPanel(resource_manager, package_index_manager, self.right_panel_container)

    def _build_player_class_panel(self) -> CombatPlayerClassPanel:
        resource_manager, package_index_manager = self._panel_resources()
        return CombatPlayerClassPanel(resource_manager, package_index_manager, self.right_panel_container)

    def _build_skill_panel(self) -> CombatSkillPanel:
        resource_manager, package_index_manager = self._panel_resources()
        panel = CombatSkillPanel(resource_manager, package_index_manager, self.right_panel_container)
        panel.setMinimumWidth(360)
        return panel

    def _build_item_panel(self) -> CombatItemPanel:
        resource_manager, package_index_manager = self._panel_resources()
        panel = CombatItemPanel(resource_manager, package_index_manager, self.right_panel_container)
        panel.setMinimumWidth(360)
        return panel

    def _build_graph_property_panel(self) -> GraphPropertyPanel:
        resource_manager, package_index_manager = self._panel_resources()
        panel = GraphPropertyPanel(resource_manager, package_index_manager)
        panel.setMinimumWidth(300)
        return panel

    def _build_graph_used_definitions_panel(self) -> QtWidgets.QWidget:
        from app.ui.panels.graph.graph_used_definitions_panel import GraphUsedDefinitionsPanel

        resource_manager, package_index_manager = self._panel_resources()
        panel = GraphUsedDefinitionsPanel(resource_manager, package_index_manager, self.right_panel_container)
        panel.setMinimumWidth(360)
        return panel

    def _build_composite_property_panel(self) -> CompositeNodePropertyPanel:
        panel = CompositeNodePropertyPanel(self.app_state.package_index_manager)
        panel.setMinimumWidth(300)
        return panel

    def _build_composite_pin_panel(self) -> CompositeNodePinPanel:
        panel = CompositeNodePinPanel()
        panel.setMinimumWidth(300)
        return panel

    def _build_management_property_panel(self) -> ManagementPropertyPanel:
        panel = ManagementPropertyPanel(self.right_panel_container)
        panel.setMinimumWidth(300)
        return panel

    def _build_equipment_entry_panel(self) -> QtWidgets.QWidget:
        from app.ui.panels.equipment_data_management_panel import EquipmentEntryManagementPanel

        panel = EquipmentEntryManagementPanel(self.right_panel_container)
        panel.setMinimumWidth(380)
        return panel

    def _build_equipment_tag_panel(self) -> QtWidgets.QWidget:
        from app.ui.panels.equipment_data_management_panel import EquipmentTagManagementPanel

        panel = EquipmentTagManagementPanel(self.right_panel_container)
        panel.setMinimumWidth(360)
        return panel

    def _build_equipment_type_panel(self) -> QtWidgets.QWidget:
        from app.ui.panels.equipment_data_management_panel import EquipmentTypeManagementPanel

        panel = EquipmentTypeManagementPanel(self.right_panel_container)
        panel.setMinimumWidth(380)
        return panel

    def _build_peripheral_system_panel(self) -> PeripheralSystemManagementPanel:
        panel = PeripheralSystemManagementPanel(self.right_panel_container)
        panel.setMinimumWidth(360)
        return panel

    def _build_main_camera_panel(self) -> MainCameraManagementPanel:
        panel = MainCameraManagementPanel(self.right_panel_container)
        panel.setMinimumWidth(360)
        return panel

    def _build_signal_management_panel(self) -> SignalManagementPanel:
        panel = SignalManagementPanel(self.right_panel_container)
        panel.setMinimumWidth(360)
        return panel

    def _build_struct_definition_panel(self) -> StructDefinitionManagementPanel:
        panel = StructDefinitionManagementPanel(self.right_panel_container)
        panel.setMinimumWidth(360)
        return panel

    def _build_validation_detail_panel(self) -> ValidationDetailPanel:
        return ValidationDetailPanel(self.right_panel_container)

    def _build_ui_control_settings_panel(self) -> UIControlSettingsPanel:
        return UIControlSettingsPanel()

    def _setup_menubar(self) -> None:
        """设置菜单栏"""
        self.menuBar()

        # Ctrl+K / Ctrl+Shift+P：全局搜索/命令面板（避免与 Ctrl+P 全局暂停冲突）
        self.command_palette_action = QtGui.QAction("全局搜索 / 命令面板", self)
        open_palette = getattr(self, "_open_command_palette", None)
        if callable(open_palette):
            self.command_palette_action.triggered.connect(open_palette)
        self.addAction(self.command_palette_action)

        # F5 快捷键：切换到验证页面并触发验证
        self.validate_action = QtGui.QAction("验证项目存档", self)
        self.validate_action.triggered.connect(self._switch_to_validation_and_validate)
        self.addAction(self.validate_action)

        # F12 快捷键：开启/关闭 UI 开发者工具（悬停显示控件信息）
        self.dev_tools_action = QtGui.QAction("开发者工具（悬停显示控件）", self)
        self.dev_tools_action.setCheckable(True)
        self.dev_tools_action.toggled.connect(self._on_dev_tools_toggled)
        self.addAction(self.dev_tools_action)

        # F11 快捷键：显示/隐藏“全局性能悬浮面板”（卡顿定位）
        self.app_perf_overlay_action = QtGui.QAction("性能悬浮面板（卡顿定位）", self)
        self.app_perf_overlay_action.setCheckable(True)
        self.app_perf_overlay_action.toggled.connect(self._on_app_perf_overlay_toggled)
        desired = bool(getattr(settings, "APP_PERF_OVERLAY_ENABLED", False))
        self.app_perf_overlay_action.blockSignals(True)
        self.app_perf_overlay_action.setChecked(desired)
        self.app_perf_overlay_action.blockSignals(False)
        self.addAction(self.app_perf_overlay_action)

        # 统一应用 KeymapStore 中的快捷键配置
        self._apply_keymap_shortcuts()

    def _setup_toolbar(self) -> None:
        """设置工具栏"""
        toolbar = self.addToolBar("工具")
        toolbar.setObjectName("mainWindowToolbar")
        toolbar.setMovable(False)
        toolbar.setFloatable(False)
        toolbar.setIconSize(QtCore.QSize(16, 16))

        # 后退 / 前进（全局导航历史）
        back_action = QtGui.QAction(
            self.style().standardIcon(QtWidgets.QStyle.StandardPixmap.SP_ArrowBack),
            "后退",
            self,
        )
        back_action.setToolTip("后退")
        back_action.setEnabled(False)
        back_action.triggered.connect(self._on_navigate_back)
        toolbar.addAction(back_action)
        self.navigation_back_action = back_action

        forward_action = QtGui.QAction(
            self.style().standardIcon(QtWidgets.QStyle.StandardPixmap.SP_ArrowForward),
            "前进",
            self,
        )
        forward_action.setToolTip("前进")
        forward_action.setEnabled(False)
        forward_action.triggered.connect(self._on_navigate_forward)
        toolbar.addAction(forward_action)
        self.navigation_forward_action = forward_action

        # 存档选择
        self.package_combo = QtWidgets.QComboBox()
        self.package_combo.setMinimumWidth(200)
        self.package_combo.currentIndexChanged.connect(self._on_package_combo_changed)
        toolbar.addWidget(QtWidgets.QLabel(" 项目存档: "))
        toolbar.addWidget(self.package_combo)

        toolbar.addSeparator()

        # 新建存档
        new_package_action = QtGui.QAction("新建项目存档", self)
        new_package_action.triggered.connect(lambda: self.package_controller.create_package(self))
        toolbar.addAction(new_package_action)

        # 保存
        save_action = QtGui.QAction("保存", self)
        # 统一保存语义：flush 去抖缓冲 + 按脏块增量保存（无改动则不写盘）。
        # 由主窗口统一入口负责更新“保存状态”标签与给出用户反馈。
        save_action.triggered.connect(self._on_save_requested_from_toolbar)
        toolbar.addAction(save_action)

        toolbar.addSeparator()

        # 设置 / 刷新 / 重启按钮组
        shortcuts_action = QtGui.QAction("⌨️ 快捷键", self)
        shortcuts_action.setToolTip("打开快捷键面板（查看当前程序快捷键）")
        open_shortcuts_panel = getattr(self, "_open_shortcut_help_panel", None)
        if callable(open_shortcuts_panel):
            shortcuts_action.triggered.connect(open_shortcuts_panel)
        toolbar.addAction(shortcuts_action)

        settings_action = QtGui.QAction("⚙️ 设置", self)
        settings_action.setToolTip("打开程序设置")
        settings_action.triggered.connect(self._open_settings_dialog)
        toolbar.addAction(settings_action)

        update_action = QtGui.QAction("刷新", self)
        update_action.setToolTip("刷新资源库（当外部工具修改节点图、管理配置等资源时手动触发）")
        update_action.triggered.connect(self._on_manual_refresh_resource_library)
        toolbar.addAction(update_action)

        check_updates_action = QtGui.QAction("检查更新", self)
        check_updates_action.setToolTip("检查当前版本是否为 GitHub 最新 Release")
        check_updates_action.triggered.connect(self._on_check_for_updates)
        toolbar.addAction(check_updates_action)

        check_environment_action = QtGui.QAction("检查环境", self)
        check_environment_action.setToolTip(
            "检查千星沙箱所在屏幕的分辨率/缩放、沙箱是否已打开，以及管理员权限与程序版本"
        )
        check_environment_action.triggered.connect(self._on_check_environment)
        toolbar.addAction(check_environment_action)

        import_action = QtGui.QAction("导入", self)
        import_action.setToolTip("读取 .gil 或导入 .gia 并写入项目存档")
        import_action.triggered.connect(self._on_import_requested_from_toolbar)
        toolbar.addAction(import_action)

        export_action = QtGui.QAction("导出", self)
        export_action.setToolTip("打开导出中心（.gil/.gia）")
        export_action.triggered.connect(self._on_export_requested_from_toolbar)
        toolbar.addAction(export_action)

        restart_action = QtGui.QAction("重启", self)
        restart_action.setToolTip("重启程序以应用需要启动阶段生效的设置")
        restart_action.triggered.connect(self._restart_application_from_toolbar)
        toolbar.addAction(restart_action)

        toolbar.addSeparator()

        # 添加弹簧，将保存状态推到右侧
        spacer = QtWidgets.QWidget()
        spacer.setSizePolicy(
            QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Preferred
        )
        toolbar.addWidget(spacer)

        # 保存状态指示器
        self.save_status_label = QtWidgets.QLabel("已保存")
        self.save_status_label.setObjectName("saveStatusLabel")
        self.save_status_label.setProperty("status", "saved")
        toolbar.addWidget(self.save_status_label)

        # （已移除）真实执行入口按钮

        # Toolbar 创建完成后，统一应用 KeymapStore 中的快捷键配置（补齐后退/前进等）。
        self._apply_keymap_shortcuts()

    def _on_import_requested_from_toolbar(self) -> None:
        """工具栏“导入”：读取 `.gil` 或导入 `.gia` 并写入项目存档。

        约定：行为必须与“项目存档 → 导入/导出中心 → 导入”一致，避免出现两套导入链路。
        """
        from importlib.util import find_spec

        from app.ui.foundation import dialog_utils

        has_read_gil_full = find_spec("ugc_file_tools.ui_integration.read_gil") is not None
        has_read_gil_selected = find_spec("ugc_file_tools.ui_integration.read_gil_selected") is not None
        has_read_gia = find_spec("ugc_file_tools.ui_integration.read_gia") is not None

        if (not has_read_gil_full and not has_read_gil_selected) and (not has_read_gia):
            dialog_utils.show_warning_dialog(
                self,
                "未启用导入工具",
                "未检测到 ugc_file_tools 扩展，无法导入 `.gil/.gia`。\n"
                "请确保工作区存在 private_extensions/ugc_file_tools，并在启动日志中看到扩展已加载。",
            )
            return

        if has_read_gia and (not has_read_gil_full and not has_read_gil_selected):
            from ugc_file_tools.ui_integration.read_gia import on_read_clicked

            on_read_clicked(self)
            return

        if (has_read_gil_full or has_read_gil_selected) and (not has_read_gia):
            if has_read_gil_selected:
                from ugc_file_tools.ui_integration.read_gil_selected import on_read_clicked

                on_read_clicked(self)
                return
            from ugc_file_tools.ui_integration.read_gil import on_read_clicked

            on_read_clicked(self)
            return

        choices: list[tuple[str, str, str]] = []
        if has_read_gil_selected:
            choices.append(("gil_selected", "读取 .gil（选择）…", "action"))
        if has_read_gil_full:
            choices.append(("gil_full", "读取 .gil（整包）…", "action"))
        if has_read_gia:
            choices.append(("gia", "导入 .gia…", "action"))
        choices.append(("cancel", "取消", "reject"))

        choice = dialog_utils.ask_choice_dialog(
            self,
            "选择导入方式",
            "请选择要导入的内容：",
            icon="question",
            choices=choices,
            default_choice_key=("gil_selected" if has_read_gil_selected else ("gil_full" if has_read_gil_full else "gia")),
            escape_choice_key="cancel",
        )
        if choice == "gil_selected":
            from ugc_file_tools.ui_integration.read_gil_selected import on_read_clicked

            on_read_clicked(self)
            return
        if choice == "gil_full":
            from ugc_file_tools.ui_integration.read_gil import on_read_clicked

            on_read_clicked(self)
            return
        if choice == "gia":
            from ugc_file_tools.ui_integration.read_gia import on_read_clicked

            on_read_clicked(self)
            return

    def _on_export_requested_from_toolbar(self) -> None:
        """工具栏“导出”：打开导出中心（仅导出）。

        约定：行为必须与“项目存档 → 导入/导出中心 → 导出”一致，避免出现两套导出链路。
        """
        from importlib.util import find_spec

        from app.ui.foundation import dialog_utils

        if find_spec("ugc_file_tools.ui_integration.export_wizard") is None:
            dialog_utils.show_warning_dialog(
                self,
                "未启用导出工具",
                "未检测到 ugc_file_tools 扩展，无法打开导出中心。\n"
                "请确保工作区存在 private_extensions/ugc_file_tools，并在启动日志中看到扩展已加载。",
            )
            return

        from ugc_file_tools.ui_integration.export_wizard import on_open_export_center_clicked

        on_open_export_center_clicked(self)

    def _restart_application_from_toolbar(self) -> None:
        """从主窗口工具栏重启整个应用，行为与设置对话框中的重启一致。"""
        application = QtWidgets.QApplication.instance()
        if application is None:
            return
        QtCore.QProcess.startDetached(sys.executable, ["-m", "app.cli.run_app"])
        application.quit()
