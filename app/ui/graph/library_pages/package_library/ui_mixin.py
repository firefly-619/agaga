from __future__ import annotations

from typing import Callable

from PyQt6 import QtCore, QtWidgets

from app.ui.foundation import fonts as ui_fonts
from app.ui.foundation.theme_manager import Sizes
from app.ui.foundation.toolbar_utils import apply_standard_toolbar


class PackageLibraryUiMixin:
    """UI wiring for the package library page."""

    def _setup_ui(self) -> None:
        if hasattr(self, "set_eyebrow"):
            self.set_eyebrow("项目档案馆")
        if hasattr(self, "set_summary_text"):
            self.set_summary_text("汇总项目存档、共享资源视图与各类资源内容，作为千星奇域工坊的项目入口。")

        self.search_edit = QtWidgets.QLineEdit(self)
        self.search_edit.setObjectName("librarySearchInput")
        self.search_edit.setPlaceholderText("搜索项目存档...")
        self.search_edit.setMinimumHeight(Sizes.INPUT_HEIGHT + 2)
        self.search_edit.setMinimumWidth(240)
        self.search_edit.setClearButtonEnabled(True)
        self.add_action_widget(self.search_edit)
        self.connect_search(self.search_edit, self._filter_packages, placeholder="搜索项目存档...")

        toolbar_widget = QtWidgets.QWidget()
        toolbar_widget.setObjectName("libraryToolbarSurface")
        toolbar_layout = QtWidgets.QHBoxLayout(toolbar_widget)
        toolbar_layout.setContentsMargins(0, 0, 0, 0)
        toolbar_layout.setSpacing(Sizes.SPACING_MEDIUM)
        apply_standard_toolbar(toolbar_layout)

        extension_toolbar_widget = QtWidgets.QWidget(toolbar_widget)
        extension_toolbar_layout = QtWidgets.QHBoxLayout(extension_toolbar_widget)
        extension_toolbar_layout.setContentsMargins(0, 0, 0, 0)
        extension_toolbar_layout.setSpacing(Sizes.SPACING_MEDIUM)
        self._extension_toolbar_layout = extension_toolbar_layout
        self._extension_toolbar_widget_host = extension_toolbar_widget
        toolbar_layout.addWidget(extension_toolbar_widget)

        self.rename_btn = QtWidgets.QPushButton("重命名")
        self.rename_btn.setToolTip("项目显示名以目录名为真源，谨慎使用。")
        self.rename_btn.setProperty("kind", "secondary")
        self.open_btn = QtWidgets.QPushButton("切换为当前")
        self.open_btn.setProperty("kind", "primary")
        self.clone_btn = QtWidgets.QPushButton("复制")
        self.clone_btn.setProperty("kind", "secondary")
        self.delete_btn = QtWidgets.QPushButton("删除")
        self.delete_btn.setProperty("kind", "danger")
        self.refresh_btn = QtWidgets.QPushButton("刷新")
        self.refresh_btn.setProperty("kind", "secondary")

        self.rename_btn.clicked.connect(self._on_rename)
        self.open_btn.clicked.connect(self._on_open_clicked)
        self.clone_btn.clicked.connect(self._on_clone)
        self.delete_btn.clicked.connect(self._on_delete)
        self.refresh_btn.clicked.connect(self.refresh)

        for button in (
            self.rename_btn,
            self.open_btn,
            self.clone_btn,
            self.delete_btn,
            self.refresh_btn,
        ):
            button.setMinimumHeight(Sizes.BUTTON_HEIGHT + 2)
            toolbar_layout.addWidget(button)

        toolbar_layout.addStretch(1)
        self.set_status_widget(toolbar_widget)

        self.package_list = QtWidgets.QListWidget()
        self.package_list.setObjectName("leftPanel")
        self.package_list.setProperty("surfaceRole", "nav")
        self.package_list.setMinimumWidth(Sizes.LEFT_PANEL_WIDTH)
        self.package_list.itemSelectionChanged.connect(self._on_package_selected)
        self.package_list.itemDoubleClicked.connect(self._on_package_item_double_clicked)
        self.package_list.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.SingleSelection)

        right_container = QtWidgets.QWidget(self)
        right_container.setObjectName("libraryResultsContainer")
        right_layout = QtWidgets.QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(Sizes.SPACING_SMALL)

        self.header_label = QtWidgets.QLabel("")
        self.header_label.setObjectName("packageLibraryHeaderLabel")
        self.header_label.setFont(ui_fonts.display_font(Sizes.FONT_LARGE, bold=True))
        right_layout.addWidget(self.header_label)

        self.detail_tree = QtWidgets.QTreeWidget()
        self.detail_tree.setObjectName("packageLibraryDetailTree")
        self.detail_tree.setHeaderLabels(["类别", "标识/名称", "GUID", "挂载节点图"])
        self.detail_tree.setColumnWidth(0, 220)
        self.detail_tree.setColumnWidth(1, 220)
        self.detail_tree.setColumnWidth(2, 200)
        self.detail_tree.setColumnWidth(3, 260)
        self.detail_tree.itemClicked.connect(self._on_detail_item_activated)
        self.detail_tree.itemDoubleClicked.connect(self._on_detail_item_double_clicked)
        self.detail_tree.itemExpanded.connect(self._on_detail_tree_item_expanded)
        right_layout.addWidget(self.detail_tree, 1)

        self.build_dual_pane(
            self.package_list,
            right_container,
            left_title="项目存档列表",
            left_description="选择项目存档或共享视图。",
            right_title="项目内容详情",
            right_description="查看组件、实体、节点图、战斗预设与管理配置。",
        )
        self._splitter.setSizes([Sizes.LEFT_PANEL_WIDTH + 20, 1000])

    def _on_open_clicked(self) -> None:
        package_id = str(self._current_package_id or "").strip()
        if not package_id:
            return
        self.package_load_requested.emit(package_id)

    def _on_package_item_double_clicked(self, item: QtWidgets.QListWidgetItem) -> None:
        if item is None:
            return
        package_id = item.data(QtCore.Qt.ItemDataRole.UserRole)
        if not isinstance(package_id, str) or not package_id:
            return
        self.package_load_requested.emit(package_id)

    def ensure_extension_toolbar_button(
        self,
        key: str,
        text: str,
        *,
        tooltip: str = "",
        on_clicked: Callable[[], None] | None = None,
        enabled: bool = True,
    ) -> QtWidgets.QPushButton:
        normalized_key = str(key or "").strip()
        if not normalized_key:
            raise ValueError("extension toolbar button key cannot be empty")

        existing = self._extension_toolbar_buttons.get(normalized_key)
        if existing is not None:
            if not isinstance(existing, QtWidgets.QPushButton):
                raise TypeError(
                    f"extension toolbar key already exists but is not QPushButton: {normalized_key!r}"
                )
            existing.setText(str(text))
            if tooltip:
                existing.setToolTip(str(tooltip))
            existing.setEnabled(bool(enabled))
            return existing

        if self._extension_toolbar_layout is None:
            raise RuntimeError("extension toolbar layout is not initialized")

        button = QtWidgets.QPushButton(str(text))
        button.setProperty("kind", "secondary")
        button.setMinimumHeight(Sizes.BUTTON_HEIGHT + 2)
        if tooltip:
            button.setToolTip(str(tooltip))
        button.setEnabled(bool(enabled))
        if on_clicked is not None:
            button.clicked.connect(on_clicked)
        self._extension_toolbar_layout.addWidget(button)
        self._extension_toolbar_buttons[normalized_key] = button
        return button

    def ensure_extension_toolbar_widget(
        self,
        key: str,
        create_widget: Callable[[QtWidgets.QWidget], QtWidgets.QWidget],
        *,
        visible: bool = True,
    ) -> QtWidgets.QWidget:
        normalized_key = str(key or "").strip()
        if not normalized_key:
            raise ValueError("extension toolbar widget key cannot be empty")
        if normalized_key in self._extension_toolbar_buttons:
            raise RuntimeError(f"extension toolbar key is already used by a button: {normalized_key!r}")

        existing = self._extension_toolbar_widgets.get(normalized_key)
        if existing is not None:
            existing.setVisible(bool(visible))
            return existing

        if self._extension_toolbar_layout is None:
            raise RuntimeError("extension toolbar layout is not initialized")
        if self._extension_toolbar_widget_host is None:
            raise RuntimeError("extension toolbar host is not initialized")

        widget = create_widget(self._extension_toolbar_widget_host)
        if not isinstance(widget, QtWidgets.QWidget):
            raise TypeError(
                f"create_widget must return QWidget for key={normalized_key!r}, got={type(widget).__name__}"
            )
        widget.setVisible(bool(visible))
        self._extension_toolbar_layout.addWidget(widget)
        self._extension_toolbar_widgets[normalized_key] = widget
        return widget
