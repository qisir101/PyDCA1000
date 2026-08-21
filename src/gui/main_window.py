"""
主窗口 — 组装配置面板 + 日志区域 + 状态栏，串联 Worker 和 UART。
"""

from pathlib import Path
from datetime import datetime

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPlainTextEdit, QPushButton, QStatusBar, QSplitter,
    QMessageBox, QFileDialog,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from src.core.settings_manager import AppSettings
from src.core.device_config import DEVICE_MAP
from src.core.json_patcher import patch_json_config
from src.core.capture_worker import CaptureWorker
from src.gui.config_panel import ConfigPanel


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PyDCA1000")
        self.resize(720, 700)

        # ---- 持久化设置 ----
        settings_path = Path(__file__).parent.parent.parent / "settings.json"
        self._settings = AppSettings.load(settings_path)
        self._settings_path = settings_path

        # ---- 项目根目录 ----
        self._project_root = Path(__file__).parent.parent.parent

        # ---- Worker 引用 ----
        self._worker: CaptureWorker | None = None

        # ---- 构建 UI ----
        self._setup_ui()
        self._connect_signals()

    # ==================================================================
    # UI 构建
    # ==================================================================

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)

        # ---- 上下分栏: 配置面板 / 日志 ----
        splitter = QSplitter(Qt.Orientation.Vertical)

        self.config_panel = ConfigPanel(self._settings)
        splitter.addWidget(self.config_panel)

        # 日志区域
        log_widget = QWidget()
        log_layout = QVBoxLayout(log_widget)
        log_layout.setContentsMargins(0, 0, 0, 0)

        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(2000)
        self.log_view.setFont(QFont("Consolas", 9))
        log_layout.addWidget(self.log_view)

        # 日志区域底部按钮
        btn_row = QHBoxLayout()
        self.btn_cancel = QPushButton("取消采集")
        self.btn_cancel.setEnabled(False)
        self.btn_clear_cli_log = QPushButton("清除CLI日志")
        self.btn_clear_log = QPushButton("清空日志")
        self.btn_save_log = QPushButton("保存日志")
        btn_row.addWidget(self.btn_cancel)
        btn_row.addStretch()
        btn_row.addWidget(self.btn_clear_cli_log)
        btn_row.addWidget(self.btn_clear_log)
        btn_row.addWidget(self.btn_save_log)
        log_layout.addLayout(btn_row)

        splitter.addWidget(log_widget)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        root_layout.addWidget(splitter)

        # ---- 状态栏 ----
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")

    # ==================================================================
    # 信号连接
    # ==================================================================

    def _connect_signals(self):
        self.config_panel.capture_requested.connect(self._on_capture_requested)
        self.btn_cancel.clicked.connect(self._on_cancel)
        self.btn_clear_log.clicked.connect(self.log_view.clear)
        self.btn_clear_cli_log.clicked.connect(self._on_clear_cli_log)
        self.btn_save_log.clicked.connect(self._on_save_log)

    # ==================================================================
    # 采集流程控制
    # ==================================================================

    def _on_capture_requested(self, config: dict):
        """配置面板发出采集请求。"""
        # 1) 保存设置
        self.config_panel.update_settings(self._settings)
        self._settings.save(self._settings_path)

        # 2) 确定 JSON 模板
        json_override = config.get("json_config_override", "").strip()
        if json_override:
            json_template = Path(json_override)
        else:
            device_cfg = DEVICE_MAP[config["device_type"]]
            json_template = self._project_root / "chirp_configs" / device_cfg.json_template

        json_output = self._project_root / "chirp_configs" / "datacard_current.json"

        # 3) 解析输出路径，自动编号防覆盖
        # DCA1000 生成的文件名格式: prefix_Raw_0.bin, prefix_Raw_1.bin 等
        # 如果 prefix_Raw_0.bin 已存在，需要递增编号
        adc_path = Path(config["adc_data_file"])
        if not adc_path.is_absolute():
            adc_path = (self._project_root / adc_path).resolve()
        adc_path.parent.mkdir(parents=True, exist_ok=True)
        file_base = str(adc_path.parent)
        base_prefix = adc_path.stem

        # 检查是否存在 base_prefix_Raw_0.bin (DCA1000 格式)
        # 如果存在，说明这个前缀已被使用，需要递增编号
        file_prefix = base_prefix
        idx = 0
        while (adc_path.parent / f"{file_prefix}_Raw_0.bin").exists():
            idx += 1
            file_prefix = f"{base_prefix}_{idx}"

        # 4) 修补 JSON 配置文件
        try:
            duration_ms = config.get("duration_sec", 5) * 1000
            patch_json_config(
                template_path=json_template,
                output_path=json_output,
                file_prefix=file_prefix,
                file_base_path=file_base,
                dca1000_ip=config.get("dca1000_ip"),
                system_ip=config.get("system_ip"),
                capture_stop_mode=config["capture_stop_mode"],
                duration_ms=duration_ms,
            )
        except Exception as e:
            QMessageBox.critical(self, "JSON 配置错误", str(e))
            return

        # 5) 组装 worker 配置
        chirp_configs_dir = self._project_root / "chirp_configs"
        device_cfg = DEVICE_MAP[config["device_type"]]
        worker_config = {
            "json_config": str(json_output),
            "capture_stop_mode": config["capture_stop_mode"],
            "com_port": config["com_port"],
            "chirp_cfg": config["chirp_config"],
            "uart_baudrate": config["uart_baudrate"],
            "device_type": config["device_type"],
            "low_power": device_cfg.low_power,
            "sensor_restart_cfg": str(chirp_configs_dir / device_cfg.sensor_restart_cfg),
            "sensor_stop_cfg": str(chirp_configs_dir / device_cfg.sensor_stop_cfg),
            "duration_sec": config.get("duration_sec", 5),
        }

        # 6) 启动 worker
        self._start_worker(worker_config, config["capture_stop_mode"])

    def _start_worker(self, config: dict, stop_mode: str):
        self._worker = CaptureWorker(config)
        self._worker.log.connect(self._append_log)
        self._worker.error.connect(self._on_worker_error)
        self._worker.step_changed.connect(self.status_bar.showMessage)
        self._worker.finished.connect(self._on_worker_finished)

        self._worker.start()

        # UI 状态切换
        self.config_panel.set_controls_enabled(False)
        self.btn_cancel.setEnabled(True)

        # infinite 模式下按钮文字改为 "停止录制"
        if stop_mode == "infinite":
            self.btn_cancel.setText("停止录制")
        else:
            self.btn_cancel.setText("取消采集")

        self._append_log("========== 开始采集 ==========")

    def _on_cancel(self):
        if not self._worker or not self._worker.isRunning():
            return

        # 判断当前录制模式
        stop_mode = self._worker.cfg.get("capture_stop_mode", "infinite")
        if stop_mode == "infinite":
            # infinite 模式: 设置停止标志，worker 循环退出后调用 stop_record
            self._worker.request_stop()
        else:
            # 其他模式: 设置取消标志
            self._worker.cancel()
        self.btn_cancel.setEnabled(False)

    def _on_worker_error(self, msg: str):
        self._append_log(f"[错误] {msg}")

    def _on_worker_finished(self, success: bool, summary: str):
        # 判断是否为中断采集
        if "中断" in summary:
            self._append_log(f"[中断] {summary}")
        else:
            self._append_log(f"[{'完成' if success else '失败'}] {summary}")
        self._append_log("========== 采集结束 ==========\n")
        self.status_bar.showMessage("就绪" if success else "采集中断" if "中断" in summary else "采集失败")

        self.config_panel.set_controls_enabled(True)
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.setText("取消采集")

        # 安全清理 worker
        if self._worker:
            self._worker.wait(3000)  # 最多等待 3 秒
            self._worker = None

    # ==================================================================
    # 工具方法
    # ==================================================================

    def _append_log(self, msg: str):
        self.log_view.appendPlainText(msg.rstrip("\n"))

    def _on_clear_cli_log(self):
        """清除 DCA1000 CLI 生成的日志文件 CLI_LogFile.txt"""
        cli_log_path = self._project_root / "src" / "bin" / "CLI_LogFile.txt"
        try:
            if cli_log_path.exists():
                cli_log_path.write_text("", encoding="utf-8")
                self._append_log(f"[操作] 已清除 CLI 日志: {cli_log_path.name}")
            else:
                self._append_log(f"[操作] CLI 日志文件不存在: {cli_log_path.name}")
        except Exception as e:
            QMessageBox.warning(self, "清除失败", f"无法清除 CLI 日志文件:\n{e}")

    def _on_save_log(self):
        """将当前日志内容保存为 .txt 文件"""
        default_name = f"capture_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "保存日志",
            str(self._project_root / default_name),
            "文本文件 (*.txt);;所有文件 (*)"
        )
        if not save_path:
            return  # 用户取消

        try:
            log_content = self.log_view.toPlainText()
            Path(save_path).write_text(log_content, encoding="utf-8")
            self._append_log(f"[操作] 日志已保存: {save_path}")
        except Exception as e:
            QMessageBox.warning(self, "保存失败", f"无法保存日志文件:\n{e}")

    def closeEvent(self, event):
        """窗口关闭时确保 worker 线程安全退出。"""
        if self._worker and self._worker.isRunning():
            # 请求停止
            stop_mode = self._worker.cfg.get("capture_stop_mode", "infinite")
            if stop_mode == "infinite":
                self._worker.request_stop()
            else:
                self._worker.cancel()
            # 等待线程结束
            self._worker.wait(5000)
        event.accept()
