# PyDCA1000 用户使用指南

[English section](#english)

本指南面向日常使用 PyDCA1000 进行原始 ADC 数据采集与解析演示的用户，涵盖采集主程序 `PyDCA1000.exe` 与独立解析演示 `ADC_Demo.exe` 的全部界面操作。安装与打包方法见 [docs/INSTALL_AND_BUILD.md](INSTALL_AND_BUILD.md)。

## 一、采集前硬件与网络准备

1. 使用 USB 线连接雷达板（如 IWR6843ISK-ODS）至电脑，在 Windows“设备管理器 → 端口 (COM 和 LPT)”中确认雷达控制 UART 的 COM 口号。
2. 使用网线连接 DCA1000EVM 至电脑以太网口，将电脑该网卡设为静态 IP（默认本机 `192.168.33.30`，子网掩码 `255.255.255.0`，DCA1000EVM 默认 `192.168.33.180`）。
3. 确认雷达板已烧录与 `.cfg` 兼容的固件，且软件所在目录具有写入权限。

## 二、主采集界面（`PyDCA1000.exe` / `main.py`）

### 1. 顶部语言切换

- 右上角 **语言 / Language** 下拉框支持在 `简体中文` 与 `English` 之间即时切换，无需重启，不丢失当前输入，不清空历史日志。
- 首次启动按系统语言自动选择，手动切换后立即保存至 `configs/settings.json`（便携版为 `_internal/configs/settings.json`）。采集期间语言切换暂时禁用，结束后自动恢复。

### 2. 配置分组与控件

- **设备与连接**：
  - **配置 COM 口**：选择雷达控制串口（`COM1`–`COM100`）。
  - **设备型号**：默认 `xWR6843/xWR1843/xWR1642`（已在 IWR6843ISK-ODS + DCA1000EVM 验证）；`xWRL6432/xWRL1432` 与 `xWRL6844` 为可选条目，尚未完成全面硬件验证。
- **DCA1000 网络设置**：本机 IP（默认 `192.168.33.30`）与 DCA1000 IP（默认 `192.168.33.180`）。
- **DCA1000 配置**：**自定义 JSON** 可选；留空时自动使用所选设备的默认模板（`xWR6843/xWR1843/xWR1642` 默认使用 `configs/DCA1000EVM_demo.json`，不存在时回退查找 `configs/datacard_config.json`）。
- **采集配置**：
  - **Chirp 配置文件**：默认 `.\configs\IWR6843ISK-ODS_demo.cfg`。
  - **输出数据文件**：默认 `.\data\test.bin`。DCA1000 实际写入 `<前缀>_Raw_0.bin`，若目标目录已存在同名文件，程序自动递增前缀为 `test_1`、`test_2` 等防止覆盖。
- **录制模式**：
  - **不限时 (手动停止)**：持续录制并显示已用时间，直到用户点击 **停止录制**。
  - **按时长**：设定时/分/秒后自动倒计时停止，也可随时点击 **取消采集** 提前结束并保存已采集数据。

### 3. 日志与操作按钮

- **开始采集**：检查 TI 运行文件与配置完整性、保存设置并启动采集。若 `src/bin/` 缺少任意 TI 运行文件，将弹出明确提示列出缺失文件名与路径。
- **停止录制 / 取消采集**：停止当前录制并等待 DCA1000 结束落盘。
- **清除 CLI 日志**：清空 `src/bin/CLI_LogFile.txt`。
- **清空日志 / 保存日志**：清空界面显示或导出为 `capture_log_YYYYMMDD_HHMMSS.txt`。

### 4. 设置持久化与旧版迁移

- 设置自动保存在 `configs/settings.json`（便携版 `_internal/configs/settings.json`）。若根目录留有旧版 `settings.json`，首次启动时会自动迁移至新位置并保留旧文件；JSON 损坏时明确告警而不覆盖原文件。

## 三、独立 ADC 解析演示（`ADC_Demo.exe` / `examples/adc_demo.py`）

`ADC_Demo.exe` 无需连接雷达硬件，也不依赖 TI CLI/DLL，专门用于快速验证与观察 `IWR6843ISK-ODS_demo.cfg` + `DCA1000EVM_demo.json` 固定 QIQI 格式的数据：

1. 双击 `ADC_Demo.exe` 打开极简中英文对话框（可在右上角切换语言）。
2. 按需调整 **RX 通道索引 (0–3)**、**局部图 Frame 索引** 与 **局部图 Chirp 索引 (0–15)**（默认均为 `0`）。
3. 选择以下任一入口：
   - **生成 15s 模拟 BIN 并解析绘图**：在共享数据目录生成 15 秒合成 QIQI 数据（`synthetic_15s_Raw_0.bin`，明确标注为非真实测量；若文件已存在，会询问“另存为新文件名 / 确认覆盖 / 取消”，绝不静默覆盖），随后解析前 10 秒并弹出四子图 IF 信号窗口。
   - **选择已有 BIN 文件并解析绘图**：打开文件选择器选取已有 `*_Raw_0.bin`，解析前 10 秒并显示四子图（取消选择不会报错）。
4. 查看四子图（上两幅为完整物理时间概览，下两幅为选定单 Chirp 快时间波形），手动关闭图窗即可返回对话框。

## 四、常见问题

- **提示缺少 TI 运行文件**：确认 6 个文件完整位于 `src/bin/`（便携版 `_internal/src/bin/`）；可按 [INSTALL_AND_BUILD.md](INSTALL_AND_BUILD.md) 从官方 TI Radar Toolbox 补全。
- **无法打开 COM 口**：核对设备管理器 COM 口号，关闭占用该串口的其他工具。
- **FPGA / Record 命令超时**：检查 DCA1000EVM 供电与拨码开关、网线连接、静态 IP `192.168.33.30` 及防火墙 UDP 4096/4098 放行。
- **ADC Demo 提示索引超出范围**：例如对不足 10 秒的短文件选择了大于最大已加载帧号的 Frame 索引，请调小 Frame 索引后重试。

---

# English

This guide covers all user-facing operations for both the capture GUI (`PyDCA1000.exe`) and the standalone ADC parser demo (`ADC_Demo.exe`). For setup and packaging, see [docs/INSTALL_AND_BUILD.md](INSTALL_AND_BUILD.md).

## 1. Hardware and Network Preparation

1. Connect the radar board (e.g., IWR6843ISK-ODS) via USB and identify its control UART COM port in Device Manager.
2. Connect DCA1000EVM via Ethernet and configure a static IP on that PC adapter (default Host `192.168.33.30`, subnet `255.255.255.0`, DCA1000 `192.168.33.180`).
3. Ensure compatible firmware is flashed on the radar and the extracted folder is writable.

## 2. Capture GUI (`PyDCA1000.exe` / `main.py`)

- **Language switcher** (top-right): switches instantly between `简体中文` and `English` without restarting, losing inputs, or clearing logs; disabled during capture and persisted to `configs/settings.json`.
- **Device & Connection**: Config COM Port (`COM1`–`COM100`) and Device Model (default `xWR6843/xWR1843/xWR1642`, verified on IWR6843ISK-ODS + DCA1000EVM; other entries are selectable but not comprehensively validated).
- **DCA1000 Network & Config**: Host IP, DCA1000 IP, and optional Custom JSON (blank loads `configs/DCA1000EVM_demo.json`, falling back to `configs/datacard_config.json`).
- **Capture Settings**: Chirp Config (default `.\configs\IWR6843ISK-ODS_demo.cfg`) and Output Data File (default `.\data\test.bin`, auto-incremented to `_1`, `_2`, ... when `*_Raw_0.bin` already exists).
- **Recording Mode**: Infinite (Manual Stop) or Duration (hours/minutes/seconds).
- **Buttons & Logs**: Start Capture (verifies all six TI files before launching capture), Stop Recording / Cancel Capture, Clear CLI Log, Clear Log, Save Log (`capture_log_YYYYMMDD_HHMMSS.txt`).
- **Settings persistence**: stored in `configs/settings.json` (`_internal/configs/settings.json` in portable builds), with automatic migration from legacy root `settings.json`.

## 3. Standalone ADC Demo (`ADC_Demo.exe` / `examples/adc_demo.py`)

Requires no radar hardware or TI CLI/DLL files, targeting the fixed demo QIQI layout:

1. Launch `ADC_Demo.exe` (switch language at top right if desired).
2. Set **RX (0–3)**, **Detail Frame**, and **Detail Chirp (0–15)** indices (all default to `0`).
3. Choose:
   - **Generate 15 s Synthetic BIN & Plot**: generates a 15 s synthetic QIQI file (`synthetic_15s_Raw_0.bin`; prompts to save under a new name or explicitly confirm overwrite if it exists), parses the first 10 s, and displays the 4-subplot IF figure.
   - **Open Existing BIN File & Plot**: pick an existing `*_Raw_0.bin` to parse its first 10 s and display the 4-subplot IF figure (cancelling the dialog is not an error).
4. Close the Matplotlib window manually to return to the dialog.
