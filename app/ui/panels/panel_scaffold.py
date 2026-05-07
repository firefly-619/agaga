"""
Shared panel scaffolding.

Provides:
- `PanelScaffold`: a unified right-side or page-level shell
- `SectionCard`: a unified titled content card
"""

from __future__ import annotations

from PyQt6 import QtCore, QtWidgets

from app.app_info import APP_BRAND_SUBTITLE
from app.ui.foundation import fonts as ui_fonts
from app.ui.foundation.style_mixins import StyleMixin
from app.ui.foundation.theme_manager import Colors, Sizes, ThemeManager


class PanelScaffold(QtWidgets.QWidget, StyleMixin):
    """Shared scaffold used by pages and right-side panels."""

    def __init__(self, parent: QtWidgets.QWidget | None = None, *, title: str = "", description: str = "") -> None:
        super().__init__(parent)
        self.setObjectName("PanelScaffold")

        self._title_text = title
        self._description_text = description
        self._eyebrow_text = APP_BRAND_SUBTITLE
        self._summary_text = ""
        self._header_icon_name = "brand-starwork"

        self._build_layout()
        self.apply_widget_style()
        self.set_header_icon(self._header_icon_name)
        self.set_eyebrow(self._eyebrow_text)
        self.set_title(title)
        self.set_description(description)
        self.set_summary_text("")

    def _build_layout(self) -> None:
        self.main_layout = QtWidgets.QVBoxLayout(self)
        self.main_layout.setContentsMargins(
            Sizes.SPACING_LARGE, Sizes.SPACING_LARGE, Sizes.SPACING_LARGE, Sizes.SPACING_LARGE
        )
        self.main_layout.setSpacing(Sizes.SPACING_LARGE)

        self._header_frame = QtWidgets.QFrame()
        self._header_frame.setObjectName("PanelScaffoldHeader")
        header_layout = QtWidgets.QHBoxLayout(self._header_frame)
        header_layout.setContentsMargins(
            Sizes.PADDING_XLARGE,
            Sizes.PADDING_XLARGE,
            Sizes.PADDING_XLARGE,
            Sizes.PADDING_XLARGE,
        )
        header_layout.setSpacing(Sizes.SPACING_LARGE)

        self.icon_frame = QtWidgets.QFrame(self._header_frame)
        self.icon_frame.setObjectName("PanelScaffoldIconFrame")
        icon_layout = QtWidgets.QVBoxLayout(self.icon_frame)
        icon_layout.setContentsMargins(0, 0, 0, 0)
        icon_layout.setSpacing(0)
        icon_layout.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)

        self.icon_label = QtWidgets.QLabel(self.icon_frame)
        self.icon_label.setObjectName("PanelScaffoldIcon")
        self.icon_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        icon_layout.addWidget(self.icon_label)
        header_layout.addWidget(self.icon_frame, 0, QtCore.Qt.AlignmentFlag.AlignTop)

        header_content = QtWidgets.QVBoxLayout()
        header_content.setContentsMargins(0, 0, 0, 0)
        header_content.setSpacing(Sizes.SPACING_SMALL)

        header_row = QtWidgets.QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.setSpacing(Sizes.SPACING_LARGE)

        self.text_column_frame = QtWidgets.QFrame(self._header_frame)
        self.text_column_frame.setObjectName("PanelScaffoldTextColumn")
        text_column = QtWidgets.QVBoxLayout(self.text_column_frame)
        text_column.setContentsMargins(0, 0, 0, 0)
        text_column.setSpacing(4)

        self.eyebrow_label = QtWidgets.QLabel()
        self.eyebrow_label.setObjectName("PanelScaffoldEyebrow")
        self.eyebrow_label.setFont(ui_fonts.ui_font(Sizes.FONT_TINY, bold=True))
        text_column.addWidget(self.eyebrow_label)

        self.title_label = QtWidgets.QLabel()
        self.title_label.setObjectName("PanelScaffoldTitle")
        self.title_label.setFont(ui_fonts.display_font(Sizes.FONT_TITLE, bold=True))
        text_column.addWidget(self.title_label)

        self.description_label = QtWidgets.QLabel()
        self.description_label.setObjectName("PanelScaffoldDescription")
        self.description_label.setWordWrap(True)
        self.description_label.setFont(ui_fonts.ui_font(Sizes.FONT_NORMAL))
        text_column.addWidget(self.description_label)

        self.summary_frame = QtWidgets.QFrame(self.text_column_frame)
        self.summary_frame.setObjectName("PanelScaffoldSummaryFrame")
        self.summary_frame.setVisible(False)
        summary_layout = QtWidgets.QHBoxLayout(self.summary_frame)
        summary_layout.setContentsMargins(0, 0, 0, 0)
        summary_layout.setSpacing(0)

        self.summary_label = QtWidgets.QLabel()
        self.summary_label.setObjectName("PanelScaffoldSummary")
        self.summary_label.setWordWrap(True)
        self.summary_label.setFont(ui_fonts.ui_font(Sizes.FONT_SMALL, bold=True))
        summary_layout.addWidget(self.summary_label)
        text_column.addWidget(self.summary_frame)

        header_row.addWidget(self.text_column_frame, 1)

        self.actions_frame = QtWidgets.QFrame(self._header_frame)
        self.actions_frame.setObjectName("PanelScaffoldActionsFrame")
        self.actions_frame.setVisible(False)
        self.actions_layout = QtWidgets.QHBoxLayout(self.actions_frame)
        self.actions_layout.setContentsMargins(0, 0, 0, 0)
        self.actions_layout.setSpacing(Sizes.SPACING_SMALL)
        self.actions_layout.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop | QtCore.Qt.AlignmentFlag.AlignRight)
        header_row.addWidget(self.actions_frame, 0, QtCore.Qt.AlignmentFlag.AlignTop)

        header_content.addLayout(header_row)

        divider = QtWidgets.QFrame()
        divider.setObjectName("PanelScaffoldDivider")
        divider.setFrameShape(QtWidgets.QFrame.Shape.HLine)
        divider.setFrameShadow(QtWidgets.QFrame.Shadow.Plain)
        divider.setFixedHeight(1)
        header_content.addWidget(divider)

        header_layout.addLayout(header_content, 1)
        self.main_layout.addWidget(self._header_frame)

        self.status_container = QtWidgets.QFrame()
        self.status_container.setObjectName("PanelScaffoldActionSurface")
        self.status_container.setVisible(False)
        self.status_layout = QtWidgets.QHBoxLayout(self.status_container)
        self.status_layout.setContentsMargins(
            Sizes.PADDING_LARGE,
            Sizes.PADDING_MEDIUM,
            Sizes.PADDING_LARGE,
            Sizes.PADDING_MEDIUM,
        )
        self.status_layout.setSpacing(Sizes.SPACING_MEDIUM)
        self.main_layout.addWidget(self.status_container)

        self.body_container = QtWidgets.QWidget()
        self.body_container.setObjectName("PanelScaffoldBody")
        self.body_layout = QtWidgets.QVBoxLayout(self.body_container)
        self.body_layout.setContentsMargins(0, 0, 0, 0)
        self.body_layout.setSpacing(Sizes.SPACING_LARGE)
        self.main_layout.addWidget(self.body_container, 1)

    def set_header_icon(self, icon_name: str) -> None:
        self._header_icon_name = str(icon_name or "").strip() or "brand-starwork"
        icon_pixmap = ThemeManager.asset_pixmap(self._header_icon_name, width=34, height=34)
        if icon_pixmap.isNull():
            self.icon_label.clear()
            return
        self.icon_label.setPixmap(icon_pixmap)

    def set_eyebrow(self, text: str) -> None:
        self._eyebrow_text = text
        self.eyebrow_label.setVisible(bool(text))
        self.eyebrow_label.setText(text)

    def set_title(self, title: str) -> None:
        self._title_text = title
        self.title_label.setText(title)

    def set_description(self, description: str) -> None:
        self._description_text = description
        self.description_label.setVisible(bool(description))
        self.description_label.setText(description)

    def set_summary_text(self, text: str) -> None:
        self._summary_text = text
        self.summary_label.setText(text)
        self.summary_frame.setVisible(bool(text))
        self.summary_label.setVisible(bool(text))

    def add_action_widget(self, widget: QtWidgets.QWidget) -> None:
        self.actions_frame.setVisible(True)
        self.actions_layout.addWidget(self._wrap_action_widget(widget))

    def set_status_widget(self, widget: QtWidgets.QWidget | None) -> None:
        self._clear_layout(self.status_layout)
        if widget is None:
            self.status_container.setVisible(False)
            return
        self.status_layout.addWidget(widget)
        self.status_container.setVisible(True)

    def create_status_badge(
        self,
        object_name: str,
        text: str,
        *,
        background_color: str = Colors.INFO_BG,
        text_color: str = Colors.TEXT_PRIMARY,
    ) -> "StatusBadge":
        badge = StatusBadge(text, object_name=object_name)
        badge.apply_palette(background_color, text_color)
        self.set_status_widget(badge)
        return badge

    def build_status_badge(self, object_name: str, default_text: str = "未选中") -> "StatusBadge":
        badge = StatusBadge(default_text, object_name=object_name)
        badge.apply_palette(Colors.INFO_BG, Colors.TEXT_PRIMARY)
        return badge

    def update_status_badge_style(
        self,
        badge: "StatusBadge",
        background_color: str,
        text_color: str,
    ) -> None:
        badge.apply_palette(background_color, text_color)

    @staticmethod
    def _clear_layout(layout: QtWidgets.QLayout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().setParent(None)
            if item.layout():
                PanelScaffold._clear_layout(item.layout())

    def _wrap_action_widget(self, widget: QtWidgets.QWidget) -> QtWidgets.QWidget:
        if not isinstance(widget, QtWidgets.QLineEdit):
            return widget

        if widget.parent() is not None and widget.parent().objectName() == "PanelSearchDeck":
            return widget.parent()

        deck = QtWidgets.QFrame(self.actions_frame)
        deck.setObjectName("PanelSearchDeck")

        deck_layout = QtWidgets.QVBoxLayout(deck)
        deck_layout.setContentsMargins(14, 12, 14, 12)
        deck_layout.setSpacing(6)

        heading_row = QtWidgets.QHBoxLayout()
        heading_row.setContentsMargins(0, 0, 0, 0)
        heading_row.setSpacing(8)

        icon_label = QtWidgets.QLabel(deck)
        icon_label.setObjectName("PanelSearchDeckIcon")
        icon_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        search_pixmap = ThemeManager.asset_pixmap("search-orbit", width=16, height=16)
        if not search_pixmap.isNull():
            icon_label.setPixmap(search_pixmap)
        else:
            icon_label.setText("S")
        heading_row.addWidget(icon_label, 0, QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter)

        title_label = QtWidgets.QLabel("SEARCH", deck)
        title_label.setObjectName("PanelSearchDeckLabel")
        title_label.setFont(ui_fonts.ui_font(Sizes.FONT_TINY, bold=True))
        heading_row.addWidget(title_label, 0, QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter)
        heading_row.addStretch(1)
        deck_layout.addLayout(heading_row)

        widget.setParent(deck)
        deck_layout.addWidget(widget)
        return deck


class SectionCard(QtWidgets.QFrame):
    """Unified titled content card."""

    def __init__(
        self,
        title: str = "",
        description: str = "",
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("SectionCard")

        self._title_label: QtWidgets.QLabel | None = None
        self._description_label: QtWidgets.QLabel | None = None

        self.main_layout = QtWidgets.QVBoxLayout(self)
        self.main_layout.setContentsMargins(
            Sizes.PADDING_LARGE, Sizes.PADDING_LARGE, Sizes.PADDING_LARGE, Sizes.PADDING_LARGE
        )
        self.main_layout.setSpacing(Sizes.SPACING_MEDIUM)

        self.accent_bar = QtWidgets.QFrame(self)
        self.accent_bar.setObjectName("SectionCardAccent")
        self.accent_bar.setFixedHeight(4)
        self.main_layout.addWidget(self.accent_bar)

        self.header_frame = QtWidgets.QFrame(self)
        self.header_frame.setObjectName("SectionCardHeader")
        self.header_layout = QtWidgets.QVBoxLayout(self.header_frame)
        self.header_layout.setContentsMargins(0, 0, 0, 0)
        self.header_layout.setSpacing(2)
        self.main_layout.addWidget(self.header_frame)

        self.content_frame = QtWidgets.QFrame(self)
        self.content_frame.setObjectName("SectionCardContent")
        self.content_layout = QtWidgets.QVBoxLayout(self.content_frame)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(Sizes.SPACING_MEDIUM)
        self.main_layout.addWidget(self.content_frame, 1)

        self.set_title(title)
        self.set_description(description)

    def add_content_widget(self, widget: QtWidgets.QWidget, *, stretch: int = 0) -> None:
        self.content_layout.addWidget(widget, stretch)

    def add_spacer(self) -> None:
        self.content_layout.addStretch(1)

    def set_content_margins(self, left: int, top: int, right: int, bottom: int) -> None:
        self.content_layout.setContentsMargins(left, top, right, bottom)

    def set_title(self, title: str) -> None:
        if self._title_label is None:
            self._title_label = QtWidgets.QLabel(self.header_frame)
            self._title_label.setObjectName("SectionCardTitle")
            self._title_label.setFont(ui_fonts.display_font(Sizes.FONT_LARGE, bold=True))
            self.header_layout.addWidget(self._title_label)
        self._title_label.setVisible(bool(title))
        self._title_label.setText(title)

    def set_description(self, description: str) -> None:
        if self._description_label is None:
            self._description_label = QtWidgets.QLabel(self.header_frame)
            self._description_label.setObjectName("SectionCardDescription")
            self._description_label.setWordWrap(True)
            self._description_label.setFont(ui_fonts.ui_font(Sizes.FONT_SMALL))
            self.header_layout.addWidget(self._description_label)
        self._description_label.setVisible(bool(description))
        self._description_label.setText(description)


class StatusBadge(QtWidgets.QLabel):
    """Standard badge component with unified palette handling."""

    def __init__(self, text: str, *, object_name: str) -> None:
        super().__init__(text)
        self.setObjectName(object_name)
        self.setAlignment(QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter)

    def apply_palette(self, background_color: str, text_color: str) -> None:
        self.setStyleSheet(
            ThemeManager.status_badge_style(
                object_name=self.objectName(),
                background_color=background_color,
                text_color=text_color,
            )
        )


def build_scrollable_column(
    parent: QtWidgets.QWidget,
    *,
    spacing: int = Sizes.SPACING_SMALL,
    margins: tuple[int, int, int, int] = (0, 0, 0, 0),
    alignment: QtCore.Qt.AlignmentFlag = QtCore.Qt.AlignmentFlag.AlignTop,
    add_trailing_stretch: bool = True,
) -> tuple[QtWidgets.QScrollArea, QtWidgets.QWidget, QtWidgets.QVBoxLayout]:
    scroll_area = QtWidgets.QScrollArea(parent)
    scroll_area.setWidgetResizable(True)
    scroll_area.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
    scroll_area.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    scroll_area.setAlignment(alignment)

    content_widget = QtWidgets.QWidget(scroll_area)
    content_layout = QtWidgets.QVBoxLayout(content_widget)
    content_layout.setContentsMargins(*margins)
    content_layout.setSpacing(spacing)

    if add_trailing_stretch:
        content_layout.addStretch(1)

    scroll_area.setWidget(content_widget)
    return scroll_area, content_widget, content_layout
