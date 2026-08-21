# 采集流程与工作流

> 发布说明：公开源码仓库不包含 TI EXE、DLL、官方 PDF 或 TI 示例配置。用户需按 [`INSTALL_AND_BUILD.md`](INSTALL_AND_BUILD.md) 自行补全 `src/bin/` 和 `chirp_configs/`。当前仅对 IWR6843 + DCA1000EVM 组合完成实际验证。

## DCA1000 采集步骤 (CaptureWorker._do_capture)

所有命令通过 `subprocess` 执行 `src/bin/DCA1000EVM_CLI_Control.exe`，cwd 固定为 `src/bin/` 以确保 DLL 依赖正确加载。Windows 下附加 `CREATE_NO_WINDOW` 标志隐藏控制台窗口。

```
Step 1: reset_ar_device  →  复位 AR 设备 (3s 等待)           [subprocess.run, 同步]
Step 2: fpga             →  配置 FPGA                       [subprocess.run, 同步]
Step 3: record           →  设置记录模式                     [subprocess.run, 同步]
Step 4: start_record     →  开始录制                         [Popen 异步, 常驻进程]
Step 5: UART chirp 配置  →  通过串口发送 .cfg 到雷达          [uart_sender.send_chirp_config]
Step 6: 等待录制         →  循环等待或倒计时                  [见下文录制模式]
Step 7: stop_record      →  正常结束或用户中断时停止录制
```

**Step 4 详解**: `start_record` 是常驻进程，录制期间保持运行。使用 `Popen` 异步启动，后台线程最多读取约 5 秒 stdout：检测到 `Success` 时继续，检测到 `fail`、`error` 或非零退出码时失败；若超时前没有出现明确成功或失败文本，当前实现仍可能继续执行。进程句柄保存在 `_start_record_proc`。同时通过 Win32 API **精确匹配窗口标题**（窗口标题是 exe 的完整路径，如 `<project>\src\bin\DCA1000EVM_CLI_Record.exe`），立即隐藏窗口（不等待）。

**注意**: 窗口可能会短暂闪烁，因为进程启动时窗口默认显示，然后才被隐藏代码隐藏。这是 Windows 控制台窗口的正常行为，无法完全避免。

**Step 5 详解**: 调用 `uart_sender.send_chirp_config()` 通过 UART 串口将 chirp .cfg 配置逐行发送到雷达。协议：8N1, 115200 baud, 逐字符 1ms 间隔发送。跳过 16 个预设忽略命令、注释行 (`%`) 和空行。`baudRate` 命令不发送到设备，仅用于切换串口波特率。每条命令发送后最多读取 3 次响应：
- `"Done"` → 成功，继续下一条
- `"Error"` → 终止执行
- `"not recognized"` → 命令不被识别，终止执行（不跳过）
- `"Debug:"` → 调试信息（如 `Init Calibration Status`），记录到日志，继续执行
- 连续 3 次读取均为空 → 当前实现会继续处理下一条命令，不会自动判定失败

**Step 7 详解**: `_run_stop_record()` 对 duration 模式做了容错处理——如果 `stop_record` 返回非零退出码且 stdout 包含 `"No record process"`，视为正常（DLL 已自动停止）。正常结束和 Step 6 用户中断都会进入 Step 7。若 `start_record` 成功后发生 UART 失败、配置阶段取消或未捕获路径异常，`run()` 的 `finally` 还会执行一次不发送 `finished` 信号的 best-effort `stop_record` 清理。

## 录制模式 (captureStopMode)

| UI 名称 | JSON 值 | JSON 参数 | Step 6 行为 |
|---------|---------|-----------|-------------|
| 不限时 (手动停止) | `infinite` | 无 | 循环等待 `_stop_requested` 或 `_cancelled` |
| 按时长 | `duration` | `durationToCapture_ms` | 倒计时等待 (设定秒数 + 1s 缓冲) |

### infinite 模式
- UI 按钮显示"停止录制"，点击后调用 `worker.request_stop()` 设置 `_stop_requested` 标志
- 状态栏实时显示已用时间: `正在采集... 45s` → `正在采集... 2m 30s` → `正在采集... 1h 5m 10s`
- worker 检测到标志后退出循环，进入 Step 7 调用 `stop_record`
- **取消采集**: 点击"取消"设置 `_cancelled` 标志，退出循环，执行 `stop_record`，发出 `finished(True, "用户中断录制，数据已保存")`

