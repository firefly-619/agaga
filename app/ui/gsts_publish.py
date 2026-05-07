from __future__ import annotations

import traceback
from pathlib import Path

from PyQt6 import QtCore, QtGui, QtWidgets

from app.adapters.gsts.exporter import export_to_gsts_ir
from app.adapters.gsts.runner import run_compile_inject
from app.adapters.gsts.snapshot_loader import load_validated_graph_snapshot
from app.adapters.gsts.types import InjectRequest
from app.ui.foundation import dialog_utils
from app.ui.foundation.theme_manager import ThemeManager


def _coerce_path(value: object | None) -> Path | None:
    text = str(value or "").strip()
    if text == "":
        return None
    candidate = Path(text).resolve()
    return candidate if candidate.is_file() else None


def _pick_target_gil(*, main_window: object, dialog_parent: QtWidgets.QWidget | None) -> Path | None:
    cached = _coerce_path(getattr(main_window, "_gsts_last_gil_path", None))
    if cached is not None:
        return cached

    app_state = getattr(main_window, "app_state", None)
    workspace_root = Path(getattr(app_state, "workspace_path", Path.cwd())).resolve()
    chosen, _ = QtWidgets.QFileDialog.getOpenFileName(
        dialog_parent or main_window,  # type: ignore[arg-type]
        "选择目标 GIL（取消则仅编译 .gia）",
        str(workspace_root),
        "GIL (*.gil)",
    )
    if not chosen:
        return None
    resolved = Path(chosen).resolve()
    setattr(main_window, "_gsts_last_gil_path", str(resolved))
    return resolved


def _ensure_monitor_panel(main_window: object):
    right_panel = getattr(main_window, "right_panel", None)
    if right_panel is None:
        raise RuntimeError("主窗口缺少 right_panel，无法显示适配器日志面板。")
    right_panel.ensure_visible("execution_monitor", visible=True, switch_to=True)
    panel = right_panel.get_widget("execution_monitor")
    if panel is None:
        raise RuntimeError("未找到 execution_monitor 右侧面板。")
    return panel


def _cleanup_publish_state(main_window: object) -> None:
    setattr(main_window, "_gsts_publish_thread", None)
    setattr(main_window, "_gsts_publish_worker", None)


class _GstsPublishWorker(QtCore.QObject):
    log_line = QtCore.pyqtSignal(str)
    progress = QtCore.pyqtSignal(int, int, str)
    failed = QtCore.pyqtSignal(str, str)
    finished = QtCore.pyqtSignal(object, object, str)

    def __init__(
        self,
        *,
        graph_id: str,
        workspace_root: Path,
        gil_path: Path | None,
        target_id: int | None,
    ) -> None:
        super().__init__()
        self._graph_id = str(graph_id)
        self._workspace_root = Path(workspace_root).resolve()
        self._gil_path = Path(gil_path).resolve() if gil_path is not None else None
        self._target_id = target_id

    @QtCore.pyqtSlot()
    def run(self) -> None:
        try:
            self.log_line.emit(f"开始处理节点图：{self._graph_id}")
            if self._gil_path is None:
                self.log_line.emit("未选择目标 .gil，本次将只编译 .gia。")

            snapshot = load_validated_graph_snapshot(
                graph_id=self._graph_id,
                workspace_root=self._workspace_root,
                gil_path=self._gil_path,
                target_id=self._target_id,
            )
            self.log_line.emit(f"节点图校验通过：{snapshot.graph_id}")

            export_result = export_to_gsts_ir(
                snapshot,
                gil_path=self._gil_path,
                target_id=self._target_id,
            )
            self.log_line.emit(f"IR 已导出：{export_result.ir_path}")

            requested_mode = "compile-inject" if self._gil_path is not None else "compile"
            inject_result = run_compile_inject(
                InjectRequest(
                    ir_path=export_result.ir_path,
                    mode=requested_mode,
                    gil_path=self._gil_path,
                    target_id=self._target_id,
                    cwd=self._workspace_root,
                ),
                on_event=self._forward_bridge_event,
            )
            if inject_result.exit_code != 0:
                detail_lines: list[str] = []
                if inject_result.diagnostics:
                    detail_lines.extend(inject_result.diagnostics)
                if inject_result.stderr_tail:
                    detail_lines.append("")
                    detail_lines.extend(inject_result.stderr_tail[-40:])
                detail_text = "\n".join(detail_lines).strip()
                raise RuntimeError(detail_text or "genshin-ts 编译/注入失败。")

            self.finished.emit(export_result, inject_result, requested_mode)
        except Exception as exc:
            self.failed.emit(str(exc), traceback.format_exc())

    def _forward_bridge_event(self, event: dict[str, object]) -> None:
        kind = str(event.get("kind", "") or "")
        if kind == "progress":
            self.progress.emit(
                int(event.get("current", 0) or 0),
                int(event.get("total", 0) or 0),
                str(event.get("label", "") or ""),
            )
            return
        if kind == "log":
            self.log_line.emit(str(event.get("message", "") or ""))


def _on_publish_progress(panel: object, current: int, total: int, label: str) -> None:
    if hasattr(panel, "update_status"):
        panel.update_status(str(label))
    if hasattr(panel, "update_progress"):
        panel.update_progress(int(current), int(total))


def _on_publish_failed(
    *,
    main_window: object,
    panel: object,
    message: str,
    details: str,
) -> None:
    if hasattr(panel, "update_status"):
        panel.update_status("编译/注入失败")
    if hasattr(panel, "log"):
        panel.log(message)
    dialog_utils.show_error_dialog(
        main_window,  # type: ignore[arg-type]
        "编译并注入失败",
        message or "genshin-ts 编译/注入失败。",
        details=details or None,
    )


