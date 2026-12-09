# TI DCA1000 CLI 运行文件说明

[English](#english)

本目录集中管理以下 6 个来自官方 **TI Radar Toolbox `4.00.00.05`**（实测安装目录为 `tools\Adc_Data_Capture_Tool_DCA1000_CLI\`，官方 Manifest 表格记为 `tools\AdcDataCaptureTool_DCA1000CLI`，具体目录名可能因版本而异）的未修改运行文件，作为一套第三方运行组件与 PyDCA1000 配合使用：

```text
DCA1000EVM_CLI_Control.exe
DCA1000EVM_CLI_Record.exe
RF_API.dll
libgcc_s_dw2-1.dll
libstdc++-6.dll
libwinpthread-1.dll
```

## 许可与使用边界

- 上述文件**不受 PyDCA1000 的 MIT License 覆盖**，各组件适用各自原有许可证。本项目对全部 6 个文件保持原始二进制未修改复制，不代表禁止用户依法行使其开源许可证权利。
- 仅适用 TI Text File License 的 TI 组件（`DCA1000EVM_CLI_Control.exe`、`DCA1000EVM_CLI_Record.exe`、`RF_API.dll`）受限于仅用于 Texas Instruments 硬件设备（TI Devices）及该许可的禁止逆向工程/反编译条款；上述限制不扩展至 GCC（`libgcc_s_dw2-1.dll`、`libstdc++-6.dll`）、MinGW-w64 Winpthreads（`libwinpthread-1.dll`）或其他开源运行库。
- 完整的来源、许可证文本及源码查找入口见 [licenses/THIRD_PARTY_NOTICES.md](../../licenses/THIRD_PARTY_NOTICES.md)。
- 采集运行时生成的 `CLI_LogFile.txt` 属于本地日志，已由 `.gitignore` 排除且不打入发行包。

## 文件缺失或更新时的官方获取方式

如本地目录缺少上述文件或需更换其他官方版本的 TI CLI，请从 TI 官方 Radar Toolbox 下载并从 `<radar_toolbox_4_00_00_05>\tools\Adc_Data_Capture_Tool_DCA1000_CLI\` 原样复制至本目录（便携版为 `_internal\src\bin\`）。详见 [docs/INSTALL_AND_BUILD.md](../../docs/INSTALL_AND_BUILD.md)。

---

# English

This directory manages the six unmodified runtime files originating from **TI Radar Toolbox `4.00.00.05`** (actual installation path `tools\Adc_Data_Capture_Tool_DCA1000_CLI\`; listed in the official manifest table as `tools\AdcDataCaptureTool_DCA1000CLI`, and directory names may vary across versions) as a single third-party runtime component set:

```text
DCA1000EVM_CLI_Control.exe
DCA1000EVM_CLI_Record.exe
RF_API.dll
libgcc_s_dw2-1.dll
libstdc++-6.dll
libwinpthread-1.dll
```

- These files are **not** covered by PyDCA1000's MIT License; each component remains governed by its original license. Copying all six files unmodified in this project does not restrict users from exercising their rights under applicable open-source licenses.
- TI Devices and no-reverse-engineering/decompilation restrictions apply **only** to components governed by the TI Text File License (`DCA1000EVM_CLI_Control.exe`, `DCA1000EVM_CLI_Record.exe`, `RF_API.dll`), and do **not** extend to GCC (`libgcc_s_dw2-1.dll`, `libstdc++-6.dll`), MinGW-w64 Winpthreads (`libwinpthread-1.dll`), or other open-source runtime libraries.
- See [licenses/THIRD_PARTY_NOTICES.md](../../licenses/THIRD_PARTY_NOTICES.md) for license texts and source-discovery information.
- Runtime-generated `CLI_LogFile.txt` is ignored by `.gitignore` and excluded from builds.
- If files are missing or need updating, copy the original files from official TI Radar Toolbox as described in [docs/INSTALL_AND_BUILD.md](../../docs/INSTALL_AND_BUILD.md).
