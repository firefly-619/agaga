"""Top-right overlay controls for the graph view."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PyQt6 import QtCore, QtWidgets

from app.ui.foundation.theme_manager import ThemeManager

if TYPE_CHECKING:
    from app.ui.graph.graph_view import GraphView


class TopRightControlsManager:
    """Create, position and manage graph view overlay buttons."""

    _SLOT_RANKS: dict[str, int] = {
        "compile": 10,
        "extension": 12,
        "todo": 20,
        "extra": 20,
        "auto": 30,
        "search": 40,
    }

    @staticmethod
    def _configure_button_icon(button: QtWidgets.QPushButton, icon_name: str) -> None:
        icon = ThemeManager.asset_icon(icon_name)
        if icon.isNull():
            return
        button.setIcon(icon)
        button.setIconSize(QtCore.QSize(16, 16))

    @classmethod
    def _slot_rank_for_widget(
        cls,
        widget: QtWidgets.QWidget,
        *,
        fallback_slot: str,
    ) -> int:
        slot_value = widget.property("graphControlSlot")
        if isinstance(slot_value, int):
            return int(slot_value)
        slot_text = str(slot_value or "").strip().lower()
        if slot_text:
            return cls._SLOT_RANKS.get(slot_text, cls._SLOT_RANKS["extension"])
        return cls._SLOT_RANKS.get(fallback_slot, cls._SLOT_RANKS["extension"])

    @classmethod
    def _ordered_visible_widgets(cls, view: "GraphView") -> list[QtWidgets.QWidget]:
        ordered: list[tuple[int, int, QtWidgets.QWidget]] = []
        sequence = 0

        extension_widgets = getattr(view, "extra_top_right_extension_widgets", None)
        if isinstance(extension_widgets, list):
            for widget in extension_widgets:
                if widget is None or not widget.isVisible():
                    continue
                ordered.append((cls._slot_rank_for_widget(widget, fallback_slot="extension"), sequence, widget))
                sequence += 1

        if (
            hasattr(view, "extra_top_right_button")
            and view.extra_top_right_button
            and view.extra_top_right_button.isVisible()
        ):
            ordered.append(
                (
                    cls._slot_rank_for_widget(view.extra_top_right_button, fallback_slot="extra"),
                    sequence,
                    view.extra_top_right_button,
                )
            )
            sequence += 1

        if hasattr(view, "auto_layout_button") and view.auto_layout_button and view.auto_layout_button.isVisible():
            ordered.append(
                (
                    cls._slot_rank_for_widget(view.auto_layout_button, fallback_slot="auto"),
                    sequence,
                    view.auto_layout_button,
                )
            )
            sequence += 1

        if hasattr(view, "search_button") and view.search_button and view.search_button.isVisible():
            ordered.append(
                (
                    cls._slot_rank_for_widget(view.search_button, fallback_slot="search"),
                    sequence,
                    view.search_button,
                )
            )

        ordered.sort(key=lambda item: (item[0], item[1]))
        return [widget for _, _, widget in ordered]

    @staticmethod
    def ensure_auto_layout_button(view: "GraphView") -> QtWidgets.QPushButton:
        if hasattr(view, "auto_layout_button") and view.auto_layout_button:
            return view.auto_layout_button

        button = QtWidgets.QPushButton("自动布局", view)
        button.setObjectName("graphAutoLayoutButton")
        button.setProperty("kind", "graph_subtle")
        button.setProperty("graphControlSlot", "auto")
        button.setToolTip("根据节点依赖关系重新排列节点位置\n仅在节点图无错误时可用")
        button.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        TopRightControlsManager._configure_button_icon(button, "graph-command-layout")
        button.raise_()

        view.auto_layout_button = button
        return button

    @staticmethod
    def ensure_search_button(view: "GraphView") -> QtWidgets.QPushButton:
        if hasattr(view, "search_button") and view.search_button:
            return view.search_button

        button = QtWidgets.QPushButton("搜索", view)
        button.setObjectName("graphSearchButton")
        button.setProperty("kind", "graph_subtle")
        button.setProperty("graphControlSlot", "search")
        button.setToolTip("打开画布内搜索（Ctrl+F）")
        button.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        TopRightControlsManager._configure_button_icon(button, "graph-command-search")
        button.raise_()

        view.search_button = button
        return button

    @staticmethod
    def ensure_control_band(view: "GraphView") -> QtWidgets.QFrame:
        band = getattr(view, "_graph_top_right_band", None)
        if isinstance(band, QtWidgets.QFrame):
            return band

        band = QtWidgets.QFrame(view)
        band.setObjectName("graphTopRightBand")
        band.setAttribute(QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        band.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        band.hide()
        band.lower()
        setattr(view, "_graph_top_right_band", band)
        return band

    @staticmethod
    def update_position(view: "GraphView") -> None:
        margin = 16
        spacing = 10
        y = margin
        visible_widgets = TopRightControlsManager._ordered_visible_widgets(view)
        if not visible_widgets:
            TopRightControlsManager._update_band_geometry(view, [])
            return

        total_width = sum(widget.sizeHint().width() for widget in visible_widgets)
        total_width += spacing * max(0, len(visible_widgets) - 1)
        current_x = max(margin, view.width() - margin - total_width)

        for widget in visible_widgets:
            widget.resize(widget.sizeHint())
            widget.move(current_x, y)
            current_x += widget.width() + spacing

        TopRightControlsManager._update_band_geometry(view, visible_widgets)

    @staticmethod
    def _update_band_geometry(view: "GraphView", widgets: list[QtWidgets.QWidget]) -> None:
        band = TopRightControlsManager.ensure_control_band(view)
        if not widgets:
            band.hide()
            return

        left = min(widget.x() for widget in widgets) - 12
        top = min(widget.y() for widget in widgets) - 10
        right = max(widget.x() + widget.width() for widget in widgets) + 12
        bottom = max(widget.y() + widget.height() for widget in widgets) + 10
        band.setGeometry(left, top, max(0, right - left), max(0, bottom - top))
        band.show()
        band.lower()
        for widget in widgets:
            widget.raise_()

    @staticmethod
    def set_extra_button(view: "GraphView", widget: QtWidgets.QWidget) -> None:
        view.extra_top_right_button = widget
        if widget.parent() is not view:
            widget.setParent(view)
        if widget.property("graphControlSlot") is None:
            widget.setProperty("graphControlSlot", "extra")
        widget.raise_()
        TopRightControlsManager.update_position(view)

    @staticmethod
    def ensure_extension_widget_list(view: "GraphView") -> list[QtWidgets.QWidget]:
        widgets = getattr(view, "extra_top_right_extension_widgets", None)
        if isinstance(widgets, list):
            return widgets
        widgets = []
        setattr(view, "extra_top_right_extension_widgets", widgets)
        return widgets

    @staticmethod
    def add_extension_widget(view: "GraphView", widget: QtWidgets.QWidget) -> None:
        widgets = TopRightControlsManager.ensure_extension_widget_list(view)
        if widget not in widgets:
            widgets.append(widget)
        if widget.parent() is not view:
            widget.setParent(view)
        if widget.property("graphControlSlot") is None:
            widget.setProperty("graphControlSlot", "extension")
        widget.raise_()
        TopRightControlsManager.update_position(view)

    @staticmethod
    def set_extension_widgets_visible(view: "GraphView", visible: bool) -> None:
        widgets = getattr(view, "extra_top_right_extension_widgets", None)
        if not isinstance(widgets, list) or not widgets:
            return
        for widget in widgets:
            if widget is None:
                continue
            widget.setVisible(bool(visible))
        TopRightControlsManager.update_position(view)

    @staticmethod
    def raise_all(view: "GraphView") -> None:
        band = getattr(view, "_graph_top_right_band", None)
        if isinstance(band, QtWidgets.QFrame) and band.isVisible():
            band.lower()
        if hasattr(view, "auto_layout_button") and view.auto_layout_button:
            view.auto_layout_button.raise_()
        if hasattr(view, "search_button") and view.search_button:
            view.search_button.raise_()
        extension_widgets = getattr(view, "extra_top_right_extension_widgets", None)
        if isinstance(extension_widgets, list) and extension_widgets:
            for widget in extension_widgets:
                if widget is not None:
                    widget.raise_()
        if hasattr(view, "extra_top_right_button") and view.extra_top_right_button:
            view.extra_top_right_button.raise_()
