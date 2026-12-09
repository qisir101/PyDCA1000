# PyDCA1000

[English](README_EN.md) | 中文

PyDCA1000 是一个面向 Windows x64 的轻量级毫米波雷达原始 ADC 数据采集与解析演示工具，基于 Python/PySide6 与 TI DCA1000EVM CLI 构建，提供中英文即时切换界面与无需硬件的独立 ADC 解析演示。

![PyDCA1000 主界面](docs/images/pydca1000_gui_zh.png)

## 1. Windows 便携版下载

- 发布入口：Windows 便携版发布后可在 [GitHub Releases](https://github.com/qisir101/PyDCA1000/releases) 下载。

完整便携 ZIP 解压后无需安装 Python、Conda、MATLAB Runtime 或 PyInstaller，直接双击即可运行采集程序 `PyDCA1000.exe` 与独立解析演示 `ADC_Demo.exe`。

## 2. 便携版快速开始（采集原始 ADC）

1. 下载并**完整解压** Windows 便携 ZIP 到具有写入权限的目录（请保留根目录下的两个 EXE 与同级 `_internal/`、`licenses/`，不要只复制 EXE）。
2. 完成硬件准备：烧录与配置文件兼容的雷达固件，连接雷达 USB 与 DCA1000EVM 网线，按 TI 指南将电脑以太网卡配置为静态 IP（默认本机 `192.168.33.30`、DCA1000 `192.168.33.180`），在设备管理器中确认雷达 UART COM 口号。
3. 双击 `PyDCA1000.exe`，必要时在右上角切换 `简体中文` / `English`。
4. 选择 COM 口、设备型号（默认 `xWR6843/xWR1843/xWR1642`）、Chirp 配置（默认 `_internal\configs\IWR6843ISK-ODS_demo.cfg`，自定义 JSON 留空时默认使用 `_internal\configs\DCA1000EVM_demo.json`）、输出路径与录制模式（手动停止 / 按时长）。
5. 点击 **开始采集**，录制结束后点击 **停止录制** 或等待倒计时完成。
   - 实际输出文件由 DCA1000 命名为 `<前缀>_Raw_0.bin`（已存在同名文件时自动递增前缀为 `_1`、`_2` 防覆盖）。
   - 默认数据输出目录为便携版 `_internal\data\`（源码运行为 `data\`）；可通过 **保存日志** 导出采集日志。

> 硬件采集仍需要实际 TI 雷达板、DCA1000EVM、兼容固件、USB/串口驱动与正确的静态网卡设置，便携版省去的是 Python 与 MATLAB Runtime 环境搭建，并非硬件零配置。

## 3. 无硬件体验（独立 `ADC_Demo.exe`）

无需连接雷达或安装 Python，直接双击便携目录中的 `ADC_Demo.exe`：

1. 点击 **生成 15s 模拟 BIN 并解析绘图**：在数据目录生成 15 秒（300 帧，19,660,800 字节）合成 QIQI 数据（非真实测量，已存在文件时询问另存或确认覆盖），自动解析前 10 秒（200 帧）并弹出四子图 IF 信号窗口（上两幅为完整物理时间概览，下两幅为单 Chirp 快时间波形）。
2. 或点击 **选择已有 BIN 文件并解析绘图**：选择本地符合相同示例配置的 `*_Raw_0.bin` 查看四子图。

![四子图 IF 信号示例](docs/images/adc_if_4subplots.png)

## 4. 主要功能与已验证范围

| 项目 | 说明 |
| --- | --- |
| 采集控制 | 异步调用 DCA1000 CLI + UART 逐行下发 `.cfg`，支持手动停止与按时长模式 |
| 界面与设置 | PySide6 高 DPI 界面，中英文即时切换，自动编号防覆盖，设置持久化至 `configs/settings.json` |
| 独立解析示例 | 针对固定示例配置的 QIQI 解码（`[frame, chirp, rx, sample]`）、前 10 秒读取与四子图 IF 绘图 |
| 已验证硬件 | **Windows 10/11 + IWR6843ISK-ODS + DCA1000EVM**（TI Radar Toolbox `4.00.00.05` CLI） |
| 未全面验证范围 | 界面可选的 `xWRL6432/xWRL1432`、`xWRL6844` 等其他设备及非默认格式尚未完成全面硬件验证 |

## 5. 从源码运行

需要 Python 3.10+（本机验证版本 Python 3.13.13）：

```powershell
git clone https://github.com/qisir101/PyDCA1000.git
cd PyDCA1000
python -m pip install -r requirements.txt
python main.py
```

若 `src/bin/` 中缺少 DCA1000 CLI 所需运行文件，请按照 [安装与构建指南](docs/INSTALL_AND_BUILD.md) 从官方 TI Radar Toolbox 补全（便携版如缺失则放入 `_internal/src/bin/`）。独立解析示例与打包构建命令亦见该文档。

## 6. 文档与许可证

- [安装、源码运行与打包构建指南](docs/INSTALL_AND_BUILD.md)
- [用户使用指南（采集界面与 ADC Demo）](docs/USER_GUIDE.md)
- [原始 ADC 数据格式与解析说明（QIQI）](docs/ADC_DATA_FORMAT.md)
- [独立 Python 解析与合成数据示例说明](examples/README.md)
- [配置目录说明](configs/README.md)
- [第三方组件与许可证声明](licenses/THIRD_PARTY_NOTICES.md)

PyDCA1000 自行开发的源代码采用 [MIT License](LICENSE)。本项目使用 TI Radar Toolbox 的 DCA1000 CLI 工具及其他第三方运行库，各组件适用其原有许可证，详细信息见 [licenses](licenses/) 目录。本项目为独立维护的开源科研工具，与 Texas Instruments 不存在官方隶属或背书关系。
