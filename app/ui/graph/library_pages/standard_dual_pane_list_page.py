"""Standard dual-pane library page helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from PyQt6 import QtCore, QtWidgets

from app.ui.foundation.theme_manager import Sizes
from app.ui.graph.library_pages.library_scaffold import DualPaneLibraryScaffold


@dataclass(frozen=True)
class StandardDualPaneListWidgets:
    search_edit: QtWidgets.QLineEdit
    toolbar_widget: QtWidgets.QWidget
    category_tree: QtWidgets.QTreeWidget
    list_widget: QtWidgets.QListWidget
    right_container: QtWidgets.QWidget


class StandardDualPaneListPage(DualPaneLibraryScaffold):
    """Build a shared search + action bar + left tree + right list page shell."""

    def build_standard_dual_pane_list_ui(
        self,
        *,
        search_placeholder: str,
        toolbar_buttons: list[QtWidgets.QAbstractButton],
        left_header_label: str,
        left_title: str,
        left_description: str,
        right_title: str,
        right_description: str,
        list_object_name: Optional[str] = None,
        tree_indentation: Optional[int] = None,
        wrap_right_list: bool = True,
    ) -> StandardDualPaneListWidgets:
        search_edit = QtWidgets.QLineEdit(self)
        search_edit.setObjectName("librarySearchInput")
        search_edit.setPlaceholderText(search_placeholder)
        search_edit.setMinimumHeight(Sizes.INPUT_HEIGHT + 2)
        search_edit.setMinimumWidth(300)
        search_edit.setClearButtonEnabled(True)
        self.add_action_widget(search_edit)

        toolbar_widget = QtWidgets.QWidget(self)
        toolbar_widget.setObjectName("libraryToolbarSurface")
        toolbar_widget.setProperty("deckRole", "commands")
        toolbar_layout = QtWidgets.QHBoxLayout(toolbar_widget)
        toolbar_layout.setContentsMargins(0, 0, 0, 0)
        self.init_toolbar(toolbar_layout)
        for button in toolbar_buttons:
            button.setMinimumHeight(Sizes.BUTTON_HEIGHT + 2)
        self.setup_toolbar_with_search(toolbar_layout, toolbar_buttons, None)
        self.set_status_widget(toolbar_widget)

        category_tree = QtWidgets.QTreeWidget(self)
        category_tree.setHeaderLabel(left_header_label)
        category_tree.setObjectName("leftPanel")
        category_tree.setProperty("surfaceRole", "nav")
        category_tree.setMinimumWidth(Sizes.LEFT_PANEL_WIDTH)
        if tree_indentation is not None:
            category_tree.setIndentation(tree_indentation)

        list_widget = QtWidgets.QListWidget(self)
        list_widget.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.SingleSelection)
        list_widget.setProperty("surfaceRole", "results")
        if list_object_name:
            list_widget.setObjectName(list_object_name)
        else:
            list_widget.setObjectName("libraryResultsList")

        if wrap_right_list:
            right_container = QtWidgets.QWidget(self)
            right_container.setObjectName("libraryResultsContainer")
            right_container.setProperty("surfaceRole", "resultsDeck")
            right_layout = QtWidgets.QVBoxLayout(right_container)
            right_layout.setContentsMargins(0, 0, 0, 0)
            right_layout.setSpacing(0)
            right_layout.addWidget(list_widget)
            right_widget: QtWidgets.QWidget = right_container
        else:
            right_container = list_widget
            right_widget = list_widget

        self.build_dual_pane(
            category_tree,
            right_widget,
            left_title=left_title,
            left_description=left_description,
            right_title=right_title,
            right_description=right_description,
        )
        self._splitter.setSizes([Sizes.LEFT_PANEL_WIDTH + 20, 1000])

        return StandardDualPaneListWidgets(
            search_edit=search_edit,
            toolbar_widget=toolbar_widget,
            category_tree=category_tree,
            list_widget=list_widget,
            right_container=right_container,
        )
