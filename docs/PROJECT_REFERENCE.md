# PyDCA1000 — 项目模块参考

## 项目定位

PyDCA1000 是一个基于 Python 和 PySide6 的 Windows 图形化采集前端。它通过用户本地补全的 TI DCA1000EVM CLI 控制采集卡，并通过 UART 向雷达发送 chirp 配置。

当前硬件验证范围为 **IWR6843 + DCA1000EVM**。代码包含 xWRL6432/xWRL1432、xWRL6844 等设备映射，但尚不能视为已验证支持。

公开源码仓库不包含 TI EXE、DLL、官方 PDF、MATLAB 原始工具副本或 TI 示例配置。CLI、JSON 和 CFG 的本地补全方法见 [`INSTALL_AND_BUILD.md`](INSTALL_AND_BUILD.md)。

---

## 一、目录结构

```text
PyDCA1000/
├─ chirp_configs/
│  ├─ .gitkeep                          数据目录占位
│  ├─ *.cfg                             可公开的雷达配置示例
│  ├─ datacard_config*.json             用户从 TI 工具箱本地补全的 DCA1000 模板
├─ data/
│  └─ .gitkeep                          数据目录占位
├─ docs/
│  ├─ INSTALL_AND_BUILD.md              依赖补全、配置、运行和打包
│  ├─ PROGRAM_ARCHITECTURE.md           架构与 CLI 说明
│  ├─ PROJECT_REFERENCE.md              本文档
│  └─ WORKFLOW_ANALYSIS.md              采集流程说明
├─ src/
│  ├─ bin/
│  │  └─ .gitkeep                       数据目录占位
│  ├─ core/
│  │  ├─ capture_worker.py              采集工作线程
│  │  ├─ device_config.py               设备与模板映射
│  │  ├─ json_patcher.py                DCA1000 JSON 修补
│  │  ├─ settings_manager.py            用户设置持久化
│  │  └─ uart_sender.py                 UART 配置发送
│  └─ gui/
│     ├─ config_panel.py                参数输入面板
│     └─ main_window.py                 主窗口和流程编排
├─ .gitattributes                       文本换行和二进制属性
├─ .gitignore                           运行文件与第三方二进制排除规则
├─ build.spec                           PyInstaller one-folder 配置
├─ LICENSE                              项目源码 MIT License
├─ main.py                              程序入口
├─ README.md                            中文主页
├─ README_EN.md                         English README
├─ requirements.txt                     Python 运行依赖
└─ THIRD_PARTY_NOTICES.md               第三方组件声明
```

公开仓库不包含 TI 示例配置。克隆后，用户应从以下目录将与设备匹配的 `datacard_config*.json`、`sensor_restart*.cfg`、`sensor_stop*.cfg` 和 chirp CFG 复制到项目的 `chirp_configs/`：

```text
<radar_toolbox_4_00_00_05>\tools\AdcDataCaptureTool_DCA1000CLI\chirp_configs\
```

`datacard_current.json` 由程序运行时生成，不是基础模板。

---

## 二、模块说明

### 2.1 `main.py`

职责：

- 设置 Qt 高 DPI 舍入策略；
- 创建 `QApplication`；
- 应用 `Fusion` 风格；
- 创建并展示 `MainWindow`。

Python 语法最低要求为 3.10。

### 2.2 `src/gui/main_window.py`

主窗口负责把 UI 输入转换为采集任务。

主要流程：

1. 从 `ConfigPanel` 收集配置；
2. 保存用户设置到 `settings.json`；
3. 选择默认或自定义 DCA1000 JSON 模板；
4. 计算输出目录和自动递增的文件前缀；
5. 调用 `patch_json_config()` 生成 `datacard_current.json`；
6. 创建并启动 `CaptureWorker`；
7. 将 worker 日志、错误、状态和完成信号连接到 GUI。

主要方法：

| 方法 | 职责 |
|---|---|
| `_on_capture_requested()` | 保存设置、生成 JSON、构建 worker 参数 |
| `_start_worker()` | 启动线程并冻结输入控件 |
| `_on_cancel()` | 根据停止模式发送停止或取消请求 |
| `_on_worker_finished()` | 恢复 UI 并显示结果 |
| `_on_clear_cli_log()` | 清空 `src/bin/CLI_LogFile.txt` |
| `_on_save_log()` | 保存当前应用日志窗口内容 |
| `closeEvent()` | 窗口关闭前请求 worker 停止并等待退出 |

### 2.3 `src/gui/config_panel.py`

配置面板包含：

- COM 口；
- 设备类型；
- 本机和 DCA1000 IP；
- 可选的自定义 DCA1000 JSON；
- 雷达 chirp CFG；
- ADC 输出路径；
- 手动停止或按时长停止模式。

当前 COM 口列表固定为 COM1–COM100，没有动态枚举系统串口。

### 2.4 `src/core/capture_worker.py`

`CaptureWorker` 继承 `QThread`，按顺序执行：

```text
reset_ar_device
    ↓
fpga
    ↓
record
    ↓
start_record
    ↓
UART 发送 chirp 配置
    ↓
等待手动停止或时长结束
    ↓
stop_record
```

