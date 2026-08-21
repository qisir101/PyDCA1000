"""
配置面板组件 — 保持与原 MATLAB GUI 类似的输入控件。
"""

from PySide6.QtWidgets import (
    QWidget, QLabel, QComboBox, QLineEdit, QPushButton,
    QHBoxLayout, QVBoxLayout, QFormLayout, QFileDialog, QGroupBox,
    QSpinBox, QListView, QStackedWidget,
)
from PySide6.QtCore import Signal

from src.core.settings_manager import AppSettings
from src.core.device_config import DEVICE_MAP

STOP_MODE_MAP = {
    "不限时 (手动停止)": "infinite",
    "按时长": "duration",
}

STOP_MODE_REVERSE = {v: k for k, v in STOP_MODE_MAP.items()}


class ConfigPanel(QWidget):
    """采集参数配置面板。"""

    capture_requested = Signal(dict)

    def __init__(self, settings: AppSettings, parent=None):
        super().__init__(parent)
        self._settings = settings
        self._setup_ui()
        self._load_settings()

    # ------------------------------------------------------------------
    # UI 构建
    # ------------------------------------------------------------------

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        # ---- 设备与连接 ----
        gb_dev = QGroupBox("设备与连接")
        form_dev = QFormLayout(gb_dev)

        self.cmb_com = QComboBox()
        self.cmb_com.addItems([f"COM{i}" for i in range(1, 101)])
        view = QListView()
        self.cmb_com.setView(view)
        self.cmb_com.setMaxVisibleItems(10)
        self.cmb_com.setStyleSheet("QComboBox { combobox-popup: 0; }")

        self.cmb_device = QComboBox()
        self.cmb_device.addItems(list(DEVICE_MAP.keys()))

        form_dev.addRow("配置 COM 口:", self.cmb_com)
        form_dev.addRow("设备型号:", self.cmb_device)

        # ---- 网络设置 ----
        gb_net = QGroupBox("DCA1000 网络设置")
        form_net = QFormLayout(gb_net)

        self.le_system_ip = QLineEdit()
        self.le_dca1000_ip = QLineEdit()
        form_net.addRow("本机 IP:", self.le_system_ip)
        form_net.addRow("DCA1000 IP:", self.le_dca1000_ip)

        # ---- DCA1000 配置 ----
        gb_dca = QGroupBox("DCA1000 配置")
        form_dca = QFormLayout(gb_dca)

        json_row = QHBoxLayout()
        self.le_json_config = QLineEdit()
        self.le_json_config.setPlaceholderText("留空则使用设备默认模板")
        self.le_json_config.setMinimumWidth(280)
        btn_browse_json = QPushButton("...")
        btn_browse_json.setFixedWidth(40)
        btn_browse_json.clicked.connect(self._browse_json_config)
        json_row.addWidget(self.le_json_config)
        json_row.addWidget(btn_browse_json)
        form_dca.addRow("自定义 JSON:", json_row)

        # ---- 采集配置 ----
        gb_cap = QGroupBox("采集配置")
        form_cap = QFormLayout(gb_cap)

        # Chirp 配置文件行
        cfg_row = QHBoxLayout()
        self.le_chirp_cfg = QLineEdit()
        self.le_chirp_cfg.setMinimumWidth(280)
        btn_browse_cfg = QPushButton("...")
        btn_browse_cfg.setFixedWidth(40)
        btn_browse_cfg.clicked.connect(self._browse_chirp_cfg)
        cfg_row.addWidget(self.le_chirp_cfg)
        cfg_row.addWidget(btn_browse_cfg)

        # 输出数据文件行
        out_row = QHBoxLayout()
        self.le_output_file = QLineEdit()
        self.le_output_file.setMinimumWidth(280)
        btn_browse_out = QPushButton("...")
        btn_browse_out.setFixedWidth(40)
        btn_browse_out.clicked.connect(self._browse_output_file)
        out_row.addWidget(self.le_output_file)
        out_row.addWidget(btn_browse_out)

        form_cap.addRow("Chirp 配置文件:", cfg_row)
        form_cap.addRow("输出数据文件:", out_row)

        # ---- 录制模式 ----
        gb_mode = QGroupBox("录制模式")
        form_mode = QFormLayout(gb_mode)

        self.cmb_stop_mode = QComboBox()
        self.cmb_stop_mode.addItems(list(STOP_MODE_MAP.keys()))
        self.cmb_stop_mode.currentIndexChanged.connect(self._on_stop_mode_changed)
        form_mode.addRow("停止方式:", self.cmb_stop_mode)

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
        self.sb_dur_h.setSuffix(" 时")
        self.sb_dur_m = QSpinBox()
        self.sb_dur_m.setRange(0, 59)
        self.sb_dur_m.setSuffix(" 分")
        self.sb_dur_s = QSpinBox()
        self.sb_dur_s.setRange(0, 59)
        self.sb_dur_s.setValue(5)
        self.sb_dur_s.setSuffix(" 秒")
        dur_row.addWidget(self.sb_dur_h)
        dur_row.addWidget(self.sb_dur_m)
        dur_row.addWidget(self.sb_dur_s)
        dur_layout.addRow("录制时长:", dur_row)
        self.stack_mode.addWidget(page_duration)

        form_mode.addRow(self.stack_mode)

        # ---- 操作按钮 ----
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self.btn_go = QPushButton("Go!")
        self.btn_go.setFixedSize(80, 36)
        self.btn_go.setStyleSheet("QPushButton { font-weight: bold; font-size: 14px; }")
        self.btn_go.clicked.connect(self._on_go)
        btn_row.addWidget(self.btn_go)

        # ---- 组装 ----
        layout.addWidget(gb_dev)
        layout.addWidget(gb_net)
        layout.addWidget(gb_dca)
        layout.addWidget(gb_cap)
        layout.addWidget(gb_mode)
        layout.addLayout(btn_row)
        layout.addStretch()

    # ------------------------------------------------------------------
    # 数据流
    # ------------------------------------------------------------------

    def _load_settings(self):
        s = self._settings
        self.cmb_com.setCurrentIndex(max(0, s.com_port - 1))
        if s.device_type in DEVICE_MAP:
            self.cmb_device.setCurrentText(s.device_type)
        self.le_chirp_cfg.setText(s.chirp_config)
        self.le_output_file.setText(s.adc_data_file)
        self.le_system_ip.setText(s.system_ip)
        self.le_dca1000_ip.setText(s.dca1000_ip)
        self.le_json_config.setText(s.json_config_override)

        # 录制模式
        mode_text = STOP_MODE_REVERSE.get(s.capture_stop_mode, "不限时 (手动停止)")
        self.cmb_stop_mode.setCurrentText(mode_text)
        total_sec = s.duration_sec
        self.sb_dur_h.setValue(total_sec // 3600)
        self.sb_dur_m.setValue((total_sec % 3600) // 60)
        self.sb_dur_s.setValue(total_sec % 60)
        self._on_stop_mode_changed()

    def _collect_config(self) -> dict:
        stop_mode_text = self.cmb_stop_mode.currentText()
        capture_stop_mode = STOP_MODE_MAP.get(stop_mode_text, "infinite")

        return {
            "com_port": int(self.cmb_com.currentText().replace("COM", "")),
            "device_type": self.cmb_device.currentText(),
            "chirp_config": self.le_chirp_cfg.text().strip(),
            "adc_data_file": self.le_output_file.text().strip(),
            "system_ip": self.le_system_ip.text().strip(),
            "dca1000_ip": self.le_dca1000_ip.text().strip(),
            "uart_baudrate": 115200,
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

    def _browse_chirp_cfg(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择 Chirp 配置文件", self.le_chirp_cfg.text(),
            "CFG 文件 (*.cfg);;所有文件 (*)"
        )
        if path:
            self.le_chirp_cfg.setText(path)

    def _browse_output_file(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "选择输出数据文件", self.le_output_file.text(),
            "BIN 文件 (*.bin);;所有文件 (*)"
        )
        if path:
            self.le_output_file.setText(path)

    def _browse_json_config(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择 DCA1000 JSON 配置文件", self.le_json_config.text(),
            "JSON 文件 (*.json);;所有文件 (*)"
        )
        if path:
            self.le_json_config.setText(path)

    def _on_stop_mode_changed(self):
        """切换录制模式时更新 QStackedWidget 页面。"""
        idx = self.cmb_stop_mode.currentIndex()
        self.stack_mode.setCurrentIndex(idx)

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
        self.le_output_file.setEnabled(enabled)
        self.le_system_ip.setEnabled(enabled)
        self.le_dca1000_ip.setEnabled(enabled)
        self.le_json_config.setEnabled(enabled)
        self.cmb_stop_mode.setEnabled(enabled)
        self.sb_dur_h.setEnabled(enabled)
        self.sb_dur_m.setEnabled(enabled)
        self.sb_dur_s.setEnabled(enabled)
