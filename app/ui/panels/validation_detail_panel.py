"""验证问题详情面板。"""

from __future__ import annotations

from typing import Optional

from PyQt6 import QtWidgets

from app.ui.foundation.theme_manager import Colors
from app.ui.panels.panel_scaffold import PanelScaffold, SectionCard
from engine.validate.comprehensive_types import ValidationIssue


class ValidationDetailPanel(PanelScaffold):
    """右侧验证详情面板。"""

    def __init__(self, parent: Optional[QtWidgets.QWidget] = None) -> None:
        super().__init__(
            parent,
            title="验证详情",
            description="在左侧列表中双击验证问题后，这里会显示详细描述、定位与修复建议。",
        )
        self.set_eyebrow("校验指挥台")
        self.set_header_icon("panel-validation-deck")
        self.set_summary_text("从校验结果中选择一项后，可在这里快速理解问题等级、位置与修复方向。")
        self.current_issue: Optional[ValidationIssue] = None
        self._build_ui()

    def _build_ui(self) -> None:
        self.status_badge = self.create_status_badge(
            "ValidationDetailStatusBadge",
            "未选择问题",
        )
        self.set_status_widget(self.status_badge)

        detail_section = SectionCard(
            "问题详细信息",
            "展示当前选中验证问题的级别、位置、描述与建议。",
        )
        self.detail_text = QtWidgets.QTextEdit()
        self.detail_text.setReadOnly(True)
        self.detail_text.setPlaceholderText(
            "在左侧验证结果列表中双击某个问题，这里会显示对应的详细信息。"
        )
        detail_section.add_content_widget(self.detail_text)
        self.body_layout.addWidget(detail_section, 1)

        self._apply_neutral_state()

    def _apply_neutral_state(self) -> None:
        self.status_badge.setText("未选择问题")
        self.status_badge.apply_palette(Colors.INFO_BG, Colors.TEXT_SECONDARY)
        self.detail_text.clear()
        self.set_summary_text("等待选择验证问题。选中后会在此显示上下文、描述与修复建议。")

    def set_issue(self, issue: Optional[ValidationIssue]) -> None:
        self.current_issue = issue
        if issue is None:
            self._apply_neutral_state()
            return

        self._update_status_badge_for_issue(issue)
        self._update_detail_text_for_issue(issue)

    def _update_status_badge_for_issue(self, issue: ValidationIssue) -> None:
        level = (issue.level or "").lower()
        if level == "error":
            text = "错误"
            bg = Colors.ERROR_BG
            fg = Colors.ERROR
        elif level == "warning":
            text = "警告"
            bg = Colors.WARNING_BG
            fg = Colors.WARNING
        elif level == "info":
            text = "提示"
            bg = Colors.INFO_BG
            fg = Colors.INFO
        else:
            text = level or "未知级别"
            bg = Colors.INFO_BG
            fg = Colors.TEXT_PRIMARY

        self.status_badge.setText(f"{text} · {issue.category}")
        self.status_badge.apply_palette(bg, fg)
        self.set_summary_text(f"{issue.category} · {text} · {issue.location or '未标注位置'}")

    def _update_detail_text_for_issue(self, issue: ValidationIssue) -> None:
        lines: list[str] = []

        level_display = {
            "error": "错误",
            "warning": "警告",
            "info": "提示",
        }.get((issue.level or "").lower(), issue.level or "未知级别")

        lines.append(f"级别：{level_display}")
        lines.append(f"分类：{issue.category}")
        code_text = getattr(issue, "code", "") or ""
        lines.append(f"错误码：{code_text or '（无）'}")

        file_text = getattr(issue, "file", None)
        if isinstance(file_text, str) and file_text:
            lines.append(f"文件：{file_text}")
        line_span_text = getattr(issue, "line_span", None)
        if isinstance(line_span_text, str) and line_span_text:
            lines.append(f"行范围：{line_span_text}")
        location_text = issue.location or ""
        lines.append(f"位置：{location_text or '（无具体位置）'}")

        lines.append("")
        lines.append(f"问题：{issue.message}")

        if getattr(issue, "suggestion", ""):
            lines.append("")
            lines.append(f"建议：{issue.suggestion}")

        if getattr(issue, "reference", ""):
            lines.append("")
            lines.append(f"参考：{issue.reference}")

        self.detail_text.setPlainText("\n".join(lines))
