# 原始 ADC 数据格式与解析说明（QIQI）

[English section](#english)

本文档说明 PyDCA1000 在已验证硬件与示例配置下采集的原始 ADC `.bin` 数据格式、QIQI 与 IIQQ 的差异、复数重建、四子图 IF 波形含义以及合成数据验证边界。

## 一、已验证适用范围

仅针对以下固定配置组合完成对照核实：

- **硬件**：IWR6843ISK-ODS + DCA1000EVM（TI Radar Toolbox `4.00.00.05` CLI）
- **雷达示例配置**（`configs/IWR6843ISK-ODS_demo.cfg`）：`dfeDataOutputMode 1`、`channelCfg 15 1 0`（4 RX / 1 TX）、`adcCfg 2 1`（16-bit 复数 1x）、`adcbufCfg -1 0 1 1 1`（复数、`SampleSwap=1` Q 在前、`ChanInterleave=1` 非交错）、`lvdsStreamCfg -1 0 1 0`（无包头，仅 ADC）
- **DCA1000 示例配置**（`configs/DCA1000EVM_demo.json`）：`dataLoggingMode="raw"`、`lvdsMode=2`、`dataFormatMode=3`（16-bit）、`reorderEnable=1`、`dataType="complex"`

> 切勿将该 16-bit QIQI 复数布局直接推广至低功耗设备（`xWRL6432/xWRL1432/xWRL6844`）、IIQQ 模式、实数模式或含 LVDS 包头的数据。

## 二、QIQI 格式与 `[frame, chirp, rx, sample]` 维度

当 `reorderEnable = 1` 且 `adcbufCfg` 设为 `SampleSwap = 1`、`ChanInterleave = 1` 时，`*_Raw_0.bin` 为小端有符号 16-bit 整数（`int16`）的 **QIQI** 流（与 TI 参考采集脚本 `xWR6843/xWR1843/xWR1642` 分支一致）：

```text
raw_int16:  [ Q0,  I0,  Q1,  I1,  Q2,  I2,  ... ]
complex64:  I0 + j*Q0,  I1 + j*Q1,  I2 + j*Q2, ...   (先转 float32 再构造 complex64)
```

内存从最快变化到最慢变化依次为 `sample -> rx -> chirp -> frame`，在 NumPy（C 顺序）中重组为 `[frame, chirp, rx, sample]`：

| 参数 | 固定示例值 |
| --- | --- |
| RX / TX 通道 | `4` (RX0–RX3) / `1` (TX0) |
| 每 Chirp 采样点 / 采样率 | `256` / `5 MHz`（采样间隔 `0.2 μs`） |
| 每帧 Chirp 数 / 帧周期 | `16` / `50 ms`（`Idle=100 μs`, `ADC Start=8 μs`, `Ramp End=60 μs`） |
| 单帧字节数 | `16 × 4 × 256 × 2 (Q,I) × 2 B = 65,536 B` |
| 前 10 秒读取量 | `200` 完整帧 = `13,107,200 B`（仅从文件头按需读取，绝不补零） |

## 三、四子图 IF 波形说明（概览 vs. 单 Chirp 局部）

`examples/parse_adc_data.py` 与 `ADC_Demo.exe` 在同一张 Figure 内绘制四个子图，使用**两组相互独立的 X 轴**：

1. **上两幅（完整物理时间概览，共享 X 轴，单位：秒）**：
   - 显示所选 RX 在前 10 秒（实际加载窗口 `[0, actual_duration_s]`）内的 I（实部）和 Q（虚部），默认保留全部 `200 × 16 × 256 = 819,200` 个样点，在**每个 Chirp 与 Frame 之间插入 `NaN`** 断开空闲间隔。
   - 由于 10 秒内压缩了 200 帧高频波形且帧占空比仅约 5.12%，概览图呈现密集的帧状竖线属于正常视觉压缩现象，用于确认采集连续性、包络幅度及饱和情况。
2. **下两幅（单 Chirp 快时间波形，共享另一独立 X 轴，单位：μs）**：
   - 显示指定 `adc_data[frame_index, chirp_index, rx_index, :]` 的全部 256 个样点（不受概览抽样影响）。
   - 横轴为 `np.arange(256) / 5e6 * 1e6`（`0.0` 至 `51.0 μs`，步长 `0.2 μs`），表示**相对于该 Chirp ADC 采样起始时刻的快时间**（非绝对物理时间），用于直接观察中频（IF）正弦振荡细节。

## 四、合成数据验证边界

项目提供 `examples/generate_synthetic_adc.py` 生成 15 秒（300 帧，19,660,800 字节）的合成 QIQI 测试文件（包含 250 kHz 与 625 kHz 两个中频分量、RX 相位差、慢时间相位变化与固定随机种子）。合成数据仅用于离线验证解析、维度与四子图绘图逻辑，**不代表真实雷达测量数据，也不替代实际硬件采集验证**。

---

# English

This document describes the verified raw ADC `.bin` binary layout (QIQI), complex reconstruction, the 4-subplot IF visualization, and synthetic validation boundaries.

## 1. Verified Scope

Verified only for:

- **Hardware**: IWR6843ISK-ODS + DCA1000EVM (TI Radar Toolbox `4.00.00.05` CLI)
- **Demo CFG** (`configs/IWR6843ISK-ODS_demo.cfg`): `dfeDataOutputMode 1`, `channelCfg 15 1 0` (4 RX / 1 TX), `adcCfg 2 1` (16-bit complex 1x), `adcbufCfg -1 0 1 1 1` (complex, `SampleSwap=1` Q-first, `ChanInterleave=1` non-interleaved), `lvdsStreamCfg -1 0 1 0` (no LVDS header, ADC only)
- **Demo JSON** (`configs/DCA1000EVM_demo.json`): `dataLoggingMode="raw"`, `lvdsMode=2`, `dataFormatMode=3` (16-bit), `reorderEnable=1`, `dataType="complex"`

> Do not generalize this 16-bit QIQI layout to low-power devices (`xWRL6432/xWRL1432/xWRL6844`), IIQQ streams, real-only streams, or files with LVDS headers.

## 2. QIQI Decoding and `[frame, chirp, rx, sample]` Shape

Little-endian signed `int16` pairs are ordered `Q0, I0, Q1, I1, ...` and cast to `float32` before forming `complex64` (`I + 1j*Q`). Memory varies fastest-to-slowest as `sample -> rx -> chirp -> frame`, yielding NumPy C-order shape `(num_frames, 16, 4, 256)` (`65,536 B/frame`; first `10 s` = `200` complete frames = `13,107,200 B`, read from the head of the file without zero-padding).

## 3. Four-Subplot IF Figure (Overview vs. Single-Chirp Fast Time)

`examples/parse_adc_data.py` and `ADC_Demo.exe` render four subplots in one figure using **two independent X axes**:

1. **Top 2 subplots (Overview, shared X axis in seconds)**: full loaded physical window `[0, actual_duration_s]` for I and Q of the selected RX, retaining all `819,200` samples by default with `NaN` gaps between every chirp and frame. Vertical frame bars are expected due to dense high-frequency compression over 10 s.
2. **Bottom 2 subplots (Single-Chirp Detail, separate shared X axis in μs)**: all 256 samples of `adc_data[frame_index, chirp_index, rx_index, :]` against `np.arange(256) / 5e6 * 1e6` (`0.0`–`51.0 μs`, `0.2 μs` step), representing **fast time relative to ADC sampling start** (not absolute physical time), revealing individual IF oscillations clearly.

## 4. Synthetic Data Boundary

`examples/generate_synthetic_adc.py` produces a 15 s (300-frame, 19,660,800-byte) synthetic QIQI file with two tones (250 kHz and 625 kHz), RX phase shifts, slow-time phase progression, and fixed seed `6843`. Synthetic files validate parsing and plotting offline only and are **not measured radar data**.
