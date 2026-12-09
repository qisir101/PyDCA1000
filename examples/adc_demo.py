"""
PyDCA1000 独立 ADC 解析演示入口（用于打包为 ADC_Demo.exe 或直接从源码运行）。
Standalone thin GUI launcher for ADC parsing demo (`ADC_Demo.exe` or source run).

职责说明 / Scope:
- 仅提供极简中英文对话框，用于选择操作、文件与 RX/Frame/Chirp 索引，
  直接调用 `examples/generate_synthetic_adc.py` 与 `examples/parse_adc_data.py`。
- 不复制任何解码、合成或绘图实现；不依赖 TI CLI、DLL 或雷达硬件。
- 仅适用于 `IWR6843ISK-ODS_demo.cfg` + `DCA1000EVM_demo.json` 固定 QIQI 配置。
"""

from __future__ import annotations

import sys
from pathlib import Path

# 确保源码运行和 PyInstaller frozen 运行下均可找到项目与示例模块
_THIS_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _THIS_DIR.parent
for _p in (str(_REPO_ROOT), str(_THIS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from PySide6.QtCore import QLocale, Qt
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

# 在加载 pyplot 前显式选择 QtAgg 后端，确保 PyInstaller 冻结环境下交互式图窗正常弹出
import matplotlib

matplotlib.use("QtAgg")

from generate_synthetic_adc import generate_adc
from parse_adc_data import (
    DEFAULT_MAX_DURATION_S,
    NUM_CHIRPS_PER_FRAME,
    NUM_RX,
    load_adc_bin,
    plot_if_signal,
)
from src.core.paths import (
    get_app_base_dir,
    get_data_dir,
    get_legacy_settings_path,
    get_settings_path,
)
from src.core.settings_manager import load_or_migrate_settings
from src.i18n import (
    LANG_EN_US,
    LANG_ZH_CN,
    SUPPORTED_LANGUAGES,
    resolve_initial_language,
)

_TEXTS: dict[str, dict[str, str]] = {
    LANG_ZH_CN: {
        "title": "PyDCA1000 — ADC 解析演示",
        "lang_label": "语言:",
        "notice": (
            "本演示仅适用于 IWR6843ISK-ODS_demo.cfg + DCA1000EVM_demo.json 的固定 QIQI 配置\n"
            "（4 RX / 1 TX / 256 采样点 / 5 MHz / 16 Chirps/帧 / 50 ms 帧周期 / int16 小端），\n"
            "默认读取前 10 秒（最多 200 帧）并绘制四子图 IF 信号。无需连接雷达硬件。"
        ),
        "group_params": "绘图索引参数",
        "lbl_rx": "RX 通道索引 (0-3):",
        "lbl_frame": "局部图 Frame 索引:",
        "lbl_chirp": "局部图 Chirp 索引 (0-15):",
        "btn_gen_plot": "生成 15s 模拟 BIN 并解析绘图",
        "btn_open_plot": "选择已有 BIN 文件并解析绘图",
        "btn_close": "关闭",
        "status_ready": "就绪 — 数据目录: {data_dir}",
        "status_generated": "已生成模拟文件并完成解析: {path}",
        "status_parsed": "解析完成: {path}（{frames} 帧，{dur:.3f} s）",
        "overwrite_title": "文件已存在",
        "overwrite_body": (
            "模拟数据文件已存在：\n{path}\n\n"
            "为避免误覆盖真实采集数据，请选择操作："
        ),
        "btn_choose_new": "另存为新文件名",
        "btn_overwrite": "确认覆盖",
        "btn_cancel": "取消",
        "save_synth_title": "选择模拟 BIN 保存路径",
        "open_bin_title": "选择原始 ADC BIN 文件",
        "bin_filter": "BIN 文件 (*.bin);;所有文件 (*)",
        "err_title": "解析或绘图错误",
        "err_gen_title": "生成模拟数据失败",
        "short_notice": "提示：文件不足 10 秒，已加载全部 {frames} 个完整帧（{dur:.3f} s）。",
        "trailing_notice": "提示：文件末尾有 {bytes} 字节不完整数据，未补零。",
    },
    LANG_EN_US: {
        "title": "PyDCA1000 — ADC Parser Demo",
        "lang_label": "Language:",
        "notice": (
            "This demo applies only to the fixed QIQI layout of IWR6843ISK-ODS_demo.cfg +\n"
            "DCA1000EVM_demo.json (4 RX / 1 TX / 256 samples / 5 MHz / 16 chirps/frame / 50 ms / int16 LE).\n"
            "Reads the first 10 s (up to 200 frames) and plots a 4-subplot IF figure. No hardware required."
        ),
        "group_params": "Plot Index Parameters",
        "lbl_rx": "RX Channel Index (0-3):",
        "lbl_frame": "Detail Frame Index:",
        "lbl_chirp": "Detail Chirp Index (0-15):",
        "btn_gen_plot": "Generate 15 s Synthetic BIN && Plot",
        "btn_open_plot": "Open Existing BIN File && Plot",
        "btn_close": "Close",
        "status_ready": "Ready — Data directory: {data_dir}",
        "status_generated": "Generated synthetic BIN and plotted: {path}",
        "status_parsed": "Parsed: {path} ({frames} frames, {dur:.3f} s)",
        "overwrite_title": "File Already Exists",
        "overwrite_body": (
            "The synthetic BIN file already exists:\n{path}\n\n"
            "To avoid accidentally overwriting real recordings, choose an action:"
        ),
        "btn_choose_new": "Choose New Filename",
        "btn_overwrite": "Overwrite Existing",
        "btn_cancel": "Cancel",
        "save_synth_title": "Save Synthetic BIN As",
        "open_bin_title": "Select Raw ADC BIN File",
        "bin_filter": "BIN Files (*.bin);;All Files (*)",
        "err_title": "Parse or Plot Error",
        "err_gen_title": "Synthetic Generation Failed",
        "short_notice": "Notice: recording shorter than 10 s; loaded all {frames} complete frames ({dur:.3f} s).",
        "trailing_notice": "Notice: ignored {bytes} trailing incomplete bytes (not zero-padded).",
    },
}


class AdcDemoDialog(QDialog):
    """独立 ADC 解析与合成数据演示极简对话框。"""

    def __init__(self, base_dir: Path | None = None, parent=None):
        super().__init__(parent)
        self._base_dir = (base_dir or get_app_base_dir()).resolve()
        self._data_dir = get_data_dir(self._base_dir)
        self._data_dir.mkdir(parents=True, exist_ok=True)

        # 读取项目语言配置作为默认语言（不写入 settings.json，保持只读无副作用）
        load_res = load_or_migrate_settings(
            settings_path=get_settings_path(self._base_dir),
            legacy_path=get_legacy_settings_path(self._base_dir),
            base_dir=self._base_dir,
        )
        self._lang = resolve_initial_language(
            load_res.settings.language,
            qt_locale_name=QLocale.system().name(),
        )

        self.setMinimumWidth(560)
        self._setup_ui()
        self._retranslate_ui()

    def _t(self, key: str, **kwargs) -> str:
        tpl = _TEXTS.get(self._lang, _TEXTS[LANG_ZH_CN]).get(key, key)
        return tpl.format(**kwargs) if kwargs else tpl

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        # 顶部右侧语言切换
        top_row = QHBoxLayout()
        top_row.addStretch()
        self.lbl_lang = QLabel()
        self.cmb_lang = QComboBox()
        for code, label in SUPPORTED_LANGUAGES:
            self.cmb_lang.addItem(label, code)
        idx = self.cmb_lang.findData(self._lang)
        if idx >= 0:
            self.cmb_lang.setCurrentIndex(idx)
        self.cmb_lang.currentIndexChanged.connect(self._on_lang_changed)
        top_row.addWidget(self.lbl_lang)
        top_row.addWidget(self.cmb_lang)
        layout.addLayout(top_row)

        # 适用范围提示
        self.lbl_notice = QLabel()
        self.lbl_notice.setWordWrap(True)
        self.lbl_notice.setStyleSheet("padding: 6px; border: 1px solid #666; border-radius: 4px;")
        layout.addWidget(self.lbl_notice)

        # 索引参数
        self.gb_params = QGroupBox()
        form = QFormLayout(self.gb_params)

        self.sb_rx = QSpinBox()
        self.sb_rx.setRange(0, NUM_RX - 1)
        self.sb_rx.setValue(0)

        self.sb_frame = QSpinBox()
        self.sb_frame.setRange(0, 9999)
        self.sb_frame.setValue(0)

        self.sb_chirp = QSpinBox()
        self.sb_chirp.setRange(0, NUM_CHIRPS_PER_FRAME - 1)
        self.sb_chirp.setValue(0)

        self.lbl_rx = QLabel()
        self.lbl_frame = QLabel()
        self.lbl_chirp = QLabel()
        form.addRow(self.lbl_rx, self.sb_rx)
        form.addRow(self.lbl_frame, self.sb_frame)
        form.addRow(self.lbl_chirp, self.sb_chirp)
        layout.addWidget(self.gb_params)

        # 两个主入口按钮
        self.btn_gen_plot = QPushButton()
        self.btn_gen_plot.setMinimumHeight(38)
        self.btn_gen_plot.clicked.connect(self._on_generate_and_plot)
        layout.addWidget(self.btn_gen_plot)

        self.btn_open_plot = QPushButton()
        self.btn_open_plot.setMinimumHeight(38)
        self.btn_open_plot.clicked.connect(self._on_open_and_plot)
        layout.addWidget(self.btn_open_plot)

        # 状态提示 + 关闭按钮
        bottom_row = QHBoxLayout()
        self.lbl_status = QLabel()
        self.lbl_status.setWordWrap(True)
        self.btn_close = QPushButton()
        self.btn_close.clicked.connect(self.close)
        bottom_row.addWidget(self.lbl_status, 1)
        bottom_row.addWidget(self.btn_close)
        layout.addLayout(bottom_row)

    def _retranslate_ui(self):
        self.setWindowTitle(self._t("title"))
        self.lbl_lang.setText(self._t("lang_label"))
        self.lbl_notice.setText(self._t("notice"))
        self.gb_params.setTitle(self._t("group_params"))
        self.lbl_rx.setText(self._t("lbl_rx"))
        self.lbl_frame.setText(self._t("lbl_frame"))
        self.lbl_chirp.setText(self._t("lbl_chirp"))
        self.btn_gen_plot.setText(self._t("btn_gen_plot"))
        self.btn_open_plot.setText(self._t("btn_open_plot"))
        self.btn_close.setText(self._t("btn_close"))
        self.lbl_status.setText(self._t("status_ready", data_dir=self._data_dir))

    def _on_lang_changed(self):
        code = self.cmb_lang.currentData()
        if code and code != self._lang:
            self._lang = code
            self._retranslate_ui()

    def _resolve_synthetic_target(self) -> tuple[Path | None, bool]:
        """确定模拟 BIN 输出路径；若文件已存在则让用户选择另存或显式确认覆盖。"""
        default_target = (self._data_dir / "synthetic_15s_Raw_0.bin").resolve()
        if not default_target.exists():
            return default_target, False

        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle(self._t("overwrite_title"))
        box.setText(self._t("overwrite_body", path=default_target))
        btn_new = box.addButton(self._t("btn_choose_new"), QMessageBox.ButtonRole.ActionRole)
        btn_over = box.addButton(self._t("btn_overwrite"), QMessageBox.ButtonRole.DestructiveRole)
        box.addButton(self._t("btn_cancel"), QMessageBox.ButtonRole.RejectRole)
        box.exec()

        clicked = box.clickedButton()
        if clicked == btn_over:
            return default_target, True
        if clicked == btn_new:
            chosen, _ = QFileDialog.getSaveFileName(
                self,
                self._t("save_synth_title"),
                str(self._data_dir / "synthetic_15s_new_Raw_0.bin"),
                self._t("bin_filter"),
            )
            if not chosen:
                return None, False
            chosen_path = Path(chosen).resolve()
            # 用户在系统保存对话框中已经确认覆盖（若同名）
            return chosen_path, chosen_path.exists()
        return None, False

    def _parse_and_show(self, bin_path: Path, generated: bool = False, show_plot: bool = True):
        """调用独立解析器加载前 10 秒并弹出四子图（校验索引范围，不静默越界）。"""
        try:
            adc_data, meta = load_adc_bin(bin_path, max_duration_s=DEFAULT_MAX_DURATION_S)
            rx_idx = self.sb_rx.value()
            frame_idx = self.sb_frame.value()
            chirp_idx = self.sb_chirp.value()

            status_parts = [
                self._t("status_generated", path=bin_path.name)
                if generated
                else self._t(
                    "status_parsed",
                    path=bin_path.name,
                    frames=meta["loaded_frames"],
                    dur=meta["actual_duration_s"],
                )
            ]
            if meta["is_shorter_than_requested"]:
                status_parts.append(
                    self._t(
                        "short_notice",
                        frames=meta["loaded_frames"],
                        dur=meta["actual_duration_s"],
                    )
                )
            if meta["trailing_bytes"] > 0:
                status_parts.append(self._t("trailing_notice", bytes=meta["trailing_bytes"]))
            self.lbl_status.setText(" | ".join(status_parts))

            plot_if_signal(
                adc_data,
                meta,
                rx_index=rx_idx,
                frame_index=frame_idx,
                chirp_index=chirp_idx,
                decimate=1,
                show=show_plot,
            )
        except Exception as exc:
            QMessageBox.critical(self, self._t("err_title"), str(exc))

    def _on_generate_and_plot(self):
        target, allow_overwrite = self._resolve_synthetic_target()
        if target is None:
            return
        try:
            generate_adc(target, overwrite=allow_overwrite)
        except Exception as exc:
            QMessageBox.critical(self, self._t("err_gen_title"), str(exc))
            return
        self._parse_and_show(target, generated=True, show_plot=True)

    def _on_open_and_plot(self):
        chosen, _ = QFileDialog.getOpenFileName(
            self,
            self._t("open_bin_title"),
            str(self._data_dir),
            self._t("bin_filter"),
        )
        if not chosen:
            return  # 取消文件选择不是错误
        self._parse_and_show(Path(chosen).resolve(), generated=False, show_plot=True)

    def closeEvent(self, event):
        import matplotlib.pyplot as plt

        plt.close("all")
        event.accept()


def main() -> None:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    dlg = AdcDemoDialog()
    dlg.show()
    code = app.exec()

    import matplotlib.pyplot as plt

    plt.close("all")
    sys.exit(code)


if __name__ == "__main__":
    main()
