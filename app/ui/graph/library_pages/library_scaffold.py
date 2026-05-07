"""Library page scaffolding and selection contracts."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from PyQt6 import QtCore, QtWidgets

from app.ui.panels.panel_scaffold import PanelScaffold, SectionCard


@dataclass(frozen=True)
class LibrarySelection:
    kind: str
    id: str
    context: dict[str, Any] | None = None


@dataclass(frozen=True)
class LibraryChangeEvent:
    kind: str
    id: str
    operation: str
    context: dict[str, Any] | None = None


class LibraryPageMixin:
    def set_context(self, view: Any) -> None:  # pragma: no cover - interface mixin
        raise NotImplementedError

    def reload(self) -> None:  # pragma: no cover - interface mixin
        raise NotImplementedError

    def get_selection(self) -> Optional[LibrarySelection]:
        return None

    def set_selection(self, selection: Optional[LibrarySelection]) -> None:
        _ = selection

    def notify_selection_state(
        self,
        has_selection: bool,
        *,
        context: dict[str, Any] | None = None,
    ) -> None:
        window = self.window()
        handler = getattr(window, "_on_library_selection_state_changed", None) if window else None
        if callable(handler):
            handler(has_selection, context or {})
            return
        if not has_selection:
            right_panel = getattr(window, "right_panel", None) if window else None
            update_visibility = getattr(right_panel, "update_visibility", None) if right_panel is not None else None
            if callable(update_visibility):
                update_visibility()
                return
            updater = getattr(window, "_update_right_panel_visibility", None) if window else None
            if callable(updater):
                updater()


class DualPaneLibraryScaffold(PanelScaffold):
    """Shared shell for left-navigation + right-workspace library pages."""

    def __init__(
        self,
        parent: QtWidgets.QWidget | None = None,
        *,
        title: str,
        description: str,
    ) -> None:
        super().__init__(parent, title=title, description=description)
        self._splitter = QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal)
        self._splitter.setObjectName("LibraryDualPaneSplitter")
        self._splitter.setChildrenCollapsible(False)
        self._splitter.setHandleWidth(12)
        self._splitter_added = False
        self.left_section_card: SectionCard | None = None
        self.right_section_card: SectionCard | None = None

        self._workbench_shell = QtWidgets.QFrame(self)
        self._workbench_shell.setObjectName("LibraryWorkbenchShell")
        shell_layout = QtWidgets.QVBoxLayout(self._workbench_shell)
        shell_layout.setContentsMargins(10, 10, 10, 10)
        shell_layout.setSpacing(0)
        shell_layout.addWidget(self._splitter)
        self.body_layout.addWidget(self._workbench_shell, 1)
        self._splitter_added = True

    def build_dual_pane(
        self,
        left_widget: QtWidgets.QWidget,
        right_widget: QtWidgets.QWidget,
        *,
        left_title: str,
        left_description: str,
        right_title: str,
        right_description: str,
        left_stretch: int = 0,
        right_stretch: int = 1,
    ) -> tuple[SectionCard, SectionCard]:
        left_section = SectionCard(left_title, left_description)
        left_section.setProperty("paneRole", "navigation")
        left_section.add_content_widget(left_widget, stretch=left_stretch)
        self._splitter.addWidget(left_section)

        right_section = SectionCard(right_title, right_description)
        right_section.setProperty("paneRole", "workspace")
        right_section.add_content_widget(right_widget, stretch=right_stretch)
        self._splitter.addWidget(right_section)

        left_widget.setProperty("paneRole", "navigation")
        right_widget.setProperty("paneRole", "workspace")

        self.left_section_card = left_section
        self.right_section_card = right_section

        self._splitter.setStretchFactor(0, left_stretch if left_stretch else 0)
        self._splitter.setStretchFactor(1, right_stretch if right_stretch else 1)
        return left_section, right_section
