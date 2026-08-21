# TI DCA1000 CLI 运行文件说明

公开仓库不会包含 Texas Instruments 的 DCA1000 CLI 可执行文件及其依赖 DLL。

在从源码运行 PyDCA1000 或使用 PyInstaller 打包 Windows 程序之前，请先从官方 **TI Radar Toolbox** 中获取所需文件。

本项目主要基于以下版本开发和测试：

- TI Radar Toolbox：`4.00.00.05`
- TI 工具目录：`tools\Adc_Data_Capture_Tool_DCA1000_CLI\`

请从上述目录中，将以下文件原样复制到本目录：

```text
DCA1000EVM_CLI_Control.exe
DCA1000EVM_CLI_Record.exe
RF_API.dll
libgcc_s_dw2-1.dll
libstdc++-6.dll
libwinpthread-1.dll
```

复制完成后，本地目录应类似：

```text
src/bin/
├─ README.md
├─ DCA1000EVM_CLI_Control.exe
├─ DCA1000EVM_CLI_Record.exe
├─ RF_API.dll
├─ libgcc_s_dw2-1.dll
├─ libstdc++-6.dll
└─ libwinpthread-1.dll
```

这些 TI 与第三方运行文件不受 PyDCA1000 项目 MIT License 覆盖，仍适用其各自的许可证条款。

请不要将这些本地补全的 EXE 和 DLL 提交到公开仓库。本项目的 `.gitignore` 已默认排除这些文件。

完整的依赖补全、配置、运行和打包步骤见：

```text
docs/INSTALL_AND_BUILD.md
```
