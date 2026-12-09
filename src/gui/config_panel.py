"""
配置面板组件 — 保持与原 MATLAB GUI 类似的输入控件，支持中英文即时切换。
"""

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from src.core.device_config import DEVICE_MAP
from src.core.paths import get_app_base_dir, get_configs_dir, get_data_dir, resolve_project_path
from src.core.settings_manager import AppSettings
from src.i18n import tr

STOP_MODE_INFINITE = "infinite"
STOP_MODE_DURATION = "duration"


class ConfigPanel(QWidget):
    """采集参数配置面板。"""

    capture_requested = Signal(dict)

    def __init__(self, settings: AppSettings, base_dir: Path | None = None, parent=None):
        super().__init__(parent)
        self._settings = settings
        self._base_dir = base_dir or get_app_base_dir()
        self._setup_ui()
        self.retranslate_ui()
        self._load_settings()

    # ------------------------------------------------------------------
    # UI 构建
    # ------------------------------------------------------------------

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        # ---- 设备与连接 ----
        self.gb_dev = QGroupBox()
        form_dev = QFormLayout(self.gb_dev)

        self.cmb_com = QComboBox()
        self.cmb_com.addItems([f"COM{i}" for i in range(1, 101)])
        view = QListView()
        self.cmb_com.setView(view)
        self.cmb_com.setMaxVisibleItems(10)
        self.cmb_com.setStyleSheet("QComboBox { combobox-popup: 0; }")

        self.cmb_device = QComboBox()
        self.cmb_device.addItems(list(DEVICE_MAP.keys()))

        self.lbl_com = QLabel()
        self.lbl_device = QLabel()
        form_dev.addRow(self.lbl_com, self.cmb_com)
        form_dev.addRow(self.lbl_device, self.cmb_device)

        # ---- 网络设置 ----
        self.gb_net = QGroupBox()
        form_net = QFormLayout(self.gb_net)

        self.le_system_ip = QLineEdit()
        self.le_dca1000_ip = QLineEdit()
        self.lbl_system_ip = QLabel()
        self.lbl_dca1000_ip = QLabel()
        form_net.addRow(self.lbl_system_ip, self.le_system_ip)
        form_net.addRow(self.lbl_dca1000_ip, self.le_dca1000_ip)

        # ---- DCA1000 配置 ----
        self.gb_dca = QGroupBox()
        form_dca = QFormLayout(self.gb_dca)

        json_row = QHBoxLayout()
        self.le_json_config = QLineEdit()
        self.le_json_config.setMinimumWidth(280)
        self.btn_browse_json = QPushButton("...")
        self.btn_browse_json.setFixedWidth(40)
        self.btn_browse_json.clicked.connect(self._browse_json_config)
        json_row.addWidget(self.le_json_config)
        json_row.addWidget(self.btn_browse_json)
        self.lbl_custom_json = QLabel()
        form_dca.addRow(self.lbl_custom_json, json_row)

        # ---- 采集配置 ----
        self.gb_cap = QGroupBox()
        form_cap = QFormLayout(self.gb_cap)

        # Chirp 配置文件行
        cfg_row = QHBoxLayout()
        self.le_chirp_cfg = QLineEdit()
        self.le_chirp_cfg.setMinimumWidth(280)
        self.btn_browse_cfg = QPushButton("...")
        self.btn_browse_cfg.setFixedWidth(40)
        self.btn_browse_cfg.clicked.connect(self._browse_chirp_cfg)
        cfg_row.addWidget(self.le_chirp_cfg)
        cfg_row.addWidget(self.btn_browse_cfg)

        # 输出数据文件行
        out_row = QHBoxLayout()
        self.le_output_file = QLineEdit()
        self.le_output_file.setMinimumWidth(280)
        self.btn_browse_out = QPushButton("...")
        self.btn_browse_out.setFixedWidth(40)
        self.btn_browse_out.clicked.connect(self._browse_output_file)
        out_row.addWidget(self.le_output_file)
        out_row.addWidget(self.btn_browse_out)

        self.lbl_chirp_cfg = QLabel()
        self.lbl_output_file = QLabel()
        form_cap.addRow(self.lbl_chirp_cfg, cfg_row)
        form_cap.addRow(self.lbl_output_file, out_row)

        # ---- 录制模式 ----
        self.gb_mode = QGroupBox()
        form_mode = QFormLayout(self.gb_mode)

        self.cmb_stop_mode = QComboBox()
        self.cmb_stop_mode.addItem("", STOP_MODE_INFINITE)
        self.cmb_stop_mode.addItem("", STOP_MODE_DURATION)
        self.cmb_stop_mode.currentIndexChanged.connect(self._on_stop_mode_changed)
        self.lbl_stop_mode = QLabel()
        form_mode.addRow(self.lbl_stop_mode, self.cmb_stop_mode)

        # 条件输入控件 (用 QStackedWidget 切换)
        self.stack_mode = QStackedWidget()

        # Page 0: infinite — 无额外参数
        page_infinite = QWidget()
        self.stack_mode.addWidget(page_infinite)

        # Page 1: duration — 按时长 (时/分/秒)
        page_duration = QWidget()
        dur_layout = QFormLayout(page_duration)
        dur_layout.setContentsMargins(0, 0, 0, 0)
        dur_row = QHBoxLayout()
        self.sb_dur_h = QSpinBox()
        self.sb_dur_h.setRange(0, 23)
        self.sb_dur_m = QSpinBox()
        self.sb_dur_m.setRange(0, 59)
        self.sb_dur_s = QSpinBox()
        self.sb_dur_s.setRange(0, 59)
        self.sb_dur_s.setValue(5)
        dur_row.addWidget(self.sb_dur_h)
        dur_row.addWidget(self.sb_dur_m)
        dur_row.addWidget(self.sb_dur_s)
        self.lbl_duration = QLabel()
        dur_layout.addRow(self.lbl_duration, dur_row)
        self.stack_mode.addWidget(page_duration)

        form_mode.addRow(self.stack_mode)

        # ---- 操作按钮 ----
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self.btn_go = QPushButton()
        self.btn_go.setMinimumSize(116, 36)
        self.btn_go.setStyleSheet("QPushButton { font-weight: bold; font-size: 13px; padding: 0 12px; }")
        self.btn_go.clicked.connect(self._on_go)
        btn_row.addWidget(self.btn_go)

        # ---- 组装 ----
        layout.addWidget(self.gb_dev)
        layout.addWidget(self.gb_net)
        layout.addWidget(self.gb_dca)
        layout.addWidget(self.gb_cap)
        layout.addWidget(self.gb_mode)
        layout.addLayout(btn_row)
        layout.addStretch()

    def retranslate_ui(self):
        """即时刷新面板所有可翻译文本，保持用户输入与当前选择不变。"""
        self.gb_dev.setTitle(tr("group.device"))
        self.gb_net.setTitle(tr("group.network"))
        self.gb_dca.setTitle(tr("group.dca_config"))
        self.gb_cap.setTitle(tr("group.capture"))
        self.gb_mode.setTitle(tr("group.mode"))

        self.lbl_com.setText(tr("label.com_port"))
        self.lbl_device.setText(tr("label.device_type"))
        self.lbl_system_ip.setText(tr("label.system_ip"))
        self.lbl_dca1000_ip.setText(tr("label.dca1000_ip"))
        self.lbl_custom_json.setText(tr("label.custom_json"))
        self.lbl_chirp_cfg.setText(tr("label.chirp_cfg"))
        self.lbl_output_file.setText(tr("label.output_file"))
        self.lbl_stop_mode.setText(tr("label.stop_mode"))
        self.lbl_duration.setText(tr("label.duration"))

        self.le_json_config.setPlaceholderText(tr("placeholder.custom_json"))

        # 更新停止模式下拉框文本，不改变 userData 与当前索引
        inf_idx = self.cmb_stop_mode.findData(STOP_MODE_INFINITE)
        if inf_idx >= 0:
            self.cmb_stop_mode.setItemText(inf_idx, tr("mode.infinite"))
        dur_idx = self.cmb_stop_mode.findData(STOP_MODE_DURATION)
        if dur_idx >= 0:
            self.cmb_stop_mode.setItemText(dur_idx, tr("mode.duration"))

        self.sb_dur_h.setSuffix(tr("suffix.hour"))
        self.sb_dur_m.setSuffix(tr("suffix.minute"))
        self.sb_dur_s.setSuffix(tr("suffix.second"))

        self.btn_go.setText(tr("btn.start_capture"))

    # ------------------------------------------------------------------
    # 数据流
    # ------------------------------------------------------------------

    def _load_settings(self):
        s = self._settings
        self.cmb_com.setCurrentIndex(max(0, min(99, s.com_port - 1)))
        if s.device_type in DEVICE_MAP:
            self.cmb_device.setCurrentText(s.device_type)
        self.le_chirp_cfg.setText(s.chirp_config)
        self.le_output_file.setText(s.adc_data_file)
        self.le_system_ip.setText(s.system_ip)
        self.le_dca1000_ip.setText(s.dca1000_ip)
        self.le_json_config.setText(s.json_config_override)

        # 录制模式（按稳定的 userData 定位）
        mode_idx = self.cmb_stop_mode.findData(s.capture_stop_mode)
        if mode_idx < 0:
            mode_idx = self.cmb_stop_mode.findData(STOP_MODE_INFINITE)
        self.cmb_stop_mode.setCurrentIndex(max(0, mode_idx))

        total_sec = max(0, int(s.duration_sec))
        self.sb_dur_h.setValue(min(23, total_sec // 3600))
        self.sb_dur_m.setValue((total_sec % 3600) // 60)
        self.sb_dur_s.setValue(total_sec % 60)
        self._on_stop_mode_changed()

    def _collect_config(self) -> dict:
        capture_stop_mode = self.cmb_stop_mode.currentData() or STOP_MODE_INFINITE

        return {
            "com_port": int(self.cmb_com.currentText().replace("COM", "")),
            "device_type": self.cmb_device.currentText(),
            "chirp_config": self.le_chirp_cfg.text().strip(),
            "adc_data_file": self.le_output_file.text().strip(),
            "system_ip": self.le_system_ip.text().strip(),
            "dca1000_ip": self.le_dca1000_ip.text().strip(),
            "uart_baudrate": self._settings.uart_baudrate or 115200,
            "json_config_override": self.le_json_config.text().strip(),
            "capture_stop_mode": capture_stop_mode,
            "duration_sec": (
                self.sb_dur_h.value() * 3600
                + self.sb_dur_m.value() * 60
                + self.sb_dur_s.value()
            ),
        }

    def update_settings(self, settings: AppSettings):
        d = self._collect_config()
        settings.com_port = d["com_port"]
        settings.device_type = d["device_type"]
        settings.chirp_config = d["chirp_config"]
        settings.adc_data_file = d["adc_data_file"]
        settings.system_ip = d["system_ip"]
        settings.dca1000_ip = d["dca1000_ip"]
        settings.json_config_override = d["json_config_override"]
        settings.capture_stop_mode = d["capture_stop_mode"]
        settings.duration_sec = d["duration_sec"]

    # ------------------------------------------------------------------
    # 槽函数
    # ------------------------------------------------------------------

    def _initial_dialog_path(self, current_text: str, default_dir: Path) -> str:
        """计算文件选择对话框的初始目录，不依赖进程当前工作目录。"""
        text = current_text.strip()
        if text:
            resolved = resolve_project_path(text, base_dir=self._base_dir)
            if resolved.exists():
                return str(resolved)
            if resolved.parent.exists():
                return str(resolved.parent)
        return str(default_dir)

    def _browse_chirp_cfg(self):
        start_dir = self._initial_dialog_path(
            self.le_chirp_cfg.text(), get_configs_dir(self._base_dir)
        )
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("dialog.select_chirp.title"),
            start_dir,
            tr("dialog.select_chirp.filter"),
        )
        if path:
            self.le_chirp_cfg.setText(path)

    def _browse_output_file(self):
        start_dir = self._initial_dialog_path(
            self.le_output_file.text(), get_data_dir(self._base_dir)
        )
        path, _ = QFileDialog.getSaveFileName(
            self,
            tr("dialog.select_output.title"),
            start_dir,
            tr("dialog.select_output.filter"),
        )
        if path:
            self.le_output_file.setText(path)

    def _browse_json_config(self):
        start_dir = self._initial_dialog_path(
            self.le_json_config.text(), get_configs_dir(self._base_dir)
        )
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("dialog.select_json.title"),
            start_dir,
            tr("dialog.select_json.filter"),
        )
        if path:
            self.le_json_config.setText(path)

    def _on_stop_mode_changed(self):
        """切换录制模式时更新 QStackedWidget 页面。"""
        mode = self.cmb_stop_mode.currentData()
        self.stack_mode.setCurrentIndex(1 if mode == STOP_MODE_DURATION else 0)

    def _on_go(self):
        cfg = self._collect_config()
        self.capture_requested.emit(cfg)

    # ------------------------------------------------------------------
    # 公共方法
    # ------------------------------------------------------------------

    def set_controls_enabled(self, enabled: bool):
        self.btn_go.setEnabled(enabled)
        self.cmb_com.setEnabled(enabled)
        self.cmb_device.setEnabled(enabled)
        self.le_chirp_cfg.setEnabled(enabled)
        self.btn_browse_cfg.setEnabled(enabled)
        self.le_output_file.setEnabled(enabled)
        self.btn_browse_out.setEnabled(enabled)
        self.le_system_ip.setEnabled(enabled)
        self.le_dca1000_ip.setEnabled(enabled)
        self.le_json_config.setEnabled(enabled)
        self.btn_browse_json.setEnabled(enabled)
        self.cmb_stop_mode.setEnabled(enabled)
        self.sb_dur_h.setEnabled(enabled)
        self.sb_dur_m.setEnabled(enabled)
        self.sb_dur_s.setEnabled(enabled)
