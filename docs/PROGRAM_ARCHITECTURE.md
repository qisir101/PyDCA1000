# PyDCA1000 — 程序架构与 CLI 工具详解

> 发布边界：本仓库不重新分发 TI EXE、DLL 或官方 PDF。依赖补全和打包步骤见 [`INSTALL_AND_BUILD.md`](INSTALL_AND_BUILD.md)。

## 一、程序概述

本程序是一个基于 Python + PySide6 的 TI 毫米波雷达数据采集前端，其工作流参考 TI Radar Toolbox 中的 ADC Data Capture Tool。程序调用用户本地获取的 DCA1000EVM CLI，控制 DCA1000 采集板卡并保存原始 ADC 数据。代码包含多个设备族的配置映射，但当前仅对 IWR6843 + DCA1000EVM 完成实际验证。

### 1.1 核心功能

- **图形化界面**：配置 COM 口、设备型号、网络参数、采集模式等
- **配置修补**：读取用户补全的 DCA1000 基础 JSON 模板，根据界面输入生成当前采集配置
- **采集控制**：调用 DCA1000EVM CLI 工具完成数据采集
- **雷达配置**：通过 UART 串口发送 chirp 配置到雷达
- **日志管理**：实时显示采集日志，支持保存和清除
- **数据管理**：自动编号 .bin 文件，防止覆盖

### 1.2 技术栈

- **Python 3.13** + **PySide6** (Qt GUI 框架)
- **pyserial** (串口通信)
- **DCA1000EVM CLI** (TI 官方采集工具)
- **RF_API.dll** (DCA1000 数据接收库)

---

## 二、整体数据流

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           硬件数据流                                     │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│   ┌──────────┐      LVDS       ┌──────────┐     UDP      ┌──────────┐  │
│   │  雷达    │ ──────────────→ │ DCA1000  │ ───────────→ │   PC     │  │
│   │ (xWRxxx) │   (原始 ADC)    │  板卡    │   (4098)     │          │  │
│   └──────────┘                  └──────────┘              └──────────┘  │
│        ↑                              ↑                         │        │
│        │ UART                         │ Ethernet                │        │
│        │ (chirp 配置)                 │ (控制命令)              │        │
│        │                              │                         ↓        │
│   ┌──────────┐                  ┌──────────┐              ┌──────────┐  │
│   │  Python  │ ───────────────→ │   CLI    │              │  .bin    │  │
│   │  程序    │   (串口发送)      │  工具    │              │  文件    │  │
│   └──────────┘                  └──────────┘              └──────────┘  │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

### 2.1 数据流说明

1. **雷达配置**：Python 程序通过 UART 串口发送 chirp 配置到雷达，配置雷达的发射参数
2. **数据采集**：雷达启动后，通过 LVDS 接口将原始 ADC 数据传输到 DCA1000 板卡
3. **数据传输**：DCA1000 板卡将 LVDS 数据打包成 UDP 包，通过以太网发送到 PC
4. **数据接收**：DCA1000EVM_CLI_Record.exe 接收 UDP 数据包，进行解析、排序、补零
5. **数据存储**：将处理后的数据写入 .bin 文件

---

## 三、TI CLI 工具详解

程序使用两个由用户从 TI 官方 Radar Toolbox 自行复制的 CLI 工具。公开仓库中的 `src/bin/` 默认仅保留说明文件：

### 3.1 DCA1000EVM_CLI_Control.exe

**作用**：DCA1000 控制 CLI，负责配置 DCA1000 板卡、控制采集流程

**调用方式**：
```python
subprocess.run([exe, command, json_cfg], cwd=src/bin/)
```

**支持的命令**：

| 命令 | 作用 | 参数 | 返回值 |
|------|------|------|--------|
| `reset_ar_device` | 复位 AR 设备（雷达） | JSON 配置文件路径 | `Reset AR Device command : Success` |
| `fpga` | 配置 DCA1000 的 FPGA | JSON 配置文件路径 | `FPGA Configuration command : Success` |
| `record` | 设置记录模式 | JSON 配置文件路径 | `Configure Record command : Success` |
| `start_record` | 开始录制（启动 Record.exe） | JSON 配置文件路径 | `Start Record command : Success` |
| `stop_record` | 停止录制 | JSON 配置文件路径 | `Stop Record command : Success` |