关键点：

- CLI 的工作目录固定为 `src/bin/`，确保 DLL 可被加载；
- Windows 下使用 `CREATE_NO_WINDOW`；
- `start_record` 通过 `Popen` 启动；
- worker 在正常停止后清除进程引用；若 UART 失败、取消或异常跳过正常停止路径，`run()` 的 finally 会尝试 best-effort `stop_record`；
- `start_record` 5 秒内没有明确成功/失败文本时，当前实现可能继续执行；
- duration 模式会容忍 DLL 已自动停止导致的 `No record process` 响应；
- `cancel()` 和 `request_stop()` 仅设置标志，最终结果由线程主流程在执行 `stop_record` 后发出；
- 用户中断并成功停止时，当前实现发送 `finished(True, "用户中断录制，数据已保存")`。

### 2.5 `src/core/uart_sender.py`

UART 参数：

| 参数 | 当前值 |
|---|---|
| 初始波特率 | 115200 |
| 数据格式 | 8N1 |
| 读取超时 | 10 秒 |
| 发送节奏 | 每字符约 1 ms |
| 标准设备终止符 | `\n` |
| 低功耗设备终止符 | `\r\n` |

当前预设忽略 16 个命令。响应处理：

- 包含 `Done`：该命令成功；
- 包含 `Error`：终止；
- 包含 `not recognized`：终止；
- 包含 `Debug:`：记录并继续；
- 连续 3 次读取为空：当前实现继续下一条命令，不自动判定失败。

`baudRate` 行当前不会先发送给雷达，只会关闭并按新波特率重新打开 PC 串口。这是已知限制。

### 2.6 `src/core/device_config.py`

当前映射：

| 设备条目 | 低功耗 | JSON 模板 | restart CFG | stop CFG |
|---|---:|---|---|---|
| `xWR6843/xWR1843/xWR1642` | 否 | `datacard_config.json` | `sensor_restart.cfg` | `sensor_stop.cfg` |
| `xWRL6432/xWRL1432` | 是 | `datacard_config_lowPower.json` | `sensor_restart_lowPower.cfg` | `sensor_stop_lowPower.cfg` |
| `xWRL6844` | 是 | `datacard_config_L6844.json` | `sensor_restart_lowPower.cfg` | `sensor_stop_lowPower.cfg` |

映射存在不代表对应硬件已经通过测试。

### 2.7 `src/core/json_patcher.py`

修改字段：

| JSON 路径 | 来源 |
|---|---|
| `captureConfig.fileBasePath` | 输出目录绝对路径 |
| `captureConfig.filePrefix` | 自动编号后的前缀 |
| `captureConfig.captureStopMode` | UI 停止模式 |
| `captureConfig.durationToCapture_ms` | UI 时长 |
| `ethernetConfig.DCA1000IPAddress` | DCA1000 IP |
| `ethernetConfigUpdate.DCA1000IPAddress` | DCA1000 IP |
| `ethernetConfigUpdate.systemIPAddress` | 本机 IP |

模板结构不符合预期时，当前实现会抛出 `KeyError` 或 JSON 解析异常，由主窗口显示错误。

### 2.8 `src/core/settings_manager.py`

`settings.json` 保存：

- COM 口；
- 设备类型；
- chirp CFG 路径；
- ADC 输出路径；
- UART 波特率；
- 网络参数；
- 自定义 JSON；
- 停止模式和时长。

该文件可能包含本机用户名、绝对路径和实验目录，因此已被 `.gitignore` 排除。

---

## 三、文件命名和防覆盖

用户输入：

```text
data/test.bin
```

DCA1000 实际生成：

```text
data/test_Raw_0.bin
```

若该文件已存在，程序依次尝试：

```text
test_1_Raw_0.bin
test_2_Raw_0.bin
...
```

超过 CLI 的单文件大小限制时，CLI 可能继续生成 `_Raw_1.bin`、`_Raw_2.bin` 等文件。

---

## 四、运行时和构建依赖

### Python 运行依赖

- PySide6
- pyserial

### TI 运行依赖

用户必须自行复制到 `src/bin/`：

```text
DCA1000EVM_CLI_Control.exe
DCA1000EVM_CLI_Record.exe
RF_API.dll
libgcc_s_dw2-1.dll
libstdc++-6.dll
libwinpthread-1.dll
```

### 构建依赖

- PyInstaller

`build.spec` 不再包含开发者本机的 Anaconda `ffi.dll` 绝对路径。PyInstaller 会通过正常 hook 收集 Python/PySide6 依赖，并在缺少 TI 运行文件时提前报错。

---

## 五、打包输出

执行：

```powershell
pip install pyinstaller
pyinstaller --clean --noconfirm build.spec
```

输出：

```text
dist/PyDCA1000/PyDCA1000.exe
```

这是 one-folder 模式。必须分发整个 `dist/PyDCA1000/`，不能只复制主 EXE。

完整流程见 [`INSTALL_AND_BUILD.md`](INSTALL_AND_BUILD.md)。
