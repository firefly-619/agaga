"""UI 控件组入口页。"""

from __future__ import annotations

from typing import Callable, Optional, Union

from PyQt6 import QtCore, QtGui, QtWidgets

from engine.resources.global_resource_view import GlobalResourceView
from engine.resources.package_view import PackageView

__all__ = ["UIControlGroupManager"]


class UIControlGroupManager(QtWidgets.QWidget):
    """管理模式下的 UI 预览与拼贴入口中枢。"""

    open_player_editor_requested = QtCore.pyqtSignal()
    widget_selected = QtCore.pyqtSignal(str, str)
    widget_moved = QtCore.pyqtSignal(str, str, float, float)
    widget_resized = QtCore.pyqtSignal(str, str, float, float)

    def __init__(self, parent: Optional[QtWidgets.QWidget] = None) -> None:
        super().__init__(parent)
        self.current_package: Optional[Union[PackageView, GlobalResourceView]] = None
        self.context_badge: QtWidgets.QLabel | None = None
        self._setup_ui()

    def _setup_ui(self) -> None:
        self.setObjectName("uiControlHub")

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)

        hero = QtWidgets.QFrame(self)
        hero.setObjectName("uiControlHubHero")
        hero_layout = QtWidgets.QVBoxLayout(hero)
        hero_layout.setContentsMargins(24, 22, 24, 22)
        hero_layout.setSpacing(10)

        eyebrow = QtWidgets.QLabel("UI STUDIO", hero)
        eyebrow.setObjectName("uiControlHubEyebrow")
        hero_layout.addWidget(eyebrow)

        title = QtWidgets.QLabel("UI 预览与拼贴中枢", hero)
        title.setObjectName("uiControlHubTitle")
        title.setWordWrap(True)
        hero_layout.addWidget(title)

        desc = QtWidgets.QLabel(
            "把控件组预览、UI 拼图工作台、扁平化拼贴预览和本地测试放到同一页里。"
            " 这里不改任何业务数据，只把已经存在的创作入口直接露出来。",
            hero,
        )
        desc.setObjectName("uiControlHubDescription")
        desc.setWordWrap(True)
        hero_layout.addWidget(desc)

        context_badge = QtWidgets.QLabel(self._build_context_text(None), hero)
        context_badge.setObjectName("uiControlHubContextBadge")
        context_badge.setWordWrap(True)
        hero_layout.addWidget(context_badge)
        self.context_badge = context_badge

        layout.addWidget(hero)

        cards_widget = QtWidgets.QWidget(self)
        cards_widget.setObjectName("uiControlHubCards")
        cards_layout = QtWidgets.QGridLayout(cards_widget)
        cards_layout.setContentsMargins(0, 0, 0, 0)
        cards_layout.setHorizontalSpacing(14)
        cards_layout.setVerticalSpacing(14)

        cards_layout.addWidget(
            self._build_action_card(
                eyebrow="UI PREVIEW",
                title="UI控件组预览",
                description="打开当前项目的 UI 预览页，检查页面、控件组和布局组合结果。",
                meta="适合快速看结果和核对页面资源。",
                buttons=(
                    ("打开 UI预览", "primary", "uiHubPreviewButton", self._open_ui_preview),
                ),
            ),
            0,
            0,
        )
        cards_layout.addWidget(
            self._build_action_card(
                eyebrow="WORKBENCH",
                title="UI拼图工作台",
                description="进入内置 UI 拼图工作台，把页面、控件组和调试视图放到统一入口里查看。",
                meta="适合做组合检查和页面联调。",
                buttons=(
                    ("打开 UI拼图", "secondary", "uiHubWorkbenchButton", self._open_ui_workbench),
                ),
            ),
            0,
            1,
        )
        cards_layout.addWidget(
            self._build_action_card(
                eyebrow="COLLAGE",
                title="拼贴式预览",
                description="走现有本地测试链路，但优先进入扁平化拼贴视图，直接看最终展示效果。",
                meta="如果本地测试服务未启动，会先带你进入本地测试窗口。",
                buttons=(
                    ("打开 拼贴预览", "primary", "uiHubCollageButton", self._open_collage_preview),
                    ("打开 本地测试", "secondary", "uiHubLocalSimButton", self._open_local_sim),
                ),
            ),
            1,
            0,
        )
        cards_layout.addWidget(
            self._build_action_card(
                eyebrow="EFFECT",
                title="特效预览",
                description="保持现有 Web 特效预览链路不变，直接从同一页进入效果检查。",
                meta="适合把 UI 资源与特效表现放在同一工作流里查看。",
                buttons=(
                    ("打开 特效预览", "toolbar", "uiHubEffectButton", self._open_effect_preview),
                ),
            ),
            1,
            1,
        )
        layout.addWidget(cards_widget)

        hint = QtWidgets.QFrame(self)
        hint.setObjectName("uiControlHubHintCard")
        hint_layout = QtWidgets.QVBoxLayout(hint)
        hint_layout.setContentsMargins(20, 18, 20, 18)
        hint_layout.setSpacing(8)

        hint_title = QtWidgets.QLabel("推荐使用顺序", hint)
        hint_title.setObjectName("uiControlHubHintTitle")
        hint_layout.addWidget(hint_title)

        hint_body = QtWidgets.QLabel(
            "先用 UI预览 检查页面结果，再用 UI拼图 看页面与控件组合。"
            " 需要验证最终平铺展示时，直接打开 拼贴预览；如果还要跑完整链路，再进入 本地测试。",
            hint,
        )
        hint_body.setObjectName("uiControlHubHintText")
        hint_body.setWordWrap(True)
        hint_layout.addWidget(hint_body)

        layout.addWidget(hint)
        layout.addStretch(1)

    def _build_action_card(
        self,
        *,
        eyebrow: str,
        title: str,
        description: str,
        meta: str,
        buttons: tuple[tuple[str, str, str, Callable[[], None]], ...],
    ) -> QtWidgets.QFrame:
        card = QtWidgets.QFrame(self)
        card.setObjectName("uiControlHubActionCard")

        layout = QtWidgets.QVBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(10)

        eyebrow_label = QtWidgets.QLabel(eyebrow, card)
        eyebrow_label.setObjectName("uiControlHubCardEyebrow")
        layout.addWidget(eyebrow_label)

        title_label = QtWidgets.QLabel(title, card)
        title_label.setObjectName("uiControlHubCardTitle")
        title_label.setWordWrap(True)
        layout.addWidget(title_label)

        description_label = QtWidgets.QLabel(description, card)
        description_label.setObjectName("uiControlHubCardDescription")
        description_label.setWordWrap(True)
        layout.addWidget(description_label)

        meta_label = QtWidgets.QLabel(meta, card)
        meta_label.setObjectName("uiControlHubCardMeta")
        meta_label.setWordWrap(True)
        layout.addWidget(meta_label)

        layout.addStretch(1)

        button_row = QtWidgets.QHBoxLayout()
        button_row.setContentsMargins(0, 0, 0, 0)
        button_row.setSpacing(8)

        for text, kind, object_name, handler in buttons:
            button = QtWidgets.QPushButton(text, card)
            button.setObjectName(object_name)
            button.setProperty("kind", kind)
            button.setCursor(QtGui.QCursor(QtCore.Qt.CursorShape.PointingHandCursor))
            button.setMinimumHeight(38)
            button.clicked.connect(handler)
            button_row.addWidget(button)

        button_row.addStretch(1)
        layout.addLayout(button_row)
        return card

    def set_package(self, package: Union[PackageView, GlobalResourceView]) -> None:
        self.current_package = package
        if self.context_badge is not None:
            self.context_badge.setText(self._build_context_text(package))

    def _build_context_text(
        self,
        package: Optional[Union[PackageView, GlobalResourceView]],
    ) -> str:
        if package is None:
            return "当前上下文：未绑定项目，入口仍可打开。"

        package_id = str(getattr(package, "package_id", "") or "").strip()
        package_name = str(getattr(package, "name", "") or "").strip()

        if package_id == "global_view":
            return "当前上下文：全局资源视图。"
        if package_name and package_id and package_name != package_id:
            return f"当前项目：{package_name} ({package_id})"
        if package_name:
            return f"当前项目：{package_name}"
        if package_id:
            return f"当前项目：{package_id}"
        return "当前上下文：已绑定项目。"

    def _invoke_main_window_slot(
        self,
        slot_name: str,
        *,
        fallback: Callable[[], None] | None = None,
    ) -> None:
        main_window = self.window()
        slot = getattr(main_window, slot_name, None)
        if callable(slot):
            slot()
            return
        if callable(fallback):
            fallback()
            return
        raise RuntimeError(f"主窗口缺少入口方法：{slot_name}")

    def _open_ui_preview(self) -> None:
        from app.ui.controllers.ui_pages_browser import open_ui_preview_browser_or_raise

        self._invoke_main_window_slot(
            "_open_ui_preview_browser",
            fallback=lambda: open_ui_preview_browser_or_raise(main_window=self.window()),
        )

    def _open_ui_workbench(self) -> None:
        from app.ui.controllers.ui_pages_browser import open_ui_workbench_browser_or_raise

        self._invoke_main_window_slot(
            "_open_ui_workbench_browser",
            fallback=lambda: open_ui_workbench_browser_or_raise(main_window=self.window()),
        )

    def _open_collage_preview(self) -> None:
        self._invoke_main_window_slot("_open_collage_preview")

    def _open_local_sim(self) -> None:
        self._invoke_main_window_slot("_open_local_graph_sim_dialog")

    def _open_effect_preview(self) -> None:
        from app.ui.controllers.ui_pages_browser import open_effect_preview_browser_or_raise

        self._invoke_main_window_slot(
            "_open_effect_preview",
            fallback=open_effect_preview_browser_or_raise,
        )