**工作流程**：
1. 读取 JSON 配置文件，获取网络配置、采集参数
2. 通过以太网（端口 4096）向 DCA1000 发送控制命令
3. 配置 DCA1000 的 FPGA、网络、采集模式
4. 启动 Record.exe 进程进行数据接收

**依赖库**：
- `RF_API.dll` - DCA1000 射频 API 库
- `libgcc_s_dw2-1.dll`, `libstdc++-6.dll`, `libwinpthread-1.dll` - MinGW 运行时库

### 3.2 DCA1000EVM_CLI_Record.exe

**作用**：DCA1000 录制 CLI，负责接收 UDP 数据包、处理数据、写入 .bin 文件

**启动方式**：
- 由 `DCA1000EVM_CLI_Control.exe` 的 `start_record` 命令启动
- 作为常驻进程运行，直到 `stop_record` 命令发送

**主要功能**：

#### 3.2.1 数据接收

- 监听 UDP 端口 4098（DCA1000DataPort）
- 接收 DCA1000 板卡发送的 ADC 数据包

#### 3.2.2 数据处理

| 处理步骤 | 说明 | 是否可配置 |
|---------|------|-----------|
| **去除报文头** | 去除 UDP 数据包的 DCA1000 包头 | ❌ 固定执行 |
| **乱序检测** | 检测数据包的序号，识别乱序包 | ❌ 固定执行 |
| **丢包检测** | 检测缺失的数据包 | ❌ 固定执行 |
| **补零处理** | 对缺失的数据包进行补零 | ❌ 固定执行 |
| **字节重排序** | 对数据字节进行重排序 | ✅ `reorderEnable` |
| **MSB 切换** | 切换最高有效位 | ✅ `MSBToggle` |
| **序号存储** | 在 .bin 文件中存储包序号 | ✅ `sequenceNumberEnable` |

#### 3.2.3 数据存储

- 根据 JSON 配置中的 `fileBasePath` 和 `filePrefix` 生成文件名
- 文件格式：`{filePrefix}_Raw_0.bin`, `{filePrefix}_Raw_1.bin`, ...
- 每个文件最大 1024MB（由 `maxRecFileSize_MB` 配置）
- 超过大小限制后自动创建新文件

#### 3.2.4 日志记录

生成 CSV 日志文件，记录：
- `Out of sequence count` - 乱序包数量
- `Dropped packet offset` - 丢包偏移位置
- `Number of zero filled packets` - 补零包数量
- `Number of zero filled bytes` - 补零字节数
- `First/Last packet ID` - 首尾包 ID
- `Number of received packets` - 接收包总数
- `Capture start/end time` - 采集起止时间

**窗口特性**：
- 启动时会显示控制台窗口
- 窗口标题为 exe 的完整路径（如 `C:\...\DCA1000EVM_CLI_Record.exe`）
- Python 程序通过 Win32 API 隐藏此窗口

---

## 四、JSON 配置文件详解

程序在采集前会生成 `datacard_current.json` 文件，作为 CLI 工具的输入。

该文件不是从空白状态生成。程序必须先读取 `chirp_configs/` 中的完整基础模板，例如 `datacard_config.json`，再修改输出路径、文件名前缀、IP 地址和停止模式等字段。基础 JSON、`sensor_restart*.cfg`、`sensor_stop*.cfg` 以及用户选择的 chirp CFG 应从 TI Radar Toolbox 的以下目录按设备需要复制：

```text
<radar_toolbox_4_00_00_05>\tools\AdcDataCaptureTool_DCA1000CLI\chirp_configs\
```

`datacard_current.json` 是运行时产物，不能代替基础模板。

### 4.1 JSON 配置结构

```json
{
  "DCA1000Config": {
    "dataLoggingMode": "raw",           // 数据记录模式
    "dataTransferMode": "LVDSCapture",  // 数据传输模式
    "dataCaptureMode": "ethernetStream", // 数据采集模式
    "lvdsMode": 2,                      // LVDS 模式
    "dataFormatMode": 3,                // 数据格式模式
    "packetDelay_us": 25,               // 包延迟（微秒）

    "ethernetConfig": {                 // 网络配置
      "DCA1000IPAddress": "192.168.33.180",
      "DCA1000ConfigPort": 4096,
      "DCA1000DataPort": 4098
    },

"captureConfig": {                  // 采集配置
      "fileBasePath": "C:\\...\\data",  // 输出目录（必须绝对路径）
      "filePrefix": "test",             // 文件名前缀
      "maxRecFileSize_MB": 1024,        // 单文件最大大小
      "sequenceNumberEnable": 1,        // 是否存储包序号
      "captureStopMode": "duration",    // 停止模式
      "durationToCapture_ms": 5000      // 采集时长（毫秒）
    },

    "dataFormatConfig": {               // 数据格式配置
      "MSBToggle": 0,                   // MSB 切换
      "reorderEnable": 1                // 字节重排序
    }
  }
}
```

