# PyDCA1000 依赖补全、配置、运行与打包

[English section](#english)

## 一、第三方文件说明

本仓库只保存项目自行编写的 Python 源码、构建配置和项目文档，不重新分发以下 TI 或第三方内容：

- DCA1000 CLI 可执行文件；
- CLI 依赖的 DLL；
- TI 官方 PDF；
- TI Radar Toolbox 中附带的示例 JSON 和 CFG。

用户应从 TI 官方渠道获取这些内容，并遵守对应版本中的 Manifest 和许可证条款。

## 二、下载 TI Radar Toolbox

官方入口：

- https://dev.ti.com/tirex/explore/node?node=A__AEIJm0rwIeU.2P1OBWwlaA__radar_toolbox__1AslXXD__LATEST
- https://www.ti.com/tool/DCA1000EVM

本项目主要基于 TI Radar Toolbox `4.00.00.05` 开发和验证。其他版本的目录结构、CLI 行为和配置文件可能不同，需要用户自行验证。

Radar Toolbox 中与本项目相关的目录通常为：

```text
<radar_toolbox_4_00_00_05>\tools\Adc_Data_Capture_Tool_DCA1000_CLI\
```

## 三、补全 TI DCA1000 CLI 和 DLL

从上述目录复制以下文件：

```text
DCA1000EVM_CLI_Control.exe
DCA1000EVM_CLI_Record.exe
RF_API.dll
libgcc_s_dw2-1.dll
libstdc++-6.dll
libwinpthread-1.dll
```

复制到本项目：

```text
PyDCA1000\src\bin\
```

完成后的目录应类似：

```text
src\bin\
├─ DCA1000EVM_CLI_Control.exe
├─ DCA1000EVM_CLI_Record.exe
├─ RF_API.dll
├─ libgcc_s_dw2-1.dll
├─ libstdc++-6.dll
├─ libwinpthread-1.dll
└─ README.md
```

请保持文件名不变，不要使用来源不明的同名 DLL 替换 TI 工具箱中的文件。

## 四、补全 DCA1000 JSON 和雷达 CFG

### 4.1 配置文件来源

在 TI 工具目录中找到：

```text
<radar_toolbox_4_00_00_05>\tools\Adc_Data_Capture_Tool_DCA1000_CLI\chirp_configs\
```

根据所用雷达型号、固件和采集方式，将需要的 JSON 与 CFG 复制到：

```text
PyDCA1000\chirp_configs\
```

### 4.2 程序可能引用的默认文件

当前设备映射可能引用：

```text
datacard_config.json
datacard_config_lowPower.json
datacard_config_L6844.json
sensor_restart.cfg
sensor_stop.cfg
sensor_restart_lowPower.cfg
sensor_stop_lowPower.cfg
```

对于当前主要验证的 `IWR6843/IWR1843/IWR1642` 设备组，通常至少需要：

```text
chirp_configs\
├─ datacard_config.json
├─ sensor_restart.cfg
├─ sensor_stop.cfg
└─ <适用于当前雷达和固件的 chirp 配置>.cfg
```

低功耗设备或其他设备系列应复制其对应模板。界面中存在设备条目不代表该组合已经完成硬件验证。

### 4.3 文件职责

- `datacard_config*.json`：DCA1000 基础模板。程序不能从空白状态生成完整 DCA1000 配置，而是先读取模板，再修改输出路径、文件名前缀、IP 和停止模式等字段；
- `sensor_restart*.cfg`：程序内部使用的雷达重启配置；
- `sensor_stop*.cfg`：程序内部使用的雷达停止配置；
- 其他 `.cfg`：用户在界面中选择并通过 UART 下发给雷达的 chirp 配置；
- `datacard_current.json`：每次采集前根据基础模板生成的临时文件。

`datacard_current.json` 不是基础模板，不需要从 TI 工具箱复制，也不应作为唯一 JSON 配置使用。

如果界面中的“自定义 JSON”留空，程序会根据所选设备从 `chirp_configs/` 读取默认模板；缺少对应模板时，程序无法生成 `datacard_current.json`，采集也无法启动。

### 4.4 使用前验证

TI 示例配置仅作为起点。开始采集前应核对：

- 雷达和天线板型号；
- 已烧录固件及其 CLI 命令；
- TX/RX 通道；
- ADC 数据格式；
- profile、chirp、frame 和 loop 参数；
- LVDS 数据率；
- DCA1000 IP、端口和 PC 网卡设置；
- 输出数据格式是否与后续解析程序一致。

## 五、从源码运行

在 PowerShell 中执行：

```powershell
cd <PyDCA1000目录>
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

如果 PowerShell 禁止激活脚本，可在当前用户范围设置：

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

也可以不激活环境，直接执行：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## 六、打包为 Windows 程序

### 6.1 安装 PyInstaller

```powershell
pip install pyinstaller
```

### 6.2 打包前检查

确认：

- `src/bin/` 中存在 6 个 TI CLI 和运行库文件；
- `chirp_configs/` 中存在所选设备需要的基础 JSON、启停 CFG 和 chirp CFG；
- `python main.py` 可以正常启动；
- 选用的配置已经在目标硬件与固件上验证。

### 6.3 构建

```powershell
pyinstaller --clean --noconfirm build.spec
```

输出目录：

```text
dist\PyDCA1000\
```

主程序：

```text
dist\PyDCA1000\PyDCA1000.exe
```

当前采用 one-folder 模式。运行和分发时必须保留整个 `dist\PyDCA1000\` 文件夹，不能只复制主 EXE。

不建议直接改为 one-file 模式。TI CLI 会启动独立进程并加载相邻 DLL，单文件临时解压目录可能增加路径、进程管理和杀毒软件误报问题。

## 七、运行时生成的本地文件

程序运行过程中可能生成：

```text
settings.json
chirp_configs\datacard_current.json
src\bin\CLI_LogFile.txt
*.bin
*.csv
```

这些文件包含本地设置、动态配置、日志或采集数据，不属于项目源码。

---

# English

## 1. Third-party files

This repository contains project-authored Python source, build configuration, and project documentation only. It does not redistribute:

- DCA1000 CLI executables;
- DLLs required by the CLI;
- official TI PDF documentation;
- example JSON and CFG files bundled with TI Radar Toolbox.

Obtain these files from official TI sources and follow the Manifest and license terms included with the selected Radar Toolbox release.

## 2. Download TI Radar Toolbox

Official entry points:

- https://dev.ti.com/tirex/explore/node?node=A__AEIJm0rwIeU.2P1OBWwlaA__radar_toolbox__1AslXXD__LATEST
- https://www.ti.com/tool/DCA1000EVM

The project was primarily developed and tested with TI Radar Toolbox `4.00.00.05`.

The relevant directory is normally:

```text
<radar_toolbox_4_00_00_05>\tools\Adc_Data_Capture_Tool_DCA1000_CLI\
```

## 3. Add the TI DCA1000 CLI and DLL files

Copy the following files into `PyDCA1000\src\bin\`:

```text
DCA1000EVM_CLI_Control.exe
DCA1000EVM_CLI_Record.exe
RF_API.dll
libgcc_s_dw2-1.dll
libstdc++-6.dll
libwinpthread-1.dll
```

Keep the original filenames and do not substitute similarly named DLLs from untrusted sources.

## 4. Add the DCA1000 JSON and radar CFG files

Locate:

```text
<radar_toolbox_4_00_00_05>\tools\Adc_Data_Capture_Tool_DCA1000_CLI\chirp_configs\
```

Copy the files required for your radar model, firmware, and capture mode into:

```text
PyDCA1000\chirp_configs\
```

The current device mappings may reference:

```text
datacard_config.json
datacard_config_lowPower.json
datacard_config_L6844.json
sensor_restart.cfg
sensor_stop.cfg
sensor_restart_lowPower.cfg
sensor_stop_lowPower.cfg
```

For the primarily tested `IWR6843/IWR1843/IWR1642` group, prepare at least:

```text
chirp_configs\
├─ datacard_config.json
├─ sensor_restart.cfg
├─ sensor_stop.cfg
└─ <a chirp configuration compatible with the radar and firmware>.cfg
```

File roles:

- `datacard_config*.json`: base DCA1000 templates. The application reads a complete template and patches selected fields; it does not create the full DCA1000 structure from nothing;
- `sensor_restart*.cfg`: radar restart configurations used internally;
- `sensor_stop*.cfg`: radar stop configurations used internally;
- other `.cfg` files: chirp configurations selected in the GUI and transmitted over UART;
- `datacard_current.json`: a temporary runtime file generated from a base template before capture.

`datacard_current.json` is not a base template and should not be used as the only JSON configuration.

When the Custom JSON field is empty, the application loads the default template associated with the selected device from `chirp_configs/`. Capture cannot start when the required template is missing.

Before capture, verify the radar and antenna-board model, flashed firmware, supported CLI commands, TX/RX settings, ADC format, profile/chirp/frame parameters, LVDS data rate, DCA1000 network configuration, and compatibility with the downstream parser.

## 5. Run from source

```powershell
cd <PyDCA1000-directory>
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

## 6. Build the Windows distribution

```powershell
pip install pyinstaller
pyinstaller --clean --noconfirm build.spec
```

The main executable is generated at:

```text
dist\PyDCA1000\PyDCA1000.exe
```

This is a one-folder build. Keep and distribute the entire `dist\PyDCA1000\` directory rather than the main executable alone.

## 7. Runtime-generated local files

The application may generate:

```text
settings.json
chirp_configs\datacard_current.json
src\bin\CLI_LogFile.txt
*.bin
*.csv
```

These files contain local settings, generated configuration, logs, or captured data and are not project source files.