def _on_publish_finished(
    *,
    main_window: object,
    panel: object,
    export_result: object,
    inject_result: object,
    requested_mode: str,
) -> None:
    if hasattr(panel, "update_status"):
        panel.update_status("编译并注入完成" if requested_mode != "compile" else "编译完成")
    if hasattr(panel, "log"):
        ir_path = getattr(export_result, "ir_path", None)
        if ir_path:
            panel.log(f"IR: {ir_path}")
        gia_path = getattr(inject_result, "gia_path", None)
        if gia_path:
            panel.log(f"GIA: {gia_path}")
        gil_out_path = getattr(inject_result, "gil_out_path", None)
        if gil_out_path:
            panel.log(f"GIL: {gil_out_path}")
        report_path = getattr(inject_result, "report_path", None)
        if report_path:
            panel.log(f"报告: {report_path}")
        for line in list(getattr(inject_result, "diagnostics", []) or []):
            panel.log(str(line))

    toast = getattr(main_window, "_show_toast", None)
    if callable(toast):
        toast("编译并注入完成" if requested_mode != "compile" else "编译完成", "info")


def launch_compile_inject(main_window: object, *, dialog_parent: QtWidgets.QWidget | None = None) -> None:
    thread = getattr(main_window, "_gsts_publish_thread", None)
    if isinstance(thread, QtCore.QThread) and thread.isRunning():
        dialog_utils.show_warning_dialog(
            dialog_parent or main_window,  # type: ignore[arg-type]
            "任务进行中",
            "已有一个“编译并注入”任务正在执行，请等待当前任务结束。",
        )
        return

    graph_controller = getattr(main_window, "graph_controller", None)
    graph_id = str(getattr(graph_controller, "current_graph_id", "") or "").strip()
    if graph_id == "":
        dialog_utils.show_warning_dialog(
            dialog_parent or main_window,  # type: ignore[arg-type]
            "未打开节点图",
            "当前没有打开节点图，请先在图编辑器中打开目标图。",
        )
        return

    if bool(getattr(graph_controller, "is_dirty", False)) and hasattr(graph_controller, "save_current_graph"):
        graph_controller.save_current_graph()

    app_state = getattr(main_window, "app_state", None)
    workspace_root = Path(getattr(app_state, "workspace_path", Path.cwd())).resolve()
    gil_path = _pick_target_gil(main_window=main_window, dialog_parent=dialog_parent)

    panel = _ensure_monitor_panel(main_window)
    if hasattr(panel, "clear_log"):
        panel.clear_log()
    if hasattr(panel, "set_execute_visible"):
        panel.set_execute_visible(False)
    if hasattr(panel, "set_execute_remaining_visible"):
        panel.set_execute_remaining_visible(False)
    if hasattr(panel, "set_current_step_context"):
        panel.set_current_step_context(f"编译并注入: {graph_id}", "")
    if hasattr(panel, "update_status"):
        panel.update_status("准备编译并注入")
    if hasattr(panel, "update_progress"):
        panel.update_progress(0, 4)
    if hasattr(panel, "log"):
        panel.log(f"当前节点图：{graph_id}")
        if gil_path is not None:
            panel.log(f"目标 GIL：{gil_path}")

    worker = _GstsPublishWorker(
        graph_id=graph_id,
        workspace_root=workspace_root,
        gil_path=gil_path,
        target_id=None,
    )
    thread = QtCore.QThread()
    worker.moveToThread(thread)

    worker.log_line.connect(panel.log)
    worker.progress.connect(lambda current, total, label: _on_publish_progress(panel, current, total, label))
    worker.finished.connect(
        lambda export_result, inject_result, requested_mode: _on_publish_finished(
            main_window=main_window,
            panel=panel,
            export_result=export_result,
            inject_result=inject_result,
            requested_mode=requested_mode,
        )
    )
    worker.failed.connect(
        lambda message, details: _on_publish_failed(
            main_window=main_window,
            panel=panel,
            message=message,
            details=details,
        )
    )
    worker.finished.connect(thread.quit)
    worker.failed.connect(thread.quit)
    thread.started.connect(worker.run)
    thread.finished.connect(worker.deleteLater)
    thread.finished.connect(lambda: _cleanup_publish_state(main_window))
    thread.finished.connect(thread.deleteLater)

    setattr(main_window, "_gsts_publish_thread", thread)
    setattr(main_window, "_gsts_publish_worker", worker)
    thread.start()


def create_graph_editor_publish_button(main_window: object, parent: QtWidgets.QWidget) -> QtWidgets.QPushButton:
    button = QtWidgets.QPushButton("编译并注入", parent)
    button.setObjectName("graphEditorCompileInjectButton")
    button.setProperty("kind", "graph_primary")
    button.setProperty("graphControlSlot", "compile")
    icon = ThemeManager.asset_icon("graph-command-compile")
    if not icon.isNull():
        button.setIcon(icon)
        button.setIconSize(QtCore.QSize(16, 16))
    button.setCursor(QtGui.QCursor(QtCore.Qt.CursorShape.PointingHandCursor))
    button.setToolTip("导出当前整张节点图为 genshin-ts IR，并直接编译/注入到目标 GIL。")
    button.clicked.connect(lambda: launch_compile_inject(main_window, dialog_parent=parent))
    return button