### 4.2 关键配置项

| 配置项 | 作用 | 注意事项 |
|--------|------|----------|
| `fileBasePath` | 输出文件目录 | **必须是绝对路径**，否则 CLI 报 error -4053 |
| `filePrefix` | 文件名前缀 | 程序会自动添加 `_Raw_0` 等后缀 |
| `captureStopMode` | 停止模式 | `infinite`（手动停止）或 `duration`（按时长） |
| `durationToCapture_ms` | 采集时长 | 仅 duration 模式有效，单位毫秒 |
| `sequenceNumberEnable` | 存储包序号 | 1=存储，0=不存储 |
| `reorderEnable` | 字节重排序 | 1=启用，0=禁用 |

---

## 五、UART 串口通信

程序通过 UART 串口向雷达发送 chirp 配置，控制雷达的发射参数。

### 5.1 通信协议

| 参数 | 值 |
|------|-----|
| 波特率 | 115200（默认） |
| 数据位 | 8 |
| 停止位 | 1 |
| 校验位 | 无 |
| 超时 | 10 秒 |
| 终止符 | 标准设备: `\n`，低功耗设备: `\r\n` |

### 5.2 发送流程

1. 打开串口（如 COM10）
2. 读取 .cfg 配置文件
3. 逐行发送命令（每字符间隔 1ms）
4. 等待设备响应（最多 3 次尝试）
5. 根据响应判断成功/失败

### 5.3 响应处理

| 响应 | 含义 | 处理方式 |
|------|------|----------|
| `Done` | 命令成功 | 继续下一条 |
| `Error` | 命令失败 | 终止执行 |
| `not recognized` | 命令不被识别 | 终止执行 |
| `Debug:` | 调试信息 | 记录日志，继续执行 |

### 5.4 特殊命令处理

- `sensorStop` - 停止雷达
- `sensorStart` - 启动雷达（开始输出 LVDS 数据）
- `baudRate` - 切换波特率（不发送到设备，仅切换串口波特率）

### 5.5 跳过的命令

程序会跳过 16 个预设忽略命令：
- `dynamicRACfarCfg`, `staticRACfarCfg`
- `dynamicRangeAngleCfg`, `dynamic2DAngleCfg`, `staticRangeAngleCfg`
- `antGeometry0`, `antGeometry1`, `antPhaseRot`
- `fovCfg`, `numZones`, `totNumRows`
- `sensorPosition`, `occStateMach`, `interiorBounds`
- `cuboidDef`, `zoneNeighDef`

---

## 六、采集流程详解

### 6.1 完整采集流程

```
用户点击"Go!"按钮
    ↓
生成 datacard_current.json（根据用户配置）
    ↓
启动 CaptureWorker 线程
    ↓
Step 1: reset_ar_device
    ├─ 复位 AR 设备（雷达）
    └─ 等待 3 秒
    ↓
Step 2: fpga
    └─ 配置 DCA1000 的 FPGA
    ↓
Step 3: record
    └─ 设置记录模式
    ↓
Step 4: start_record
    ├─ 启动 DCA1000EVM_CLI_Record.exe（常驻进程）
    ├─ 最多读取约 5 秒输出；无明确结果时当前实现可能继续
    └─ 隐藏 Record.exe 窗口
    ↓
Step 5: UART 发送 chirp 配置
    ├─ 通过串口发送 .cfg 到雷达
    └─ 雷达启动，开始输出 LVDS 数据
    ↓
Step 6: 等待录制
    ├─ infinite 模式: 循环等待用户点击停止
    └─ duration 模式: 倒计时等待
    ↓
Step 7: stop_record
    └─ 发送停止命令，Record.exe 退出
    ↓
采集完成，显示日志
```

### 6.2 错误处理

