# configs 配置目录说明

[English](#english)

本目录用于存放 PyDCA1000 所需的雷达 Chirp 配置文件（`.cfg`）、DCA1000EVM 配置文件（`.json`）以及运行时生成的本地配置（替代旧版 `chirp_configs/`）。

## 1. 仓库内置示例配置（已验证组合）

本目录包含以下两个示例文件，对应已验证硬件组合 **IWR6843ISK-ODS + DCA1000EVM**：

- `configs/IWR6843ISK-ODS_demo.cfg`（4 RX / 1 TX / 256 采样 / 5000 ksps / 16 loops / 50 ms / `adcbufCfg -1 0 1 1 1` / `lvdsStreamCfg -1 0 1 0`）
- `configs/DCA1000EVM_demo.json`（`dataLoggingMode="raw"` / `lvdsMode=2` / `dataFormatMode=3` / `reorderEnable=1`）

默认设备 `xWR6843/xWR1843/xWR1642` 下，“自定义 JSON”留空时优先查找 `DCA1000EVM_demo.json`，不存在时回退查找 `datacard_config.json`。其他设备（`xWRL6432/xWRL1432`、`xWRL6844`）保持独立模板名且尚未完成全面硬件验证。用户本地新增的其他 `.cfg` / `.json` 默认被 `.gitignore` 忽略，也不会被 `build.spec` 白名单打入发行包。

## 2. 运行时本地文件（不公开、不打包）

- `settings.json`：本地持久化设置（COM 口、路径、IP、录制模式、语言）。
- `datacard_current.json`：每次采集前由基础模板动态修补生成的临时配置。

许可证与第三方声明详见 [licenses/THIRD_PARTY_NOTICES.md](../licenses/THIRD_PARTY_NOTICES.md)。

---

# English

This directory stores radar `.cfg` files, DCA1000EVM `.json` templates, and runtime-generated local settings (replacing legacy `chirp_configs/`).

- Included verified examples for **IWR6843ISK-ODS + DCA1000EVM**: `configs/IWR6843ISK-ODS_demo.cfg` and `configs/DCA1000EVM_demo.json`.
- Runtime-only files (`settings.json`, `datacard_current.json`) and any additional user-local `.cfg`/`.json` files are ignored by `.gitignore` and excluded from the `build.spec` release whitelist.
- See [licenses/THIRD_PARTY_NOTICES.md](../licenses/THIRD_PARTY_NOTICES.md) for third-party notices.