### duration 模式
- UI 按钮显示"取消采集"，点击后调用 `worker.cancel()` 设置 `_cancelled` 标志
- 状态栏实时显示倒计时: `正在采集... 剩余 0h 0m 10s` → `正在采集... 剩余 0h 0m 9s` ...
- DCA1000 文档 7.3 节: DLL 的 duration 计时器从收到第一个 packet 开始，而非 `start_record` 调用时刻，因此加 1s 缓冲
- DLL 会自动发送 `stop_record`，我们显式调用时可能得到 "No record process is running"，不算错误
- **取消采集**: 中断倒计时，立即执行 `stop_record`（可能得到 "No record process" 响应，视为正常），发出 `finished(True, "用户中断录制，数据已保存")`
- **日志输出顺序**: `[注意] DLL 计时从首个数据包开始...` → `正在录制中...` → 倒计时

### 时间格式化规则 (`_format_elapsed`)
| 时长范围 | 显示格式 |
|---------|---------|
| < 60 秒 | `Ns` (如 `45s`) |
| < 60 分钟 | `Nm Ns` (如 `2m 30s`) |
| ≥ 60 分钟 | `Nh Nm Ns` (如 `1h 5m 10s`) |

倒计时 (`_format_hms`) 始终显示完整 `Xh Xm Xs` 格式。

## 信号流

```
ConfigPanel._on_go()
    ↓ capture_requested(dict)
MainWindow._on_capture_requested()
    ↓ 1. 保存设置到 settings.json
    ↓ 2. 选择 JSON 模板 (自定义 或 设备默认)
    ↓ 3. patch_json_config() → 生成 datacard_current.json
    ↓ 4. bin 文件自动编号 (检查 prefix_Raw_0.bin 是否存在，递增基础前缀)
    ↓ 5. 组装 worker config dict
    ↓ 6. CaptureWorker.start()
    ↓
    ↓ worker 信号 → MainWindow 槽:
    ↓   log(str)          → _append_log()
    ↓   error(str)        → _on_worker_error()
    ↓   step_changed(str) → status_bar.showMessage()
    ↓   finished(bool,str)→ _on_worker_finished()
```

## JSON 配置修补 (json_patcher.py)

`patch_json_config()` 读取模板 JSON，修改以下字段后写入 `datacard_current.json`:

| JSON 字段 | 说明 |
|-----------|------|
| `fileBasePath` | 输出目录 (必须绝对路径，否则 CLI 报 error -4053) |
| `filePrefix` | 输出文件名前缀 (已自动编号，如 `test_1`) |
| `captureStopMode` | 停止模式 |
| `durationToCapture_ms` | duration 模式 (UI 时/分/秒 → 总秒数 × 1000) |
| `DCA1000IPAddress` | DCA1000 IP (可选) |
| `systemIPAddress` | 本机 IP (可选) |

## JSON 模板选择

程序不会从空白状态创建完整 DCA1000 JSON。用户应从 TI Radar Toolbox 的以下目录，将与设备匹配的基础 JSON 和启停 CFG 复制到项目 `chirp_configs/`：

```text
<radar_toolbox_4_00_00_05>\tools\AdcDataCaptureTool_DCA1000CLI\chirp_configs\
```

- 用户在 UI 中可选择自定义 JSON 配置文件；
- 留空则使用设备默认模板：`DEVICE_MAP[device_type].json_template`；
- `patch_json_config()` 读取基础模板后生成 `datacard_current.json`；
- `datacard_current.json` 是运行时产物，不能代替基础模板；
- 缺少对应模板时，采集流程会在启动 worker 前失败。

## 关键约束

