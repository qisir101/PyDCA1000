# PyDCA1000 安装、源码运行与打包构建指南

[English section](#english)

## 一、便携版与源码运行的区别

| 方式 | 适用人群 | 是否需要 Python | 说明 |
| --- | --- | --- | --- |
| **Windows 便携发行版 (ZIP)** | 直接采集或体验解析的科研用户 | 否 | 解压即用，包含 `PyDCA1000.exe`、`ADC_Demo.exe`、共享 `_internal/` 运行依赖、示例配置与 `licenses/` |
| **从源码运行 / 二次开发** | 开发者或需自定义修改的用户 | 是（Python 3.10+） | 从 GitHub 克隆源码并安装 `requirements.txt` 运行 `main.py` 或独立示例脚本 |

## 二、从源码运行

### 1. 主程序运行依赖（`requirements.txt`）

主程序保持轻量化，`requirements.txt` 仅包含 `PySide6` 与 `pyserial`（本机验证版本：`Python 3.13.13`、`PySide6 6.11.1`、`pyserial 3.5`）：

```powershell
git clone https://github.com/qisir101/PyDCA1000.git
cd PyDCA1000
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

### 2. 示例脚本与构建所需额外依赖

独立解析/合成脚本及打包工具按需安装（不写入主程序 `requirements.txt`；本机验证版本：`numpy 2.4.4`、`matplotlib 3.10.9`、`PyInstaller 6.20.0`）：

```powershell
# 运行 examples/parse_adc_data.py 与 examples/generate_synthetic_adc.py
python -m pip install numpy matplotlib

# 打包 Windows 便携版（同时构建 PyDCA1000.exe 与 ADC_Demo.exe）
python -m pip install pyinstaller
```

## 三、TI DCA1000 CLI 运行文件管理与备用获取

项目将 6 个来自官方 **TI Radar Toolbox `4.00.00.05`**（实测安装路径 `tools\Adc_Data_Capture_Tool_DCA1000_CLI\`，官方 Manifest 表格记为 `tools\AdcDataCaptureTool_DCA1000CLI`，目录名可能随版本变化）的未修改运行文件统一管理在 `src/bin/` 中，详见 [src/bin/README.md](../src/bin/README.md) 与 [licenses/THIRD_PARTY_NOTICES.md](../licenses/THIRD_PARTY_NOTICES.md)：

```text
src/bin/
├─ DCA1000EVM_CLI_Control.exe
├─ DCA1000EVM_CLI_Record.exe
├─ RF_API.dll
├─ libgcc_s_dw2-1.dll
├─ libstdc++-6.dll
└─ libwinpthread-1.dll
```

**文件缺失或需更换官方版本时的备用补全流程**：

1. 从 TI 官方下载并安装对应版本 Radar Toolbox：
   - https://dev.ti.com/tirex/explore/node?node=A__AEIJm0rwIeU.2P1OBWwlaA__radar_toolbox__1AslXXD__LATEST
   - https://www.ti.com/tool/DCA1000EVM
2. 从 `<radar_toolbox_4_00_00_05>\tools\Adc_Data_Capture_Tool_DCA1000_CLI\`（目录名可能因版本而异）原样复制上述 6 个文件至本项目的 `src/bin/`（便携版为 `_internal\src\bin\`）。请勿使用来源不明的同名 DLL。本项目对全部 6 个文件保持原始二进制复制且不做 UPX 压缩；TI Devices 使用范围及禁止逆向工程等限制仅适用于受 TI Text File License 约束的 TI 组件（`DCA1000EVM_CLI_Control.exe`、`DCA1000EVM_CLI_Record.exe`、`RF_API.dll`），不扩展至 GCC、Winpthreads 等开源运行库，亦不限制用户依法行使开源许可证权利。
3. 若需为其他雷达型号（如低功耗系列）补充配置模板，可从 TI 工具箱原目录 `<radar_toolbox_4_00_00_05>\tools\Adc_Data_Capture_Tool_DCA1000_CLI\chirp_configs\` 核对后复制到本项目的 `configs/`。

## 四、使用一套 `build.spec` 构建完整 Windows 便携版

项目使用单一的 `build.spec`（PyInstaller 6.x **one-folder 共享 `_internal` 布局**），一次构建同时输出 `PyDCA1000.exe` 与 `ADC_Demo.exe`：

```powershell
# 建议先安装 requirements.txt、numpy、matplotlib、pyinstaller
python -m PyInstaller --clean --noconfirm build.spec
```

- **动态 Conda DLL 解析**：若在 Windows Conda 环境中直接调用 `<env>\python.exe -m PyInstaller` 构建，`build.spec` 会自动检测 `<sys.prefix>\Library\bin` 并临时加入构建进程 `PATH`，以正确收集 `ffi.dll` 等扩展依赖，无需硬编码路径。
- **TI 原件无损复制与校验**：6 个 TI 文件绕过 PyInstaller 二进制改写与 UPX（本 spec 全局禁用 UPX），在 `COLLECT` 后原样复制到 `_internal\src\bin\` 并逐项比对 SHA256。
- **白名单配置收集**：只收集两个公开示例配置 `configs/IWR6843ISK-ODS_demo.cfg`、`configs/DCA1000EVM_demo.json` 及文档，绝不打入 `settings.json`、`datacard_current.json`、CLI 日志或私有配置。

构建完成后的发行目录结构（位于 `dist\PyDCA1000\`，**切勿将 `build\` 或 `pyinstaller_work\` 中的中间 EXE 当作发行程序**）：

```text
dist\PyDCA1000\
├─ PyDCA1000.exe               # 主采集软件
├─ ADC_Demo.exe                # 独立 ADC 解析演示
├─ README.md                   # 链接已适配 _internal/ 的发行版中文说明
├─ README_EN.md                # 链接已适配 _internal/ 的发行版英文说明
├─ LICENSE                     # 项目自身 MIT 许可证
├─ licenses\                   # THIRD_PARTY_NOTICES.md 及全部第三方许可原文
└─ _internal\
   ├─ configs\                 # 两个示例配置 + README.md（运行时生成 settings.json 与 datacard_current.json）
   ├─ src\bin\                 # 6 个原始 TI CLI/DLL + README.md
   ├─ examples\                # 独立示例脚本 + README.md
   ├─ docs\                    # 三份双语正式文档
   ├─ data\                    # 空运行数据目录
   └─ ...                      # 共享的 Python / PySide6 / NumPy / Matplotlib 依赖
```

分发或移动便携版时必须保留整个 `PyDCA1000\` 文件夹。

## 五、运行时文件与常见构建排查

- **运行时本地文件**：`configs/settings.json`（自动从旧版根目录 `settings.json` 迁移）、`configs/datacard_current.json`、`src/bin/CLI_LogFile.txt`、`data/*.bin`、`capture_log_*.txt`。请确保解压/运行目录具有写入权限。
- **打包后提示 `_ctypes` / DLL 加载失败**：确认使用 `build.spec` 构建且环境中存在 `ffi.dll`；不要单独拷贝 `PyDCA1000.exe` 而遗漏 `_internal\`。
- **点击采集提示缺少 TI 运行文件**：主窗口和 `ADC_Demo.exe` 在缺少 TI 文件时仍可正常启动；按弹窗列出的文件名与目录补齐 6 个原件即可。

---

# English

## 1. Portable Release vs. Running from Source

| Mode | Audience | Python Required | Notes |
| --- | --- | --- | --- |
| **Windows Portable ZIP** | Researchers ready to capture or try parsing | No | Extract and run `PyDCA1000.exe` and `ADC_Demo.exe` with shared `_internal/` and `licenses/` |
| **Source / Development** | Developers and customizers | Yes (Python 3.10+) | Clone repo, install `requirements.txt`, run `main.py` or example scripts |

## 2. Run from Source

Core `requirements.txt` remains lightweight (`PySide6`, `pyserial`; locally verified on `Python 3.13.13`, `PySide6 6.11.1`, `pyserial 3.5`):

```powershell
git clone https://github.com/qisir101/PyDCA1000.git
cd PyDCA1000
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

Additional dependencies for standalone examples and packaging (verified locally: `numpy 2.4.4`, `matplotlib 3.10.9`, `PyInstaller 6.20.0`):

```powershell
python -m pip install numpy matplotlib
python -m pip install pyinstaller
```

## 3. TI DCA1000 CLI Files and Official Fallback Retrieval

The six unmodified TI Radar Toolbox `4.00.00.05` runtime files (actual install folder `tools\Adc_Data_Capture_Tool_DCA1000_CLI\`; listed as `tools\AdcDataCaptureTool_DCA1000CLI` in the manifest table, and folder names may vary by version) are managed as one third-party set in `src/bin/` (see [src/bin/README.md](../src/bin/README.md) and [licenses/THIRD_PARTY_NOTICES.md](../licenses/THIRD_PARTY_NOTICES.md)). TI Devices and no-reverse-engineering restrictions apply solely to the TI-licensed components (`DCA1000EVM_CLI_Control.exe`, `DCA1000EVM_CLI_Record.exe`, `RF_API.dll`), not to GCC, Winpthreads, or other open-source libraries, and copying all six files unmodified does not restrict users' rights under applicable open-source licenses. If files are missing or need updating, obtain them from official TI Radar Toolbox via:

- https://dev.ti.com/tirex/explore/node?node=A__AEIJm0rwIeU.2P1OBWwlaA__radar_toolbox__1AslXXD__LATEST
- https://www.ti.com/tool/DCA1000EVM

## 4. Build the Complete Windows Portable Package (`build.spec`)

One unified `build.spec` builds both `PyDCA1000.exe` and `ADC_Demo.exe` sharing a single `_internal/` folder (PyInstaller 6.x `onedir`, UPX disabled):

```powershell
python -m PyInstaller --clean --noconfirm build.spec
```

- Automatically adds `<sys.prefix>\Library\bin` to the build-process `PATH` when building inside Windows Conda so required DLLs (such as `ffi.dll`) are collected cleanly without hardcoded paths.
- Copies the six original TI files verbatim into `_internal\src\bin\` after `COLLECT` and enforces exact SHA256 verification.
- Whitelists only the two public demo configs and official docs/examples/licenses; excludes `settings.json`, `datacard_current.json`, CLI logs, and private configs.
- Distribute the complete `dist\PyDCA1000\` directory (never copy only EXEs and never distribute intermediate files from `build\`).
