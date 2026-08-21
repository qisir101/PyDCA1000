# PyDCA1000

[English](README_EN.md) | 中文

PyDCA1000 是一个面向 Windows 的 Python/PySide6 图形化工具，用于通过 **TI DCA1000EVM** 采集 TI mmWave 雷达的原始 ADC 数据。项目调用用户本地获取的 TI DCA1000 CLI，并通过 UART 向雷达发送 `.cfg` 配置。

> 本仓库不包含 TI 官方的 EXE、DLL、PDF 文档或示例配置文件。首次运行前，请从 TI 官方 Radar Toolbox 补全 `src/bin/` 和 `chirp_configs/` 所需内容。详见 [依赖补全、配置、运行与打包说明](docs/INSTALL_AND_BUILD.md)。

## 主要功能

- PySide6 图形界面，支持高 DPI。
- 使用 `QThread` 异步执行采集流程，录制期间界面保持响应。
- 通过 UART 逐行发送雷达 chirp 配置。
- 支持手动停止和按时长停止两种采集模式。
- 自动递增输出前缀，避免覆盖已有 ADC 数据。
- 支持使用 PyInstaller 构建 Windows 单目录发行包。

## 已验证范围

当前仅实际验证过：

- Windows 10/11
- IWR6843 系列雷达板
- DCA1000EVM
- TI Radar Toolbox `4.00.00.05` 中的 DCA1000 CLI

代码中包含其他设备类型的映射，但这些组合尚未由项目维护者完整验证。请勿将“界面中可选择”理解为“已确认兼容”。

## 快速开始

### 1. 克隆仓库

```powershell
git clone <你的仓库地址>
cd PyDCA1000
```

### 2. 创建虚拟环境并安装依赖

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

需要 Python 3.10 或更高版本。

### 3. 补全 TI DCA1000 CLI 文件

从 TI 官方 Radar Toolbox 安装目录中的以下位置获取文件：

```text
<radar_toolbox_4_00_00_05>\tools\Adc_Data_Capture_Tool_DCA1000_CLI\
```

将以下 6 个文件原样复制到本项目的 `src/bin/`：

```text
DCA1000EVM_CLI_Control.exe
DCA1000EVM_CLI_Record.exe
RF_API.dll
libgcc_s_dw2-1.dll
libstdc++-6.dll
libwinpthread-1.dll
```

TI 官方入口：

- [TI Resource Explorer 中的 Radar Toolbox](https://dev.ti.com/tirex/explore/node?node=A__AEIJm0rwIeU.2P1OBWwlaA__radar_toolbox__1AslXXD__LATEST)
- [DCA1000EVM 产品页](https://www.ti.com/tool/DCA1000EVM)

### 4. 补全 DCA1000 JSON 和雷达 CFG 配置

本仓库不重新分发 TI Radar Toolbox 中附带的示例 JSON 和 CFG。请在已安装的 TI Radar Toolbox 中找到：

```text
<radar_toolbox_4_00_00_05>\tools\Adc_Data_Capture_Tool_DCA1000_CLI\chirp_configs\
```

根据实际雷达型号和固件，将所需文件复制到本项目的：

```text
PyDCA1000\chirp_configs\
```

程序当前可能引用以下文件：

```text
datacard_config.json
datacard_config_lowPower.json
datacard_config_L6844.json
sensor_restart.cfg
sensor_stop.cfg
sensor_restart_lowPower.cfg
sensor_stop_lowPower.cfg
```

对于当前主要验证的 `IWR6843/IWR1843/IWR1642` 设备组，至少应准备：

```text
chirp_configs/
├─ datacard_config.json
├─ sensor_restart.cfg
├─ sensor_stop.cfg
└─ <与你的雷达、固件和采集参数兼容的 chirp 配置>.cfg
```

各类文件的用途：

- `datacard_config*.json`：DCA1000 基础模板，程序会先读取模板，再根据界面输入生成当前采集配置；
- `sensor_restart*.cfg`、`sensor_stop*.cfg`：程序内部使用的雷达启停配置；
- 其他 `.cfg`：通过 UART 下发给雷达的 chirp 配置；
- `datacard_current.json`：程序运行时生成的临时文件，不是基础模板，不需要从 TI 工具箱复制，也不应提交到 Git。

如果界面中的“自定义 JSON”保持为空，程序会根据所选设备从 `chirp_configs/` 读取默认模板。缺少对应模板时，采集无法启动。

TI 示例配置仅作为起点。使用前请核对雷达型号、固件版本、CLI 命令、TX/RX、ADC 格式、chirp/frame 参数、LVDS 速率和 DCA1000 网络参数。

### 5. 运行

```powershell
python main.py
```

程序会在运行时生成：

- `settings.json`
- `chirp_configs/datacard_current.json`
- `src/bin/CLI_LogFile.txt`
- 采集得到的 `.bin` 数据文件

这些文件已由 `.gitignore` 排除。

## 打包为 Windows EXE

完成 TI 文件和配置模板补全后执行：

```powershell
pip install pyinstaller
pyinstaller --clean --noconfirm build.spec
```

主程序位于：

```text
dist\PyDCA1000\PyDCA1000.exe
```

当前采用 **one-folder** 模式。发布时必须分发整个 `dist\PyDCA1000\` 文件夹，不能只复制其中的 `PyDCA1000.exe`。

完整的依赖补全、配置和构建步骤见 [docs/INSTALL_AND_BUILD.md](docs/INSTALL_AND_BUILD.md)。

## 目录结构

```text
PyDCA1000/
├─ chirp_configs/        雷达和 DCA1000 配置文件
├─ docs/                 架构、工作流、安装与打包说明
├─ src/
│  ├─ bin/               用户自行补全的 TI CLI 与 DLL
│  ├─ core/              采集、UART、JSON 和设置管理
│  └─ gui/               PySide6 界面
├─ build.spec            PyInstaller 单目录打包配置
├─ main.py               程序入口
└─ requirements.txt      Python 运行依赖
```

## 文档

- [依赖补全、配置、运行与打包](docs/INSTALL_AND_BUILD.md)
- [程序架构与 CLI 工具说明](docs/PROGRAM_ARCHITECTURE.md)
- [项目模块参考](docs/PROJECT_REFERENCE.md)
- [采集流程与工作流](docs/WORKFLOW_ANALYSIS.md)

## 已知限制

- 仅支持 Windows，因为依赖 TI 提供的 Windows CLI 可执行文件。
- 低功耗设备和其他 xWR 型号尚未完成全面硬件验证。
- `baudRate` 配置行当前只会切换 PC 端串口波特率，不会先把该命令发送给雷达。
- UART 连续多次未收到响应时，当前实现可能继续处理下一条命令；使用前应核对日志和最终采集结果。
- `start_record` 在 5 秒内未出现明确成功或失败文本时，当前实现可能继续执行；应结合 CLI 日志确认录制进程状态。
- 按时长模式的 DLL 计时从首个数据包到达后开始，实际时长可能存在小幅偏差。

## 许可证与第三方组件

本项目自行编写的源码采用 [MIT License](LICENSE)。

TI 软件、TI 文档、Python 依赖及其他第三方组件不受本项目 MIT License 覆盖，仍适用其各自许可证。详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

PyDCA1000 是独立社区项目，与 Texas Instruments 无隶属、赞助或官方认可关系。
