"""
主窗口 — 组装配置面板 + 日志区域 + 状态栏，串联 Worker 和 UART，支持中英文即时切换。
"""

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QLocale, Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from src.core.capture_worker import (
    CaptureWorker,
    RESULT_FAILED,
    RESULT_INTERRUPTED,
    RESULT_SUCCESS,
)
from src.core.device_config import (
    DEVICE_MAP,
    get_expected_json_templates,
    resolve_default_json_template,
)
from src.core.json_patcher import patch_json_config
from src.core.paths import (
    get_app_base_dir,
    get_bin_dir,
    get_configs_dir,
    get_legacy_settings_path,
    get_settings_path,
    resolve_project_path,
)
from src.core.settings_manager import SettingsLoadResult, load_or_migrate_settings
from src.gui.config_panel import ConfigPanel, STOP_MODE_DURATION, STOP_MODE_INFINITE
from src.i18n import (
    SUPPORTED_LANGUAGES,
    get_language,
    resolve_initial_language,
    set_language,
    tr,
)


class MainWindow(QMainWindow):
    REQUIRED_TI_BINARIES: tuple[str, ...] = (
        "DCA1000EVM_CLI_Control.exe",
        "DCA1000EVM_CLI_Record.exe",
        "RF_API.dll",
        "libgcc_s_dw2-1.dll",
        "libstdc++-6.dll",
        "libwinpthread-1.dll",
    )

    def __init__(
        self,
        base_dir: Path | None = None,
        show_startup_dialogs: bool = True,
    ):
        super().__init__()
        self.setWindowTitle("PyDCA1000")
        self.resize(760, 720)
        self.setMinimumSize(680, 620)

        # ---- 路径基准（源码运行与 PyInstaller one-folder 统一解析） ----
        self._base_dir = (base_dir or get_app_base_dir()).resolve()
        self._configs_dir = get_configs_dir(self._base_dir)
        self._bin_dir = get_bin_dir(self._base_dir)
        self._settings_path = get_settings_path(self._base_dir)
        self._legacy_settings_path = get_legacy_settings_path(self._base_dir)

        # ---- 持久化设置加载与迁移 ----
        self._settings_load_result: SettingsLoadResult = load_or_migrate_settings(
            settings_path=self._settings_path,
            legacy_path=self._legacy_settings_path,
            base_dir=self._base_dir,
        )
        self._settings = self._settings_load_result.settings
        self._allow_settings_write = self._settings_load_result.status != "corrupted_new"

        # ---- 初始化界面语言 ----
        initial_lang = resolve_initial_language(
            self._settings.language,
            qt_locale_name=QLocale.system().name(),
        )
        set_language(initial_lang)
        self._settings.language = initial_lang

        # ---- 状态与 Worker 引用 ----
        self._worker: CaptureWorker | None = None
        self._active_stop_mode: str = STOP_MODE_INFINITE
        self._idle_status_key: str = "status.ready"
        self._close_pending: bool = False
        self._close_timeout_ms: int = 10000
        self._close_timer = QTimer(self)
        self._close_timer.setSingleShot(True)
        self._close_timer.timeout.connect(self._on_close_wait_timeout)

        # ---- 构建 UI ----
        self._setup_ui()
        self._connect_signals()
        self.retranslate_ui()
        self._handle_settings_load_notices(show_dialogs=show_startup_dialogs)

    # ==================================================================
    # UI 构建
    # ==================================================================

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)

        # ---- 顶部右侧紧凑语言切换栏（位于“设备与连接”分组上方） ----
        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(0, 0, 0, 0)
        top_bar.addStretch()

        self.lbl_language = QLabel()
        self.cmb_language = QComboBox()
        self.cmb_language.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        for lang_code, display_name in SUPPORTED_LANGUAGES:
            self.cmb_language.addItem(display_name, lang_code)
        lang_idx = self.cmb_language.findData(get_language())
        if lang_idx >= 0:
            self.cmb_language.setCurrentIndex(lang_idx)

        top_bar.addWidget(self.lbl_language)
        top_bar.addWidget(self.cmb_language)
        root_layout.addLayout(top_bar)

        # ---- 上下分栏: 配置面板 / 日志 ----
        splitter = QSplitter(Qt.Orientation.Vertical)

        self.config_panel = ConfigPanel(self._settings, base_dir=self._base_dir)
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
        self.btn_cancel = QPushButton()
        self.btn_cancel.setEnabled(False)
        self.btn_clear_cli_log = QPushButton()
        self.btn_clear_log = QPushButton()
        self.btn_save_log = QPushButton()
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

    def retranslate_ui(self):
        """即时刷新主窗口及子面板文本，不清空历史日志，不丢失用户输入。"""
        self.setWindowTitle("PyDCA1000")
        self.lbl_language.setText(tr("lang.label"))
        self.config_panel.retranslate_ui()

        if self._worker is not None:
            if self._close_pending:
                self.status_bar.showMessage(tr("status.closing_wait"))
            if self._active_stop_mode == STOP_MODE_INFINITE:
                self.btn_cancel.setText(tr("btn.stop_recording"))
            else:
                self.btn_cancel.setText(tr("btn.cancel_capture"))
        else:
            self.btn_cancel.setText(tr("btn.cancel_capture"))
            self.status_bar.showMessage(tr(self._idle_status_key))

        self.btn_clear_cli_log.setText(tr("btn.clear_cli_log"))
        self.btn_clear_log.setText(tr("btn.clear_log"))
        self.btn_save_log.setText(tr("btn.save_log"))

    def _handle_settings_load_notices(self, show_dialogs: bool = True):
        """记录或提示启动时的设置迁移/损坏情况，不静默覆盖原始损坏文件。"""
        res = self._settings_load_result
        if res.status == "migrated":
            self._append_log(tr("log.settings_migrated", path=res.settings_path))
        elif res.status == "loaded" and res.legacy_exists:
            self._append_log(
                tr(
                    "log.settings_legacy_kept",
                    new_path=res.settings_path,
                    legacy_path=res.legacy_path,
                )
            )
        elif res.status == "corrupted_new":
            msg = tr(
                "msg.settings_corrupted_new",
                path=res.settings_path,
                error=res.error_detail,
            )
            self._append_log(tr("log.error_prefix", msg=msg))
            if show_dialogs:
                QMessageBox.warning(self, tr("msg.settings_warning.title"), msg)
        elif res.status == "corrupted_legacy":
            msg = tr(
                "msg.settings_corrupted_legacy",
                path=res.legacy_path,
                error=res.error_detail,
            )
            self._append_log(tr("log.error_prefix", msg=msg))
            if show_dialogs:
                QMessageBox.warning(self, tr("msg.settings_warning.title"), msg)
        elif res.status == "migration_save_failed":
            msg = tr(
                "msg.settings_migration_save_failed",
                legacy_path=res.legacy_path,
                new_path=res.settings_path,
                error=res.error_detail,
            )
            self._append_log(tr("log.error_prefix", msg=msg))
            if show_dialogs:
                QMessageBox.warning(self, tr("msg.settings_warning.title"), msg)

    # ==================================================================
    # 信号连接
    # ==================================================================

    def _connect_signals(self):
        self.cmb_language.currentIndexChanged.connect(self._on_language_changed)
        self.config_panel.capture_requested.connect(self._on_capture_requested)
        self.btn_cancel.clicked.connect(self._on_cancel)
        self.btn_clear_log.clicked.connect(self.log_view.clear)
        self.btn_clear_cli_log.clicked.connect(self._on_clear_cli_log)
        self.btn_save_log.clicked.connect(self._on_save_log)

    # ==================================================================
    # 语言切换
    # ==================================================================

    def _save_settings_safely(self, show_error_dialog: bool = True) -> bool:
        """将当前界面配置和语言持久化到 configs/settings.json。"""
        if not self._allow_settings_write:
            msg = tr(
                "msg.settings_corrupted_new",
                path=self._settings_path,
                error=self._settings_load_result.error_detail,
            )
            self._append_log(tr("log.error_prefix", msg=msg))
            if show_error_dialog:
                QMessageBox.warning(self, tr("msg.settings_warning.title"), msg)
            return False

        self.config_panel.update_settings(self._settings)
        self._settings.language = get_language()
        try:
            self._settings.save(self._settings_path)
            return True
        except Exception as exc:
            err_msg = tr(
                "msg.settings_save_error.body",
                path=self._settings_path,
                error=exc,
            )
            self._append_log(tr("log.error_prefix", msg=err_msg))
            if show_error_dialog:
                QMessageBox.warning(self, tr("msg.settings_save_error.title"), err_msg)
            return False

    def _on_language_changed(self):
        lang = self.cmb_language.currentData()
        if not lang or lang == get_language():
            return
        set_language(lang)
        self.retranslate_ui()
        # 即时持久化语言选择，同时保留当前面板上的所有用户输入值
        self._save_settings_safely(show_error_dialog=True)

    # ==================================================================
    # 采集流程控制
    # ==================================================================

    def _on_capture_requested(self, config: dict):
        """配置面板发出采集请求。"""
        # 防止重复点击或正在关闭时重入
        if self._worker is not None or self._close_pending:
            return

        # 1) 校验 TI 运行文件、输入路径与时长（主窗口可无硬件启动，点击采集时检查）
        missing_ti = [
            name for name in self.REQUIRED_TI_BINARIES
            if not (self._bin_dir / name).is_file()
        ]
        if missing_ti:
            missing_list = "\n".join(f"  - {name}" for name in missing_ti)
            QMessageBox.critical(
                self,
                tr("msg.missing_ti_binaries.title"),
                tr(
                    "msg.missing_ti_binaries.body",
                    files=missing_list,
                    bin_dir=self._bin_dir,
                ),
            )
            return

        chirp_raw = config.get("chirp_config", "").strip()
        if not chirp_raw:
            QMessageBox.critical(
                self,
                tr("msg.config_error.title"),
                tr("msg.missing_chirp_cfg", path=""),
            )
            return
        chirp_path = resolve_project_path(chirp_raw, base_dir=self._base_dir)
        if not chirp_path.is_file():
            QMessageBox.critical(
                self,
                tr("msg.config_error.title"),
                tr("msg.missing_chirp_cfg", path=chirp_path),
            )
            return

        output_raw = config.get("adc_data_file", "").strip()
        if not output_raw:
            QMessageBox.critical(
                self,
                tr("msg.config_error.title"),
                tr("msg.missing_output_file"),
            )
            return

        if config["capture_stop_mode"] == STOP_MODE_DURATION and config.get("duration_sec", 0) <= 0:
            QMessageBox.critical(
                self,
                tr("msg.config_error.title"),
                tr("msg.invalid_duration"),
            )
            return

        # 2) 保存设置（若 configs/settings.json 不可写则明确提示，但不静默改存别处）
        self._save_settings_safely(show_error_dialog=True)

        # 3) 确定 JSON 模板
        json_override = config.get("json_config_override", "").strip()
        if json_override:
            json_template = resolve_project_path(json_override, base_dir=self._base_dir)
            if not json_template.is_file():
                QMessageBox.critical(
                    self,
                    tr("msg.json_error.title"),
                    tr("msg.missing_custom_json", path=json_template),
                )
                return
        else:
            json_template = resolve_default_json_template(
                config["device_type"], self._configs_dir
            )
            if not json_template.is_file():
                expected = "\n".join(
                    f"  - {name}" for name in get_expected_json_templates(config["device_type"])
                )
                QMessageBox.critical(
                    self,
                    tr("msg.json_error.title"),
                    tr(
                        "msg.missing_default_json",
                        device=config["device_type"],
                        configs_dir=self._configs_dir,
                        templates=expected,
                    ),
                )
                return

        json_output = self._configs_dir / "datacard_current.json"

        # 4) 解析输出路径，自动编号防覆盖
        adc_path = resolve_project_path(output_raw, base_dir=self._base_dir)
        adc_path.parent.mkdir(parents=True, exist_ok=True)
        file_base = str(adc_path.parent)
        base_prefix = adc_path.stem

        file_prefix = base_prefix
        idx = 0
        while (adc_path.parent / f"{file_prefix}_Raw_0.bin").exists():
            idx += 1
            file_prefix = f"{base_prefix}_{idx}"

        # 5) 修补 JSON 配置文件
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
            QMessageBox.critical(self, tr("msg.json_error.title"), str(e))
            return

        # 6) 组装 worker 配置
        device_cfg = DEVICE_MAP[config["device_type"]]
        worker_config = {
            "json_config": str(json_output),
            "capture_stop_mode": config["capture_stop_mode"],
            "com_port": config["com_port"],
            "chirp_cfg": str(chirp_path),
            "uart_baudrate": config["uart_baudrate"],
            "device_type": config["device_type"],
            "low_power": device_cfg.low_power,
            "duration_sec": config.get("duration_sec", 5),
            "bin_dir": str(self._bin_dir),
            "language": get_language(),
        }

        # 7) 启动 worker
        self._start_worker(worker_config, config["capture_stop_mode"])

    def _start_worker(self, config: dict, stop_mode: str):
        self._active_stop_mode = stop_mode
        worker = CaptureWorker(config, parent=self)
        self._worker = worker

        worker.log.connect(self._append_log)
        worker.error.connect(self._on_worker_error)
        worker.step_changed.connect(self.status_bar.showMessage)
        worker.capture_result.connect(self._on_capture_result)
        # 仅在原生 QThread.finished() 触发后恢复控件并释放线程引用
        worker.finished.connect(self._on_worker_thread_finished)

        # 先锁定 UI 再启动线程，避免极快退出时的状态竞态
        self.cmb_language.setEnabled(False)
        self.config_panel.set_controls_enabled(False)
        self.btn_cancel.setEnabled(True)

        if stop_mode == STOP_MODE_INFINITE:
            self.btn_cancel.setText(tr("btn.stop_recording"))
        else:
            self.btn_cancel.setText(tr("btn.cancel_capture"))

        self._append_log(tr("log.capture_start"))
        worker.start()

    def _request_worker_stop(self):
        """按当前模式请求 worker 停止或取消。"""
        if self._worker is None or not self._worker.isRunning():
            return
        stop_mode = self._worker.cfg.get("capture_stop_mode", STOP_MODE_INFINITE)
        if stop_mode == STOP_MODE_INFINITE:
            self._worker.request_stop()
        else:
            self._worker.cancel()

    def _on_cancel(self):
        if self._worker is None or not self._worker.isRunning():
            return
        self._request_worker_stop()
        self.btn_cancel.setEnabled(False)

    def _on_worker_error(self, msg: str):
        self._append_log(tr("log.error_prefix", msg=msg))

    def _on_capture_result(self, status: str, summary: str):
        """按稳定的采集结果状态更新日志与状态栏，不提前释放运行中的线程。"""
        if status == RESULT_INTERRUPTED:
            self._append_log(tr("log.result.interrupted", summary=summary))
            self._idle_status_key = "status.interrupted"
        elif status == RESULT_SUCCESS:
            self._append_log(tr("log.result.success", summary=summary))
            self._idle_status_key = "status.ready"
        else:
            self._append_log(tr("log.result.failed", summary=summary))
            self._idle_status_key = "status.failed"

        self._append_log(tr("log.capture_end") + "\n")
        self.status_bar.showMessage(tr(self._idle_status_key))

    def _on_worker_thread_finished(self):
        """原生 QThread.finished() 槽：确认线程实际退出后恢复控件并清理引用。"""
        sender = self.sender()
        worker = self._worker
        if sender is not None and worker is not None and sender is not worker:
            return

        self._close_timer.stop()

        if worker is not None:
            worker.wait(0)
            worker.deleteLater()
            self._worker = None

        self.cmb_language.setEnabled(True)
        self.config_panel.set_controls_enabled(True)
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.setText(tr("btn.cancel_capture"))
        self.status_bar.showMessage(tr(self._idle_status_key))

        if self._close_pending:
            self._close_pending = False
            self.close()

    def _on_close_wait_timeout(self):
        """关闭窗口等待线程退出超时：保持界面响应，不强制 terminate 线程。"""
        if self._worker is not None and self._worker.isRunning():
            self._append_log(tr("log.close_timeout"))
            self.status_bar.showMessage(tr("status.closing_wait"))

    # ==================================================================
    # 工具方法
    # ==================================================================

    def _append_log(self, msg: str):
        self.log_view.appendPlainText(msg.rstrip("\n"))

    def _on_clear_cli_log(self):
        """清除 DCA1000 CLI 生成的日志文件 CLI_LogFile.txt"""
        cli_log_path = self._bin_dir / "CLI_LogFile.txt"
        try:
            if cli_log_path.exists():
                cli_log_path.write_text("", encoding="utf-8")
                self._append_log(tr("log.cli_log_cleared", name=cli_log_path.name))
            else:
                self._append_log(tr("log.cli_log_missing", name=cli_log_path.name))
        except Exception as e:
            QMessageBox.warning(
                self,
                tr("msg.clear_cli_failed.title"),
                tr("msg.clear_cli_failed.body", error=e),
            )

    def _on_save_log(self):
        """将当前日志内容保存为 .txt 文件"""
        default_name = f"capture_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        save_path, _ = QFileDialog.getSaveFileName(
            self,
            tr("dialog.save_log.title"),
            str(self._base_dir / default_name),
            tr("dialog.save_log.filter"),
        )
        if not save_path:
            return

        try:
            log_content = self.log_view.toPlainText()
            Path(save_path).write_text(log_content, encoding="utf-8")
            self._append_log(tr("log.log_saved", path=save_path))
        except Exception as e:
            QMessageBox.warning(
                self,
                tr("msg.save_log_failed.title"),
                tr("msg.save_log_failed.body", error=e),
            )

    def closeEvent(self, event):
        """窗口关闭时若采集线程仍在运行，延迟关闭直至线程安全退出。

        不忽略 wait 返回值，不强制 terminate QThread，也不长时间同步阻塞 UI 事件循环。
        """
        if self._worker is not None and self._worker.isRunning():
            event.ignore()
            if not self._close_pending:
                self._close_pending = True
                self.btn_cancel.setEnabled(False)
                self._append_log(tr("log.close_wait"))
                self.status_bar.showMessage(tr("status.closing_wait"))
                self._request_worker_stop()
                self._close_timer.start(self._close_timeout_ms)
            return

        self._close_timer.stop()
        event.accept()
