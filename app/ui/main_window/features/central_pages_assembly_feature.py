from __future__ import annotations

from typing import Any, Callable

from app.ui.main_window.features.feature_protocol import MainWindowFeature
from app.ui.main_window.wiring import (
    bind_graph_library_page,
    bind_management_page,
    bind_package_library_page,
    bind_todo_page,
    bind_validation_page,
)


class CentralPagesAssemblyFeature(MainWindowFeature):
    """Attach central-page signals when a page is first realized."""

    feature_id = "central_pages_assembly"

    def install(self, *, main_window: Any) -> None:
        connect_optional_signal = getattr(main_window, "_connect_optional_signal", None)
        if not callable(connect_optional_signal):
            raise RuntimeError("CentralPagesAssemblyFeature requires _connect_optional_signal")

        main_window.register_central_page_realize_hook(
            "template_widget",
            lambda widget: self._bind_template_page(main_window, widget, connect_optional_signal),
        )
        main_window.register_central_page_realize_hook(
            "placement_widget",
            lambda widget: self._bind_placement_page(main_window, widget, connect_optional_signal),
        )
        main_window.register_central_page_realize_hook(
            "combat_widget",
            lambda widget: self._bind_combat_page(main_window, widget, connect_optional_signal),
        )
        main_window.register_central_page_realize_hook(
            "management_widget",
            lambda widget: self._bind_management_page(main_window, widget, connect_optional_signal),
        )
        main_window.register_central_page_realize_hook(
            "todo_widget",
            lambda widget: self._bind_todo_page(main_window, widget),
        )
        main_window.register_central_page_realize_hook(
            "graph_library_widget",
            lambda widget: self._bind_graph_library_page(main_window, widget),
        )
        main_window.register_central_page_realize_hook(
            "validation_panel",
            lambda widget: self._bind_validation_page(main_window, widget),
        )
        main_window.register_central_page_realize_hook(
            "package_library_widget",
            lambda widget: self._bind_package_library_page(main_window, widget, connect_optional_signal),
        )
        main_window.register_central_page_realize_hook(
            "composite_widget",
            lambda widget: self._bind_composite_page(main_window, widget),
        )

    def _bind_selection_page(
        self,
        *,
        widget: Any,
        connect_optional_signal: Callable[[object, str, Callable[..., None]], None],
        selection_handler: Callable[..., None],
        legacy_selection_signals: tuple[tuple[str, Callable[..., None]], ...],
        data_changed_handler: Callable[..., None],
    ) -> None:
        if hasattr(widget, "selection_changed"):
            connect_optional_signal(widget, "selection_changed", selection_handler)
        else:
            for signal_name, handler in legacy_selection_signals:
                connect_optional_signal(widget, signal_name, handler)
        connect_optional_signal(widget, "data_changed", data_changed_handler)

    def _bind_template_page(
        self,
        main_window: Any,
        widget: Any,
        connect_optional_signal: Callable[[object, str, Callable[..., None]], None],
    ) -> None:
        self._bind_selection_page(
            widget=widget,
            connect_optional_signal=connect_optional_signal,
            selection_handler=main_window._on_library_page_selection_changed,
            legacy_selection_signals=(("template_selected", main_window._on_template_selected),),
            data_changed_handler=main_window._on_library_page_data_changed,
        )

    def _bind_placement_page(
        self,
        main_window: Any,
        widget: Any,
        connect_optional_signal: Callable[[object, str, Callable[..., None]], None],
    ) -> None:
        self._bind_selection_page(
            widget=widget,
            connect_optional_signal=connect_optional_signal,
            selection_handler=main_window._on_library_page_selection_changed,
            legacy_selection_signals=(
                ("instance_selected", main_window._on_instance_selected),
                ("level_entity_selected", main_window._on_level_entity_selected),
            ),
            data_changed_handler=main_window._on_library_page_data_changed,
        )

    def _bind_combat_page(
        self,
        main_window: Any,
        widget: Any,
        connect_optional_signal: Callable[[object, str, Callable[..., None]], None],
    ) -> None:
        self._bind_selection_page(
            widget=widget,
            connect_optional_signal=connect_optional_signal,
            selection_handler=main_window._on_library_page_selection_changed,
            legacy_selection_signals=(
                ("player_template_selected", main_window._on_player_template_selected),
                ("player_class_selected", main_window._on_player_class_selected),
                ("skill_selected", main_window._on_skill_selected),
                ("item_selected", main_window._on_item_selected),
            ),
            data_changed_handler=main_window._on_library_page_data_changed,
        )

    def _bind_management_page(
        self,
        main_window: Any,
        widget: Any,
        connect_optional_signal: Callable[[object, str, Callable[..., None]], None],
    ) -> None:
        connect_optional_signal(widget, "data_changed", main_window._on_library_page_data_changed)
        connect_optional_signal(widget, "active_section_changed", main_window._on_management_section_changed)
        connect_optional_signal(widget, "selection_summary_changed", main_window._on_management_selection_changed)

        nav_coordinator = getattr(main_window, "nav_coordinator", None)
        if nav_coordinator is not None:
            bind_management_page(management_widget=widget, nav_coordinator=nav_coordinator)

    def _bind_todo_page(self, main_window: Any, widget: Any) -> None:
        widget.main_window = main_window
        app_state = getattr(main_window, "app_state", None)
        if app_state is not None and hasattr(app_state, "resource_manager"):
            widget.resource_manager = app_state.resource_manager

        nav_coordinator = getattr(main_window, "nav_coordinator", None)
        if nav_coordinator is not None:
            bind_todo_page(
                todo_widget=widget,
                nav_coordinator=nav_coordinator,
                on_todo_checked=main_window._on_todo_checked,
            )

    def _bind_graph_library_page(self, main_window: Any, widget: Any) -> None:
        widget.graph_selected.connect(main_window._on_graph_library_selected)
        widget.graph_double_clicked.connect(main_window._on_graph_library_double_clicked)

        nav_coordinator = getattr(main_window, "nav_coordinator", None)
        if nav_coordinator is not None:
            bind_graph_library_page(graph_library_widget=widget, nav_coordinator=nav_coordinator)

    def _bind_validation_page(self, main_window: Any, widget: Any) -> None:
        nav_coordinator = getattr(main_window, "nav_coordinator", None)
        if nav_coordinator is not None:
            bind_validation_page(validation_panel=widget, nav_coordinator=nav_coordinator)

    def _bind_package_library_page(
        self,
        main_window: Any,
        widget: Any,
        connect_optional_signal: Callable[[object, str, Callable[..., None]], None],
    ) -> None:
        widget.packages_changed.connect(main_window._refresh_package_list)
        connect_optional_signal(widget, "package_load_requested", main_window._on_packages_page_package_load_requested)
        connect_optional_signal(widget, "resource_activated", main_window._on_package_resource_activated)
        connect_optional_signal(
            widget,
            "management_resource_activated",
            main_window._on_package_management_resource_activated,
        )
        connect_optional_signal(
            widget,
            "management_item_requested",
            main_window._on_package_management_item_requested,
        )
        connect_optional_signal(widget, "graph_double_clicked", main_window._on_graph_library_double_clicked)

        nav_coordinator = getattr(main_window, "nav_coordinator", None)
        if nav_coordinator is not None:
            bind_package_library_page(package_library_widget=widget, nav_coordinator=nav_coordinator)

    def _bind_composite_page(self, main_window: Any, widget: Any) -> None:
        connect_optional_signal = getattr(main_window, "_connect_optional_signal", None)
        if not callable(connect_optional_signal):
            return
        connect_optional_signal(widget, "composite_library_updated", main_window._on_composite_library_updated)
        connect_optional_signal(widget, "composite_selected", main_window._on_composite_selected)

