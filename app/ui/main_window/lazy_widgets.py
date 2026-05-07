from __future__ import annotations

from collections.abc import Callable

from PyQt6 import QtCore, QtWidgets


class LazyWidgetProxy:
    """Resolve the real widget only when a member is actually used."""

    def __init__(self, *, label: str, resolver: Callable[[], object]) -> None:
        self._label = str(label or "lazy-widget")
        self._resolver = resolver

    def resolve(self) -> object:
        return self._resolver()

    def __getattr__(self, name: str) -> object:
        return getattr(self.resolve(), name)

    def __bool__(self) -> bool:
        return True

    def __repr__(self) -> str:
        return f"<LazyWidgetProxy {self._label}>"


class LazyPageHost(QtWidgets.QWidget):
    """A stable stacked-page host that can swap a placeholder with the real page."""

    realized = QtCore.pyqtSignal(object)

    def __init__(
        self,
        *,
        title: str,
        description: str = "",
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("lazyPageHost")

        self._widget: QtWidgets.QWidget | None = None
        self._layout = QtWidgets.QVBoxLayout(self)
        self._layout.setContentsMargins(18, 18, 18, 18)
        self._layout.setSpacing(0)

        self._placeholder = QtWidgets.QFrame(self)
        self._placeholder.setObjectName("lazyPagePlaceholder")
        self._placeholder.setProperty("surfaceRole", "placeholder")
        placeholder_layout = QtWidgets.QVBoxLayout(self._placeholder)
        placeholder_layout.setContentsMargins(28, 26, 28, 26)
        placeholder_layout.setSpacing(10)
        placeholder_layout.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)

        eyebrow = QtWidgets.QLabel("WORKSPACE", self._placeholder)
        eyebrow.setObjectName("lazyPagePlaceholderEyebrow")
        eyebrow.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        placeholder_layout.addWidget(eyebrow)

        title_label = QtWidgets.QLabel(title, self._placeholder)
        title_label.setObjectName("lazyPagePlaceholderTitle")
        title_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        title_label.setWordWrap(True)
        placeholder_layout.addWidget(title_label)

        description_label = QtWidgets.QLabel(description, self._placeholder)
        description_label.setObjectName("lazyPagePlaceholderDescription")
        description_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        description_label.setWordWrap(True)
        description_label.setVisible(bool(description))
        placeholder_layout.addWidget(description_label)

        self._layout.addWidget(self._placeholder, 1)

    @property
    def page_widget(self) -> QtWidgets.QWidget | None:
        return self._widget

    def is_realized(self) -> bool:
        return self._widget is not None

    def install_page_widget(self, widget: QtWidgets.QWidget) -> QtWidgets.QWidget:
        if self._widget is widget:
            return widget
        if self._widget is not None:
            return self._widget

        self._widget = widget
        self._placeholder.hide()
        self._layout.addWidget(widget, 1)
        self.realized.emit(widget)
        return widget