| 错误场景 | 处理方式 |
|---------|----------|
| CLI 命令返回非零退出码 | 显示错误，终止采集 |
| UART 发送失败 | 显示错误，并在 worker finally 中尝试停止已启动的录制进程 |
| 命令超时（30 秒） | 显示错误，终止采集 |
| 用户取消采集 | 执行 stop_record，保存已采集数据 |

---

## 七、数据文件说明

### 7.1 .bin 文件

- **文件名**：`{filePrefix}_Raw_0.bin`, `{filePrefix}_Raw_1.bin`, ...
- **内容**：原始 ADC 数据（已去除包头、重排序、补零）
- **格式**：二进制文件，需要根据雷达配置解析
- **大小**：每个文件最大 1024MB（可配置）

### 7.2 日志文件

- **CLI_LogFile.txt** - DCA1000 CLI 生成的日志
  - 位置：`src/bin/CLI_LogFile.txt`
  - 内容：CLI 命令执行日志
  - 可通过"清除CLI日志"按钮清空

- **CSV 日志** - 数据包统计日志
  - 位置：由 DCA1000EVM_CLI 自动生成
  - 内容：丢包、乱序、补零统计

### 7.3 配置文件

- **settings.json** - 用户设置
  - 位置：项目根目录
  - 内容：COM 口、设备型号、IP 地址等
  - 运行时自动保存

- **datacard_current.json** - 当前采集配置
  - 位置：`chirp_configs/datacard_current.json`
  - 内容：根据用户输入生成的 JSON 配置
  - 每次采集前重新生成

---

## 八、关键约束与注意事项

### 8.1 路径约束

- **fileBasePath 必须绝对路径**：相对路径会导致 CLI 报 error -4053
- **subprocess cwd = src/bin/**：确保 exe 能找到同目录的 DLL 依赖
- **CREATE_NO_WINDOW**：Windows 下所有 subprocess 调用附加此标志

### 8.2 进程管理

- **start_record 是常驻进程**：录制期间保持运行
- **窗口隐藏**：通过 Win32 API 精确匹配窗口标题隐藏 Record.exe 窗口
- **进程清理**：线程退出时只清理引用，不强制终止进程

### 8.3 时间约束

- **duration 模式计时**：从收到第一个 packet 开始，而非 start_record 调用时刻
- **加 1s 缓冲**：实际录制可能比设定值略短 1-2 秒

### 8.4 取消采集

- **infinite 模式**：设置 `_stop_requested` 标志，执行 stop_record
- **duration 模式**：设置 `_cancelled` 标志，执行 stop_record
- **两种模式都会保存已采集的数据**

---

## 九、调试与故障排查

### 9.1 常见问题

| 问题 | 可能原因 | 解决方案 |
|------|---------|----------|
| CLI 报 error -4053 | fileBasePath 不是绝对路径 | 检查 JSON 配置 |
| UART 发送失败 | COM 口被占用或波特率错误 | 检查设备连接和配置 |
| Record.exe 窗口未隐藏 | 窗口标题不匹配 | 检查窗口标题格式 |
| 采集数据为空 | 雷达未启动或 LVDS 连接错误 | 检查雷达配置和硬件连接 |

### 9.2 日志分析

- **CLI 日志**：查看 `CLI_LogFile.txt` 了解命令执行情况
- **CSV 日志**：查看丢包、乱序统计，判断数据质量
- **应用日志**：查看 GUI 日志窗口，了解采集流程

### 9.3 性能优化

- **packetDelay_us**：调整 UDP 包延迟，平衡吞吐量和稳定性
- **maxRecFileSize_MB**：调整单文件大小，避免文件过大
- **网络配置**：确保 PC 和 DCA1000 在同一子网，减少网络延迟

---

## 十、总结

本程序通过调用用户本地补全的 TI DCA1000EVM CLI 工具，实现雷达数据采集流程：

1. **配置生成**：读取基础 JSON 模板，并根据用户输入生成 `datacard_current.json`
2. **硬件配置**：通过 CLI 命令配置 DCA1000 板卡
3. **雷达配置**：通过 UART 串口发送 chirp 配置
4. **数据采集**：DCA1000EVM_CLI_Record.exe 接收和处理数据
5. **数据存储**：将处理后的数据写入 .bin 文件

程序的核心价值在于：
- 提供图形化界面，简化配置流程
- 自动处理配置文件生成和文件编号
- 实时显示采集日志和状态
- 提供灵活的采集模式（不限时/按时长）
