# 第三方组件与许可证声明 / Third-Party Notices

[English section](#english)

## 一、本项目 MIT License 适用范围与独立声明

项目根目录的 [LICENSE](../LICENSE)（MIT License）**仅适用于 PyDCA1000 项目自行编写的源代码、构建脚本与原创文档**，不覆盖 Texas Instruments (TI)、Mistral Solutions、The Qt Company、Python Software Foundation、GNU/MinGW 或其他第三方软件、二进制文件与文档。

PyDCA1000 是独立维护的开源科研工具，与 Texas Instruments Incorporated、Mistral Solutions 或 The Qt Company 不存在任何官方隶属、赞助、合作或背书关系。

---

## 二、TI DCA1000EVM CLI 及随附运行库（`src/bin/`）

以下 6 个未修改运行文件取自官方 **TI Radar Toolbox `4.00.00.05`**（实测安装目录 `tools\Adc_Data_Capture_Tool_DCA1000_CLI\`，官方 `RADAR_TOOLBOX_manifest.html` 表格记为 `tools\AdcDataCaptureTool_DCA1000CLI`，目录名可能因版本而异；组件级许可标注 `TI Text File and BSD-3-Clause`，来源 `TI` 与 `Mistral Solutions`）：

| 文件名 | 角色与来源 | 适用许可与本目录原文 | 使用边界 / 备注 |
| --- | --- | --- | --- |
| `DCA1000EVM_CLI_Control.exe` | TI DCA1000EVM 控制 CLI（Radar Toolbox 4.00.00.05） | [TI_LICENSE.txt](TI_LICENSE.txt)、[BSD-3-Clause.txt](BSD-3-Clause.txt) | 仅限用于 TI Devices；未修改二进制；禁止逆向工程或反编译 |
| `DCA1000EVM_CLI_Record.exe` | TI DCA1000EVM 录制 CLI（Radar Toolbox 4.00.00.05） | 同上 | 同上 |
| `RF_API.dll` | DCA1000 控制动态库（Radar Toolbox 标 `TI Text File`，mmWave Studio 标 `BSD-3-Clause`，Mistral Solutions） | [TI_LICENSE.txt](TI_LICENSE.txt)、[BSD-3-Clause.txt](BSD-3-Clause.txt) | 仅限用于 TI Devices；未修改二进制；保留版权声明 |
| `libgcc_s_dw2-1.dll` | 随 TI 工具附带的 32 位 MinGW/GCC 运行库 DLL | GPL-3.0-or-later + GCC Runtime Library Exception 3.1（[GPL-3.0.txt](GPL-3.0.txt)、[GCC_RUNTIME_EXCEPTION.txt](GCC_RUNTIME_EXCEPTION.txt)） | 精确版本与对应源码未确认，源码查找渠道及适用义务见第五节 |
| `libstdc++-6.dll` | 随 TI 工具附带的 32 位 MinGW/GCC C++ 运行库 DLL | 同上 | 同上（见第五节） |
| `libwinpthread-1.dll` | 随 TI 工具附带的 MinGW-w64 Winpthreads DLL（PE 版本 `1, 0, 0, 0`，`MingW-W64 Project Members 2010-2011`） | MIT + Lockless Inc. BSD-3-Clause（[OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[08]`） | 已附官方 `winpthreads/COPYING` 原文（TI 未提供具体构建 commit） |

> 仅适用 TI Text File License 的 TI 组件（`DCA1000EVM_CLI_Control.exe`、`DCA1000EVM_CLI_Record.exe`、`RF_API.dll`）受 TI Devices 使用范围及禁止逆向工程等条款约束，上述限制不扩展至 GCC、Winpthreads、Qt/PySide6 或本项目 MIT 代码，亦不限制用户依法行使其开源许可证权利。

---

## 三、内置示例配置（`configs/`）

- `configs/IWR6843ISK-ODS_demo.cfg`
- `configs/DCA1000EVM_demo.json`

上述文件遵循 TI mmWave SDK 与 TI DCA1000EVM CLI 接口定义的参数语法，用于已验证硬件组合 `IWR6843ISK-ODS + DCA1000EVM` 的快速启动与解析演示，不代表 TI 官方背书。

---

## 四、Windows 便携版主要依赖与传递依赖索引

Windows 便携发行版（由 PyInstaller 6.x `onedir` 构建，共享 `_internal/`）包含以下第三方运行库。所有组件保留原有版权与许可声明，原文统一收录于本目录文件：

| 组件 | 实测版本 | 适用许可（多选时注明本次依据） | 本目录对应原文 |
| --- | --- | --- | --- |
| Python (CPython) | 3.13.13 | PSF-2.0 | [PYTHON_LICENSE.txt](PYTHON_LICENSE.txt) |
| PySide6 / PySide6-Essentials / PySide6-Addons / shiboken6 / Qt | 6.11.1 | 依据 **LGPL-3.0-only**（动态链接于 `_internal/PySide6/`，已排除未使用的 Qt Virtual Keyboard 模块） | [LGPL-3.0.txt](LGPL-3.0.txt)、[GPL-3.0.txt](GPL-3.0.txt)、[OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[01]` |
| pyserial | 3.5 | BSD-3-Clause | [OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[02]` |
| NumPy（含 `numpy.libs/libscipy_openblas64_*.dll`） | 2.4.4 | BSD-3-Clause 及随附第三方声明 | [OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[03]` |
| Matplotlib（含 DejaVu / STIX 字体） | 3.10.9 | PSF-based Matplotlib License + Bitstream/DejaVu + SIL OFL 1.1 | [OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[04]`–`[06]` |
| PyInstaller Bootloader & Runtime Hooks | 6.20.0 | GPL-2.0-or-later with Bootloader Exception / Apache-2.0 | [OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[07]` |
| MinGW-w64 winpthreads (`libwinpthread-1.dll`) | PE 1.0.0.0 | MIT + BSD-3-Clause | [OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[08]` |
| mpdecimal (`libmpdec-4.dll`) | 4.0.0 | BSD-2-Clause | [OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[09]` |
| Pillow | 12.2.0 | MIT-CMU 及随附声明 | [OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[10]` |
| contourpy / cycler / kiwisolver / MarkupSafe / psutil | 1.3.3 / 0.12.1 / 1.5.0 / 3.0.3 / 7.2.2 | BSD-3-Clause | [OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[11]`、`[12]`、`[14]`、`[21]`、`[22]` |
| fonttools / pyparsing / six / charset-normalizer / PyYAML | 4.62.1 / 3.3.2 / 1.17.0 / 3.4.7 / 6.0.3 | MIT | [OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[13]`、`[16]`、`[18]`、`[20]`、`[24]` |
| packaging | 26.0 | 依据 **BSD-2-Clause**（`Apache-2.0 OR BSD-2-Clause`） | [OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[15]` |
| python-dateutil | 2.9.0.post0 | 依据 **BSD-3-Clause**（`Apache-2.0 OR BSD-3-Clause`） | [OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[17]` |
| certifi | 2026.4.22 | MPL-2.0 | [OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[19]` |
| tornado | 6.5.5 | Apache-2.0 | [OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[23]` |
| libffi / Expat | 3.4.8 / 2.8.2 | MIT | [OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[25]`、`[30]` |
| OpenSSL (`libcrypto-3-x64.dll` 等) | 3.6.2 | Apache-2.0 | [OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[26]` |
| bzip2 / xz / zlib / SQLite | 1.0.8 / 5.8.2 / 1.3.1 / 3.51.2 | bzip2-1.0.6 / 0BSD / Zlib / SQLite Blessing | [OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[27]`–`[29]`、`[31]` |
| Microsoft UCRT & VC++ 14 Runtime | 10.0.22621.0 / 14.44.35208 | Microsoft Runtime License | [OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[32]`、`[33]` |
| `PySide6/opengl32sw.dll` | 随 PySide6 6.11.1 分发 | Mesa / LLVMpipe 软件 OpenGL（MIT 类许可，随 Qt 官方 Windows 包分发） | 随 Qt/PySide6 6.11.1 发行 |

---

## 五、对应源码获取（Source Availability）

下表列出涉及对应源码提供义务（LGPL / GPL / MPL 等）的组件；宽松许可组件（MIT、BSD、PSF、Apache-2.0、Zlib 等）不重复附源码链接。

| 组件与实测版本 | 触发许可 | 官方对应源码归档 / 仓库 Tag | 动态库替换与说明 |
| --- | --- | --- | --- |
| **Qt 6.11.1** | LGPL-3.0-only | [qt-everywhere-src-6.11.1.tar.xz](https://download.qt.io/official_releases/qt/6.11/6.11.1/single/qt-everywhere-src-6.11.1.tar.xz)（目录：[6.11.1/single/](https://download.qt.io/official_releases/qt/6.11/6.11.1/single/)） | 便携版采用 `onedir` 布局且未修改 Qt 源码，用户可替换 `_internal/PySide6/` 中 ABI 兼容的 Qt 6.11.x DLL；依据 LGPL-3.0 §4(d)(1) 引用第三方服务器时，发行方仍需关注对应源码的持续可用性 |
| **PySide6 / shiboken6 6.11.1** | LGPL-3.0-only | [pyside-setup-everywhere-src-6.11.1.tar.xz](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.11.1-src/pyside-setup-everywhere-src-6.11.1.tar.xz)；Git Tag：[v6.11.1](https://code.qt.io/cgit/pyside/pyside-setup.git/tag/?h=v6.11.1) | 未修改 PySide6/shiboken6 源码；`_internal/PySide6/` 与 `_internal/shiboken6/` 中的 `.pyd`/`.dll` 保持独立文件形式可替换 |
| **PyInstaller Bootloader 6.20.0** | GPL-2.0-or-later + Bootloader Exception | [v6.20.0](https://github.com/pyinstaller/pyinstaller/releases/tag/v6.20.0) | 未修改上游 Bootloader，依据 Bootloader Exception 链接至可执行程序 |
| **certifi 2026.4.22** | MPL-2.0 | [2026.04.22](https://github.com/certifi/python-certifi/releases/tag/2026.04.22) | 原样打包 PyPI 官方发行版，未修改源码 |
| **`libgcc_s_dw2-1.dll`、`libstdc++-6.dll`** | GPL-3.0-or-later + GCC Runtime Library Exception 3.1 | 精确对应源码未确认，上游源码查找渠道见下方说明 | 见下方 GCC / MinGW-w64 运行库说明 |

### GCC / MinGW-w64 运行库源码查找说明（`libgcc_s_dw2-1.dll`、`libstdc++-6.dll`）

`libgcc_s_dw2-1.dll` 和 `libstdc++-6.dll` 来自 TI Radar Toolbox `4.00.00.05` 附带的 DCA1000 CLI 工具，PyDCA1000 未对其进行修改。具体 GCC 构建版本及精确对应源码尚未确认。相关上游源码及历史发行版本可通过以下官方入口查找：

- GCC releases: https://gcc.gnu.org/releases.html
- GNU GCC source archive: https://ftp.gnu.org/gnu/gcc/
- GCC source repository: https://gcc.gnu.org/git.html
- MinGW-w64 source: https://www.mingw-w64.org/source/
- MinGW-w64 release archive: https://sourceforge.net/projects/mingw-w64/files/

相关许可证见 [GPL-3.0.txt](GPL-3.0.txt) 和 [GCC_RUNTIME_EXCEPTION.txt](GCC_RUNTIME_EXCEPTION.txt)。上述链接为上游源码查找入口，尚未验证与所附 DLL 的精确对应关系；直接分发运行库的对应源码义务仍适用。

---

# English

## 1. Project MIT License Scope & Independence

The root [LICENSE](../LICENSE) file (MIT License) applies **only** to project-authored source code, build configuration, and original documentation in PyDCA1000. It does not cover Texas Instruments (TI), Mistral Solutions, The Qt Company, the Python Software Foundation, GNU/MinGW, or any other third-party software, binaries, or documentation.

PyDCA1000 is an independent community-maintained open-source research tool and is not affiliated with, sponsored by, or endorsed by Texas Instruments Incorporated, Mistral Solutions, or The Qt Company.

## 2. TI DCA1000EVM CLI & Bundled Runtime Components (`src/bin/`)

These six unmodified files originate from **TI Radar Toolbox `4.00.00.05`** (actual install path `tools\Adc_Data_Capture_Tool_DCA1000_CLI\`; listed in `RADAR_TOOLBOX_manifest.html` as `tools\AdcDataCaptureTool_DCA1000CLI`, and directory names may vary across versions; component-level manifest lists `TI Text File and BSD-3-Clause`, obtained from `TI` and `Mistral Solutions`):

| Filename | Origin & Role | License Files in `licenses/` | Notes / Scope |
| --- | --- | --- | --- |
| `DCA1000EVM_CLI_Control.exe` | TI DCA1000EVM Control CLI | [TI_LICENSE.txt](TI_LICENSE.txt), [BSD-3-Clause.txt](BSD-3-Clause.txt) | Licensed for use **only with TI Devices**; unmodified binary; no reverse engineering |
| `DCA1000EVM_CLI_Record.exe` | TI DCA1000EVM Record CLI | Same as above | Same as above |
| `RF_API.dll` | DCA1000 Control DLL (Mistral Solutions) | [TI_LICENSE.txt](TI_LICENSE.txt), [BSD-3-Clause.txt](BSD-3-Clause.txt) | Licensed for use **only with TI Devices**; unmodified binary |
| `libgcc_s_dw2-1.dll` | 32-bit MinGW/GCC runtime DLL bundled with TI tool | GPL-3.0-or-later + GCC Runtime Library Exception 3.1 ([GPL-3.0.txt](GPL-3.0.txt), [GCC_RUNTIME_EXCEPTION.txt](GCC_RUNTIME_EXCEPTION.txt)) | Exact GCC version and corresponding source not identified; see Section 5 |
| `libstdc++-6.dll` | 32-bit MinGW/GCC C++ runtime DLL bundled with TI tool | Same as above | Same as above (see Section 5) |
| `libwinpthread-1.dll` | MinGW-w64 Winpthreads DLL (`1, 0, 0, 0`, `MingW-W64 Project Members 2010-2011`) | MIT + Lockless Inc. BSD-3-Clause ([OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[08]`) | Upstream `winpthreads/COPYING` included (exact build commit not specified by TI) |

> TI-specific restrictions (TI Devices limitation, no reverse engineering) apply **solely to components governed by the TI Text File License** (`DCA1000EVM_CLI_Control.exe`, `DCA1000EVM_CLI_Record.exe`, `RF_API.dll`). They do not extend to GCC, Winpthreads, Qt/PySide6, or PyDCA1000's MIT-licensed code, and do not restrict users from exercising their rights under applicable open-source licenses.

## 3. Built-in Example Configurations (`configs/`)

`configs/IWR6843ISK-ODS_demo.cfg` and `configs/DCA1000EVM_demo.json` follow TI mmWave SDK and DCA1000 CLI schemas as starting examples for the verified `IWR6843ISK-ODS + DCA1000EVM` combination.

## 4. Bundled Python & Runtime Dependencies

The Windows portable `onedir` package bundles Python 3.13.13 ([PYTHON_LICENSE.txt](PYTHON_LICENSE.txt)), PySide6/shiboken6/Qt 6.11.1 under **LGPL-3.0-only** ([LGPL-3.0.txt](LGPL-3.0.txt), [GPL-3.0.txt](GPL-3.0.txt), [OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[01]`; unused Qt Virtual Keyboard excluded), pyserial 3.5, NumPy 2.4.4 (including `numpy.libs/libscipy_openblas64_*.dll`), Matplotlib 3.10.9 (including DejaVu and STIX fonts), PyInstaller 6.20.0 bootloader, MinGW-w64 winpthreads, mpdecimal 4.0.0 (`libmpdec-4.dll`), Pillow 12.2.0, contourpy 1.3.3, cycler 0.12.1, fonttools 4.62.1, kiwisolver 1.5.0, packaging 26.0 (BSD-2-Clause elected under `Apache-2.0 OR BSD-2-Clause`), pyparsing 3.3.2, python-dateutil 2.9.0.post0 (BSD-3-Clause elected under `Apache-2.0 OR BSD-3-Clause`), six 1.17.0, certifi 2026.4.22 (MPL-2.0), charset-normalizer 3.4.7, MarkupSafe 3.0.3, psutil 7.2.2, tornado 6.5.5, PyYAML 6.0.3, libffi 3.4.8, OpenSSL 3.6.2, bzip2 1.0.8, xz 5.8.2, zlib 1.3.1, Expat 2.8.2, SQLite 3.51.2, Microsoft UCRT & VC++ 14 Runtime (all verbatim notices preserved in [OTHER_LICENSES.txt](OTHER_LICENSES.txt) `[01]`–`[33]`), plus `PySide6/opengl32sw.dll` bundled with Qt/PySide6 6.11.1.

## 5. Source Availability

Only components carrying source-availability obligations are listed below:

| Component & Verified Version | Applicable License | Official Corresponding Source / Tag | Notes & Replacement |
| --- | --- | --- | --- |
| **Qt 6.11.1** | LGPL-3.0-only | [qt-everywhere-src-6.11.1.tar.xz](https://download.qt.io/official_releases/qt/6.11/6.11.1/single/qt-everywhere-src-6.11.1.tar.xz) ([directory](https://download.qt.io/official_releases/qt/6.11/6.11.1/single/)) | Unmodified upstream Qt in `onedir` layout; users may replace ABI-compatible Qt 6.11.x DLLs under `_internal/PySide6/`. Under LGPL-3.0 §4(d)(1), distributors relying on a third-party server remain responsible for ensuring continued source availability. |
| **PySide6 / shiboken6 6.11.1** | LGPL-3.0-only | [pyside-setup-everywhere-src-6.11.1.tar.xz](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.11.1-src/pyside-setup-everywhere-src-6.11.1.tar.xz); Git tag [v6.11.1](https://code.qt.io/cgit/pyside/pyside-setup.git/tag/?h=v6.11.1) | Unmodified upstream PySide6/shiboken6; `.pyd`/`.dll` files remain separately replaceable under `_internal/PySide6/` and `_internal/shiboken6/`. |
| **PyInstaller Bootloader 6.20.0** | GPL-2.0-or-later + Bootloader Exception | [v6.20.0](https://github.com/pyinstaller/pyinstaller/releases/tag/v6.20.0) | Unmodified upstream bootloader linked under the Bootloader Exception. |
| **certifi 2026.4.22** | MPL-2.0 | [2026.04.22](https://github.com/certifi/python-certifi/releases/tag/2026.04.22) | Unmodified upstream PyPI wheel. |
| **`libgcc_s_dw2-1.dll`, `libstdc++-6.dll`** | GPL-3.0-or-later + GCC Runtime Library Exception 3.1 | Exact corresponding source not identified; see upstream discovery links below | See GCC / MinGW-w64 note below |

### GCC / MinGW-w64 Runtime Source Discovery (`libgcc_s_dw2-1.dll`, `libstdc++-6.dll`)

These files originate from the DCA1000 CLI tools bundled with TI Radar Toolbox `4.00.00.05` and have not been modified by PyDCA1000. The exact GCC build version and corresponding source have not been identified. Upstream source code and historical releases can be located through the following resources:

- GCC releases: https://gcc.gnu.org/releases.html
- GNU GCC source archive: https://ftp.gnu.org/gnu/gcc/
- GCC source repository: https://gcc.gnu.org/git.html
- MinGW-w64 source: https://www.mingw-w64.org/source/
- MinGW-w64 release archive: https://sourceforge.net/projects/mingw-w64/files/

See [GPL-3.0.txt](GPL-3.0.txt) and [GCC_RUNTIME_EXCEPTION.txt](GCC_RUNTIME_EXCEPTION.txt) for the relevant terms. These links are upstream source discovery resources, not verified corresponding source for the bundled DLLs; applicable corresponding-source obligations remain.