- **fileBasePath 必须绝对路径**: `adc_data_file` 为相对路径时，以 `_project_root` 为基准 resolve 为绝对路径
- **subprocess cwd = src/bin/**: 确保 exe 能找到同目录的 DLL 依赖
- **CREATE_NO_WINDOW**: Windows 下所有 subprocess 调用附加此标志，防止弹出控制台窗口
- **start_record 进程管理**: 线程退出时只清理进程引用，不强制终止进程
- **Record.exe 窗口隐藏**: 精确匹配窗口标题（exe 完整路径），立即隐藏（不等待）。不控制窗口的关闭，由 DCA1000 CLI 自行管理。窗口可能会短暂闪烁，这是 Windows 控制台窗口的正常行为
- **取消与异常清理**: 录制开始前取消会直接结束线程；录制开始后的取消、UART 失败或异常会进入正常 Step 7 或 finally 中的 best-effort `stop_record` 清理
- **窗口关闭安全**: `closeEvent` 方法确保窗口关闭时 worker 线程安全退出，防止 "QThread: Destroyed while thread is still running" 错误

## bin 文件自动编号

DCA1000 生成的文件名格式为 `prefix_Raw_0.bin`，超过 1024MB 后自动拆分为 `prefix_Raw_1.bin` 等。

**编号逻辑** (在 `main_window.py` 中):
```python
file_prefix = base_prefix
idx = 0
while (adc_path.parent / f"{file_prefix}_Raw_0.bin").exists():
    idx += 1
    file_prefix = f"{base_prefix}_{idx}"
```

**示例** (假设用户设置 `adc_data_file = test.bin`):
| 采集次数 | file_prefix | 生成文件 |
|---------|-------------|---------|
| 第 1 次 | `test` | `test_Raw_0.bin` |
| 第 2 次 | `test_1` | `test_1_Raw_0.bin` |
| 第 3 次 | `test_2` | `test_2_Raw_0.bin` |

每次重启主界面后重新扫描，编号不持久化。

## 日志管理

### 应用日志 vs CLI 日志

项目中有两种不同的日志文件：

| 日志类型 | 文件位置 | 生成方 | 管理方式 |
|---------|---------|--------|---------|
| **应用日志** | 内存中（日志窗口） | 本程序 | 手动点击"保存日志"按钮保存到 .txt 文件 |
| **CLI 日志** | `src/bin/CLI_LogFile.txt` | DCA1000EVM_CLI_Control.exe | 点击"清除CLI日志"按钮清空，或手动删除 |

### 应用日志保存

点击"保存日志"按钮后：
1. 弹出文件保存对话框
2. 默认文件名格式：`capture_log_YYYYMMDD_HHMMSS.txt`（如 `capture_log_20240603_153022.txt`）
3. 默认保存位置：项目根目录
4. 用户可自由选择保存路径和文件名
5. 保存内容为日志窗口当前显示的所有文本

### CLI 日志清除

点击"清除CLI日志"按钮后：
- 清空 `src/bin/CLI_LogFile.txt` 文件内容（文件保留，内容置空）
- 该文件由 DCA1000 CLI 在每次执行命令时自动追加写入
- 长期不清理会持续增长，但不会影响程序功能

## cfg 配置注意事项

TI mmWave 雷达首次 `sensorStart` 要求"完整配置"，常见必选命令：
- `compRangeBiasAndRxChanPhase` — 天线相位/偏差校准补偿
- `measureRangeBiasAndRxChanPhase` — 天线校准测量
- `CQRxSatMonitor` / `CQSigImgMonitor` / `analogMonitor` — 信号质量监控

缺少这些命令会导致 `sensorStart` 返回: `"Full configuration must be given before sensor can be started the first time"`。

**`sensorStart: Debug: Init Calibration Status = 0x1ffe`** 是正常的调试输出，表示传感器启动成功并完成了内部校准。`0x1ffe` 是十六进制位掩码，代表校准状态信息。这不是错误，如果校准失败，雷达会返回 `Error` 而不是 `Debug:`。

## 已知问题

- **duration 模式实际时长偏差**: DLL 计时从首个数据包开始，而非 `start_record` 调用时刻，实际录制可能比设定值略短 1-2 秒（已通过 +1s 缓冲缓解）
- **cfg 命令兼容性**: 某些命令（如 `calibData`）在特定雷达型号上不被识别，现在会终止执行。编写 cfg 时需确认命令与雷达型号匹配。
- **波特率切换**: 当前的 `uart_sender.py` 逻辑在解析到 `baudRate` 时，只在本地 host 层面切换了 PySerial 波特率，未实际向雷达发送波特率切换命令。这会导致部分有需求切换波特率的配置可能执行失败，这在未来的版本中有待修复。
