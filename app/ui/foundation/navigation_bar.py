"""Left navigation bar."""

from __future__ import annotations

from PyQt6 import QtCore, QtGui, QtWidgets

from app.app_info import APP_BRAND_SUBTITLE, APP_DISPLAY_NAME
from app.ui.foundation import fonts as ui_fonts
from app.ui.foundation.theme_manager import Sizes, ThemeManager


_NAV_ICON_MAP = {
    "packages": "nav-packages",
    "template": "nav-template",
    "placement": "nav-placement",
    "combat": "nav-combat",
    "management": "nav-management",
    "composite": "nav-composite",
    "graph_library": "nav-graph-library",
    "validation": "nav-validation",
    "todo": "nav-todo",
    "ui_preview": "nav-ui-preview",
    "ui_workbench": "nav-ui-workbench",
    "collage_preview": "nav-collage-preview",
    "local_graph_sim": "nav-local-sim",
    "effect_preview": "nav-effect-preview",
}


class NavigationButton(QtWidgets.QToolButton):
    """Navigation button displayed as a compact rail tile."""

    def __init__(self, icon_name: str, label: str, mode: str, parent: QtWidgets.QWidget | None = None):
        super().__init__(parent)
        self.mode = mode
        self.setObjectName("navigationButton")
        self.setProperty("navMode", mode)
        self.setCheckable(True)
        self.setCursor(QtGui.QCursor(QtCore.Qt.CursorShape.PointingHandCursor))
        self.setToolButtonStyle(QtCore.Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.setText(label)
        self.setToolTip(label)
        self.setFixedSize(158, 54)
        self.setIconSize(QtCore.QSize(Sizes.ICON_NORMAL, Sizes.ICON_NORMAL))

        icon = ThemeManager.asset_icon(icon_name)
        if not icon.isNull():
            self.setIcon(icon)

        font = ui_fonts.ui_font(Sizes.FONT_SMALL, bold=True)
        self.setFont(font)
        self.setStyleSheet(ThemeManager.navigation_button_style())


class NavigationBar(QtWidgets.QWidget):
    """Vertical navigation bar."""

    mode_changed = QtCore.pyqtSignal(str)

    def __init__(self, parent: QtWidgets.QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("navigationBar")
        self.setFixedWidth(204)
        self.extension_buttons: dict[str, QtWidgets.QAbstractButton] = {}
        self._main_button_column: QtWidgets.QVBoxLayout | None = None
        self._extension_button_column: QtWidgets.QVBoxLayout | None = None
        self._extension_label: QtWidgets.QLabel | None = None
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(16, 20, 16, 20)
        layout.setSpacing(16)

        brand_card = QtWidgets.QFrame(self)
        brand_card.setObjectName("navigationBrandCard")
        brand_card.setProperty("brandLevel", "primary")
        brand_card.setToolTip(f"{APP_DISPLAY_NAME}\n{APP_BRAND_SUBTITLE}")
        brand_layout = QtWidgets.QVBoxLayout(brand_card)
        brand_layout.setContentsMargins(16, 18, 16, 16)
        brand_layout.setSpacing(10)

        brand_icon = QtWidgets.QLabel(brand_card)
        brand_icon.setObjectName("navigationBrandIcon")
        brand_icon.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        brand_pixmap = ThemeManager.asset_pixmap("brand-starwork", width=40, height=40)
        if not brand_pixmap.isNull():
            brand_icon.setPixmap(brand_pixmap)
        brand_layout.addWidget(brand_icon, 0, QtCore.Qt.AlignmentFlag.AlignLeft)

        brand_title = QtWidgets.QLabel(APP_DISPLAY_NAME, brand_card)
        brand_title.setObjectName("navigationBrandTitle")
        brand_title.setAlignment(QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter)
        brand_title.setFont(ui_fonts.display_font(Sizes.FONT_TITLE, bold=True))
        brand_title.setWordWrap(True)
        brand_layout.addWidget(brand_title)

        brand_subtitle = QtWidgets.QLabel(APP_BRAND_SUBTITLE, brand_card)
        brand_subtitle.setObjectName("navigationBrandSubtitle")
        brand_subtitle.setAlignment(QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter)
        brand_subtitle.setFont(ui_fonts.ui_font(Sizes.FONT_TINY, bold=True))
        brand_subtitle.setWordWrap(True)
        brand_layout.addWidget(brand_subtitle)

        self.brand_card = brand_card
        self.brand_title_label = brand_title
        self.brand_subtitle_label = brand_subtitle
        layout.addWidget(brand_card)

        self.button_group = QtWidgets.QButtonGroup(self)
        self.button_group.setExclusive(True)

        button_scroll = QtWidgets.QScrollArea(self)
        button_scroll.setObjectName("navigationButtonScrollArea")
        button_scroll.setWidgetResizable(True)
        button_scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        button_scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        button_scroll.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        button_scroll_content = QtWidgets.QWidget(button_scroll)
        button_scroll_content.setObjectName("navigationButtonScrollContent")
        button_scroll.setWidget(button_scroll_content)

        button_column = QtWidgets.QVBoxLayout(button_scroll_content)
        button_column.setContentsMargins(0, 0, 0, 0)
        button_column.setSpacing(8)

        self._main_button_column = QtWidgets.QVBoxLayout()
        self._main_button_column.setContentsMargins(0, 0, 0, 0)
        self._main_button_column.setSpacing(8)
        button_column.addLayout(self._main_button_column)

        extension_label = QtWidgets.QLabel("扩展工具", button_scroll_content)
        extension_label.setObjectName("navigationUtilityLabel")
        extension_label.setVisible(False)
        button_column.addWidget(extension_label)
        self._extension_label = extension_label

        self._extension_button_column = QtWidgets.QVBoxLayout()
        self._extension_button_column.setContentsMargins(0, 0, 0, 0)
        self._extension_button_column.setSpacing(8)
        button_column.addLayout(self._extension_button_column)
        button_column.addStretch(1)

        layout.addWidget(button_scroll, 1)

        nav_items: list[tuple[str, str]] = [
            ("packages", "项目存档"),
            ("template", "元件库"),
            ("placement", "实体摆放"),
            ("combat", "战斗预设"),
            ("management", "管理配置"),
            ("composite", "复合节点"),
            ("graph_library", "节点图库"),
            ("validation", "校验中心"),
            ("todo", "任务清单"),
        ]

        self.buttons: dict[str, NavigationButton] = {}
        for mode, label in nav_items:
            icon_name = _NAV_ICON_MAP.get(mode, "brand-starwork")
            button = NavigationButton(icon_name, label, mode, self)
            self.buttons[mode] = button
            self.button_group.addButton(button)
            if self._main_button_column is None:
                raise RuntimeError("main navigation button column is not initialized")
            self._main_button_column.addWidget(button)
            button.clicked.connect(lambda checked, m=mode: self._on_button_clicked(m))

        if "template" in self.buttons:
            self.buttons["template"].setChecked(True)

    def _on_button_clicked(self, mode: str) -> None:
        self.mode_changed.emit(mode)

    def set_current_mode(self, mode: str) -> None:
        if mode in self.buttons:
            self.buttons[mode].setChecked(True)

    def ensure_extension_button(
        self,
        *,
        key: str,
        icon_text: str,
        label: str,
        on_click,
        tooltip: str = "",
    ) -> QtWidgets.QAbstractButton:
        key_text = str(key or "").strip()
        if key_text == "":
            raise ValueError("extension button key cannot be empty")

        existing = self.extension_buttons.get(key_text)
        if existing is not None:
            return existing

        icon_name = _NAV_ICON_MAP.get(key_text, "brand-starwork")
        button = NavigationButton(icon_name, str(label or icon_text or key_text), key_text, self)
        button.setCheckable(False)
        button.setProperty("navKind", "extension")
        if str(tooltip or "").strip():
            button.setToolTip(str(tooltip))

        def _invoke(_checked: bool = False) -> None:
            on_click()

        button.clicked.connect(_invoke)

        if self._extension_button_column is None:
            raise RuntimeError("extension navigation button column is not initialized")
        if self._extension_label is not None:
            self._extension_label.setVisible(True)
        self._extension_button_column.addWidget(button)

        self.extension_buttons[key_text] = button
        return button
