from __future__ import annotations

from typing import Callable

from PyQt6 import QtCore, QtWidgets
from PyQt6.QtCore import Qt

from app.app_info import APP_BRAND_SUBTITLE
from app.ui.foundation.theme_manager import Sizes, ThemeManager


class GraphLoadingOverlay(QtWidgets.QWidget):
    """GraphView loading overlay."""

    def __init__(self, view: QtWidgets.QWidget):
        super().__init__(view)
        self._view = view
        self._cancel_handler: Callable[[], None] | None = None

        self.setObjectName("graphLoadingOverlay")
        self.setVisible(False)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._backdrop = QtWidgets.QFrame(self)
        self._backdrop.setObjectName("graphLoadingBackdrop")
        backdrop_layout = QtWidgets.QVBoxLayout(self._backdrop)
        backdrop_layout.setContentsMargins(0, 0, 0, 0)
        backdrop_layout.setSpacing(0)
        layout.addWidget(self._backdrop, 1)

        self._card = QtWidgets.QFrame(self._backdrop)
        self._card.setObjectName("graphLoadingCard")
        self._card.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        self._card.setMinimumWidth(420)
        self._card.setMaximumWidth(640)
        self._card.setSizePolicy(
            QtWidgets.QSizePolicy.Policy.Preferred,
            QtWidgets.QSizePolicy.Policy.Fixed,
        )
        card_layout = QtWidgets.QVBoxLayout(self._card)
        card_layout.setContentsMargins(18, 16, 18, 16)
        card_layout.setSpacing(12)

        header_row = QtWidgets.QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.setSpacing(12)

        self._icon_frame = QtWidgets.QFrame(self._card)
        self._icon_frame.setObjectName("graphLoadingIconFrame")
        icon_layout = QtWidgets.QVBoxLayout(self._icon_frame)
        icon_layout.setContentsMargins(0, 0, 0, 0)
        icon_layout.setSpacing(0)
        icon_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._icon_label = QtWidgets.QLabel(self._icon_frame)
        self._icon_label.setObjectName("graphLoadingIcon")
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_pixmap = ThemeManager.asset_pixmap("graph-command-compile", width=36, height=36)
        if not icon_pixmap.isNull():
            self._icon_label.setPixmap(icon_pixmap)
        icon_layout.addWidget(self._icon_label)
        header_row.addWidget(self._icon_frame, 0, Qt.AlignmentFlag.AlignTop)

        text_column = QtWidgets.QVBoxLayout()
        text_column.setContentsMargins(0, 0, 0, 0)
        text_column.setSpacing(4)

        self._eyebrow_label = QtWidgets.QLabel(APP_BRAND_SUBTITLE, self._card)
        self._eyebrow_label.setObjectName("graphLoadingEyebrow")
        eyebrow_font = self._eyebrow_label.font()
        eyebrow_font.setPointSize(max(Sizes.FONT_TINY, eyebrow_font.pointSize()))
        eyebrow_font.setBold(True)
        self._eyebrow_label.setFont(eyebrow_font)
        self._eyebrow_label.setTextFormat(Qt.TextFormat.PlainText)
        text_column.addWidget(self._eyebrow_label)

        self._title_label = QtWidgets.QLabel("正在装配节点图", self._card)
        self._title_label.setObjectName("graphLoadingTitle")
        title_font = self._title_label.font()
        title_font.setPointSize(max(Sizes.FONT_LARGE, title_font.pointSize()))
        title_font.setBold(True)
        self._title_label.setFont(title_font)
        self._title_label.setTextFormat(Qt.TextFormat.PlainText)
        self._title_label.setWordWrap(True)
        text_column.addWidget(self._title_label)

        self._meta_label = QtWidgets.QLabel("Graph Command Deck", self._card)
        self._meta_label.setObjectName("graphLoadingMeta")
        self._meta_label.setTextFormat(Qt.TextFormat.PlainText)
        text_column.addWidget(self._meta_label)

        header_row.addLayout(text_column, 1)
        card_layout.addLayout(header_row)

        self._detail_label = QtWidgets.QLabel("", self._card)
        self._detail_label.setObjectName("graphLoadingDetail")
        detail_font = self._detail_label.font()
        detail_font.setPointSize(max(Sizes.FONT_SMALL, detail_font.pointSize()))
        self._detail_label.setFont(detail_font)
        self._detail_label.setTextFormat(Qt.TextFormat.PlainText)
        self._detail_label.setWordWrap(True)
        self._detail_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        card_layout.addWidget(self._detail_label)

        self._progress_bar = QtWidgets.QProgressBar(self._card)
        self._progress_bar.setObjectName("graphLoadingProgress")
        self._progress_bar.setTextVisible(True)
        self._progress_bar.setRange(0, 0)
        self._progress_bar.setValue(0)
        self._progress_bar.setMinimumHeight(max(18, int(Sizes.INPUT_HEIGHT * 0.55)))
        card_layout.addWidget(self._progress_bar)

        self._button_row = QtWidgets.QWidget(self._card)
        button_layout = QtWidgets.QHBoxLayout(self._button_row)
        button_layout.setContentsMargins(0, 0, 0, 0)
        button_layout.setSpacing(8)
        button_layout.addStretch(1)

        self._cancel_button = QtWidgets.QPushButton("取消", self._button_row)
        self._cancel_button.setVisible(False)
        self._cancel_button.clicked.connect(self._on_cancel_clicked)
        button_layout.addWidget(self._cancel_button)
        card_layout.addWidget(self._button_row)

        backdrop_layout.addStretch(1)
        backdrop_layout.addWidget(self._card, 0, Qt.AlignmentFlag.AlignHCenter)
        backdrop_layout.addStretch(1)

        self._apply_styles()
        self.reposition()

    def _apply_styles(self) -> None:
        self.setStyleSheet(
            ThemeManager.button_style()
            + ThemeManager.input_style()
            + ThemeManager.scrollbar_style()
            + ThemeManager.graph_loading_overlay_style()
        )

    def show_loading(
        self,
        *,
        title: str,
        detail: str = "",
        progress_value: int | None = None,
        progress_max: int | None = None,
        cancelable: bool = False,
        on_cancel: Callable[[], None] | None = None,
    ) -> None:
        self._title_label.setText(str(title or "正在装配节点图"))
        self._detail_label.setText(str(detail or ""))
        self.set_progress(progress_value=progress_value, progress_max=progress_max)
        self.set_cancelable(cancelable=cancelable, on_cancel=on_cancel)

        self.reposition()
        self.show()
        self.raise_()

    def set_progress(self, *, progress_value: int | None, progress_max: int | None) -> None:
        if progress_max is None or progress_max <= 0:
            self._progress_bar.setRange(0, 0)
            self._progress_bar.setValue(0)
            self._progress_bar.setFormat("处理中")
            return

        value = int(progress_value or 0)
        max_value = int(progress_max)
        value = max(0, min(value, max_value))
        self._progress_bar.setRange(0, max_value)
        self._progress_bar.setValue(value)
        self._progress_bar.setFormat(f"{value}/{max_value}")

    def set_cancelable(self, *, cancelable: bool, on_cancel: Callable[[], None] | None) -> None:
        self._cancel_button.setVisible(bool(cancelable))
        self._cancel_handler = on_cancel if bool(cancelable) else None

    def _on_cancel_clicked(self) -> None:
        handler = getattr(self, "_cancel_handler", None)
        if handler is None:
            return
        handler()

    def hide_loading(self) -> None:
        self.hide()

    def set_detail_text(self, detail: str) -> None:
        self._detail_label.setText(str(detail or ""))

    def reposition(self) -> None:
        view = self._view
        if view is None:
            return
        self.setGeometry(view.rect())
        self._card.adjustSize()

    def showEvent(self, event) -> None:  # noqa: N802, ANN001
        super().showEvent(event)
        QtCore.QTimer.singleShot(0, self.reposition)
