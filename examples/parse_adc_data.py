"""
PyDCA1000 独立原始 ADC 解析示例（固定对应 IWR6843ISK-ODS_demo.cfg + DCA1000EVM_demo.json）。
Standalone raw ADC parser example for PyDCA1000 (fixed for IWR6843ISK-ODS_demo.cfg + DCA1000EVM_demo.json).

适用范围与限制 / Scope and Limitations:
- 仅适用于已验证配置：IWR6843ISK-ODS + DCA1000EVM，16-bit signed little-endian，
  `adcbufCfg -1 0 1 1 1`（SampleSwap=1 即 QIQI、ChanInterleave=1 非交错），
  `lvdsStreamCfg -1 0 1 0`（无包头），`dataLoggingMode="raw"`，`reorderEnable=1`。
- Verified only for IWR6843ISK-ODS + DCA1000EVM with 16-bit signed little-endian,
  QIQI (`SampleSwap=1`), non-interleaved (`ChanInterleave=1`), no LVDS header,
  raw mode, and `reorderEnable=1`.
- 不支持自动识别其他 CFG/JSON 配置、低功耗型号（xWRL6432/xWRL1432/xWRL6844）、
  IIQQ 或实数采样、含包头/软件数据的文件。如修改雷达参数，请同步核对常量与数据布局。
- 与 PyDCA1000 GUI / src 完全解耦，仅依赖 Python 标准库、NumPy 与 Matplotlib（绘图时导入）。
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

# ------------------------------------------------------------------------------
# 固定示例参数（核对自 configs/IWR6843ISK-ODS_demo.cfg 与 configs/DCA1000EVM_demo.json）
# Fixed demo parameters (verified from IWR6843ISK-ODS_demo.cfg & DCA1000EVM_demo.json)
# ------------------------------------------------------------------------------
NUM_RX = 4                     # channelCfg 15 1 0 -> RX0..RX3
NUM_TX = 1                     # channelCfg 15 1 0 -> TX0
NUM_ADC_SAMPLES = 256          # profileCfg ... 256 5000 ...
SAMPLE_RATE_HZ = 5_000_000.0   # digOutSampleRate = 5000 ksps
IDLE_TIME_US = 100.0           # profileCfg idleTime = 100 us
ADC_START_TIME_US = 8.0        # profileCfg adcStartTime = 8 us
RAMP_END_TIME_US = 60.0        # profileCfg rampEndTime = 60 us
NUM_CHIRPS_PER_FRAME = 16      # chirpCfg 0 0 ... + frameCfg 0 0 16 ...
FRAME_PERIOD_S = 0.050         # frameCfg framePeriodicity = 50 ms
DEFAULT_MAX_DURATION_S = 10.0  # 默认仅读取前 10 秒 -> 200 帧 (13,107,200 字节)


def decode_qiqi_int16(raw_int16: NDArray[Any]) -> NDArray[np.complex64]:
    """将 QIQI 排列的 int16 序列解码为 complex64（Q0, I0, Q1, I1... -> I0+jQ0, I1+jQ1...）。

    Decode 1D signed int16 QIQI samples into complex64 (`float32` I/Q -> `complex64`).
    对应 MATLAB 参考 (`rawDataCaptureGUI_DCA1000CLI.m` 第 76 行):
        `adcOut = dataChunk(2:2:end) + 1j*dataChunk(1:2:end);`
    """
    arr = np.asarray(raw_int16)
    if arr.ndim != 1 or arr.size == 0:
        raise ValueError("Input must be a non-empty 1D array / 输入必须为非空一维数组。")
    if arr.size % 2 != 0:
        raise ValueError(
            f"Odd int16 count ({arr.size}); QIQI decoding requires even length "
            f"/ int16 数量为奇数 ({arr.size})，无法按 QIQI 成对解码。"
        )
    q = arr[0::2].astype(np.float32)
    i = arr[1::2].astype(np.float32)
    out: NDArray[np.complex64] = np.empty(i.shape, dtype=np.complex64)
    out.real = i
    out.imag = q
    return out


def load_adc_bin(
    bin_path: str | Path,
    max_duration_s: float = DEFAULT_MAX_DURATION_S,
    num_adc_samples: int = NUM_ADC_SAMPLES,
    num_chirps_per_frame: int = NUM_CHIRPS_PER_FRAME,
    num_rx: int = NUM_RX,
    frame_period_s: float = FRAME_PERIOD_S,
    strict_trailing_bytes: bool = False,
) -> tuple[NDArray[np.complex64], dict[str, Any]]:
    """按固定参数仅读取 `.bin` 开头不超过 `max_duration_s` 秒的完整帧，返回 `[frame, chirp, rx, sample]`。

    Read only complete frames from the start of a `.bin` file covering up to
    `max_duration_s` seconds, returning `(adc_data, meta)` with shape
    `[frame, chirp, rx, sample]` and dtype `complex64`.
    """
    if max_duration_s <= 0 or frame_period_s <= 0:
        raise ValueError("max_duration_s and frame_period_s must be positive / 时长与帧周期必须大于 0。")
    if min(num_adc_samples, num_chirps_per_frame, num_rx) <= 0:
        raise ValueError("Radar dimensions must be positive / 采样点数、chirp 数和 RX 数必须大于 0。")

    path = Path(bin_path)
    if not path.is_absolute():
        path = (Path(__file__).resolve().parent.parent / path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"ADC BIN file not found / 未找到原始 ADC 文件: {path}")

    bytes_per_frame = num_chirps_per_frame * num_rx * num_adc_samples * 2 * 2  # 2 (Q,I) * 2 B (int16)
    target_frames = int(math.floor((max_duration_s + 1e-12) / frame_period_s))
    if target_frames < 1:
        raise ValueError(
            f"max_duration_s ({max_duration_s}s) is shorter than one frame ({frame_period_s}s) "
            f"/ 读取时长小于单帧周期。"
        )

    file_size = path.stat().st_size
    available_frames = file_size // bytes_per_frame
    trailing_bytes = file_size % bytes_per_frame

    if available_frames == 0:
        raise ValueError(
            f"File ({file_size} B) is shorter than one complete frame ({bytes_per_frame} B) "
            f"/ 文件不足 1 个完整帧（单帧需 {bytes_per_frame} 字节），不进行补零。"
        )
    if strict_trailing_bytes and trailing_bytes != 0:
        raise ValueError(
            f"File has {trailing_bytes} trailing incomplete bytes (not zero-padded) "
            f"/ 文件末尾存在 {trailing_bytes} 字节不完整帧数据。"
        )

    loaded_frames = min(target_frames, available_frames)
    bytes_to_read = loaded_frames * bytes_per_frame

    with open(path, "rb") as f:
        raw_bytes = f.read(bytes_to_read)
    if len(raw_bytes) != bytes_to_read:
        raise IOError(f"Short read: expected {bytes_to_read} B, got {len(raw_bytes)} B.")

    raw_int16 = np.frombuffer(raw_bytes, dtype="<i2")
    complex_1d = decode_qiqi_int16(raw_int16)
    adc_data: NDArray[np.complex64] = complex_1d.reshape(
        (loaded_frames, num_chirps_per_frame, num_rx, num_adc_samples)
    )

    meta: dict[str, Any] = {
        "bin_path": str(path),
        "file_size_bytes": file_size,
        "bytes_per_frame": bytes_per_frame,
        "bytes_read": bytes_to_read,
        "target_frames": target_frames,
        "available_frames": available_frames,
        "loaded_frames": loaded_frames,
        "requested_duration_s": max_duration_s,
        "actual_duration_s": loaded_frames * frame_period_s,
        "trailing_bytes": trailing_bytes,
        "is_shorter_than_requested": loaded_frames < target_frames,
        "frame_period_s": frame_period_s,
    }
    return adc_data, meta


def build_chirp_gapped_series(
    rx_data: NDArray[np.complex64],
    frame_period_s: float = FRAME_PERIOD_S,
    idle_time_us: float = IDLE_TIME_US,
    adc_start_time_us: float = ADC_START_TIME_US,
    ramp_end_time_us: float = RAMP_END_TIME_US,
    sample_rate_hz: float = SAMPLE_RATE_HZ,
    decimate: int = 1,
) -> tuple[NDArray[np.float64], NDArray[np.float64], NDArray[np.float64]]:
    """计算单个 RX 的真实物理采样时间轴与 I/Q 曲线，并在每个 chirp 之间（含帧边界）插入 NaN。

    Compute physical sample timestamps and I/Q series for one RX (`[frame, chirp, sample]`),
    inserting `NaN` between every chirp (including frame boundaries) to avoid connecting idle gaps.
    默认 `decimate=1` 保留全部采样点（例如 200x16x256 = 819,200 点）。
    """
    if decimate < 1:
        raise ValueError("decimate must be >= 1 / 抽样步长必须 >= 1。")
    num_frames, num_chirps, num_samples = rx_data.shape
    chirp_period_s = (idle_time_us + ramp_end_time_us) * 1e-6
    adc_offset_s = (idle_time_us + adc_start_time_us) * 1e-6

    s_idx = np.arange(0, num_samples, decimate, dtype=np.float64)
    times = (
        np.arange(num_frames, dtype=np.float64)[:, None, None] * frame_period_s
        + np.arange(num_chirps, dtype=np.float64)[None, :, None] * chirp_period_s
        + adc_offset_s
        + s_idx[None, None, :] / sample_rate_hz
    )
    sig = rx_data[:, :, ::decimate]

    total_chirps = num_frames * num_chirps
    nan_col = np.full((total_chirps, 1), np.nan, dtype=np.float64)
    t_out = np.hstack([times.reshape(total_chirps, -1), nan_col]).ravel()[:-1]
    i_out = np.hstack([np.real(sig).reshape(total_chirps, -1).astype(np.float64), nan_col]).ravel()[:-1]
    q_out = np.hstack([np.imag(sig).reshape(total_chirps, -1).astype(np.float64), nan_col]).ravel()[:-1]
    return t_out, i_out, q_out


def plot_if_signal(
    adc_data: NDArray[np.complex64],
    meta: dict[str, Any],
    rx_index: int = 0,
    frame_index: int = 0,
    chirp_index: int = 0,
    decimate: int = 1,
    show: bool = True,
    save_path: str | Path | None = None,
) -> Any:
    """在一张 Figure 中绘制四子图 IF 信号：上两幅为完整物理时间概览（秒），下两幅为单 Chirp 快时间波形（μs）。

    Render a single 4-subplot IF figure:
    - Top 2 subplots (shared X axis, seconds): full loaded physical acquisition window (I & Q),
      with NaN gaps between every chirp and frame.
    - Bottom 2 subplots (separate shared X axis, microseconds): single-chirp fast-time waveform
      relative to ADC sampling start (I & Q, always all 256 samples).
    """
    import matplotlib.pyplot as plt

    if adc_data.ndim != 4:
        raise ValueError(
            f"Expected 4D array [frame, chirp, rx, sample], got ndim={adc_data.ndim} "
            f"/ 期望四维数组 [frame, chirp, rx, sample]。"
        )

    num_frames, num_chirps, num_rx, num_samples = adc_data.shape
    if not (0 <= rx_index < num_rx):
        raise ValueError(
            f"rx_index={rx_index} out of range [0, {num_rx - 1}] / RX 索引超出范围 [0, {num_rx - 1}]。"
        )
    if not (0 <= frame_index < num_frames):
        raise ValueError(
            f"frame_index={frame_index} out of range [0, {num_frames - 1}] "
            f"/ Frame 索引超出已加载范围 [0, {num_frames - 1}]。"
        )
    if not (0 <= chirp_index < num_chirps):
        raise ValueError(
            f"chirp_index={chirp_index} out of range [0, {num_chirps - 1}] "
            f"/ Chirp 索引超出范围 [0, {num_chirps - 1}]。"
        )

    frame_period_s = float(meta.get("frame_period_s", FRAME_PERIOD_S))
    actual_duration_s = float(meta.get("actual_duration_s", num_frames * frame_period_s))

    # 上两幅：完整物理时间概览 / Top 2: full physical-time overview
    t_s, i_ov, q_ov = build_chirp_gapped_series(
        adc_data[:, :, rx_index, :],
        frame_period_s=frame_period_s,
        decimate=decimate,
    )

    # 下两幅：单 Chirp 快时间局部波形（始终保留全部样点）
    # Bottom 2: single-chirp fast-time waveform (relative to ADC start, always full samples)
    chirp_sig = adc_data[frame_index, chirp_index, rx_index, :]
    t_us = np.arange(num_samples, dtype=np.float64) / SAMPLE_RATE_HZ * 1e6
    i_ft = np.real(chirp_sig).astype(np.float64)
    q_ft = np.imag(chirp_sig).astype(np.float64)

    fig = plt.figure(figsize=(11.5, 9.2))
    gs = fig.add_gridspec(4, 1, hspace=0.45)

    # 概览子图组（共享 X 轴 #1：物理时间秒）
    ax_ov_i = fig.add_subplot(gs[0, 0])
    ax_ov_q = fig.add_subplot(gs[1, 0], sharex=ax_ov_i)

    decim_note = f" | Display decimation 1:{decimate}" if decimate > 1 else " | All samples"
    ax_ov_i.plot(t_s, i_ov, linewidth=0.5, color="#1f77b4", label="I (Real / In-Phase)")
    ax_ov_i.set_title(
        f"Overview — RX{rx_index} | {num_frames} frames ({actual_duration_s:.3f} s){decim_note}",
        fontsize=10,
    )
    ax_ov_i.set_ylabel("I (ADC Count)")
    ax_ov_i.set_xlim(0.0, actual_duration_s)
    ax_ov_i.legend(loc="upper right")
    ax_ov_i.grid(True, alpha=0.3)

    ax_ov_q.plot(t_s, q_ov, linewidth=0.5, color="#d62728", label="Q (Imag / Quadrature)")
    ax_ov_q.set_xlabel("Physical Acquisition Time (s, NaN gaps between chirps & frames)")
    ax_ov_q.set_ylabel("Q (ADC Count)")
    ax_ov_q.set_xlim(0.0, actual_duration_s)
    ax_ov_q.legend(loc="upper right")
    ax_ov_q.grid(True, alpha=0.3)

    # 局部快时间子图组（共享另一独立 X 轴 #2：相对 ADC 采样起始快时间 μs）
    ax_ft_i = fig.add_subplot(gs[2, 0])
    ax_ft_q = fig.add_subplot(gs[3, 0], sharex=ax_ft_i)

    fast_max_us = float(t_us[-1]) if t_us.size > 0 else 0.0
    ax_ft_i.plot(t_us, i_ft, linewidth=1.0, color="#1f77b4", label="I (Real / In-Phase)")
    ax_ft_i.set_title(
        f"Single-Chirp Fast-Time Detail — Frame {frame_index}, Chirp {chirp_index}, RX{rx_index} "
        f"({num_samples} samples, 0.2 μs step)",
        fontsize=10,
    )
    ax_ft_i.set_ylabel("I (ADC Count)")
    ax_ft_i.set_xlim(0.0, fast_max_us)
    ax_ft_i.legend(loc="upper right")
    ax_ft_i.grid(True, alpha=0.3)

    ax_ft_q.plot(t_us, q_ft, linewidth=1.0, color="#d62728", label="Q (Imag / Quadrature)")
    ax_ft_q.set_xlabel("Fast Time Relative to ADC Sampling Start (μs)")
    ax_ft_q.set_ylabel("Q (ADC Count)")
    ax_ft_q.set_xlim(0.0, fast_max_us)
    ax_ft_q.legend(loc="upper right")
    ax_ft_q.grid(True, alpha=0.3)

    fig.suptitle(
        f"PyDCA1000 IF Signal (QIQI) — RX{rx_index} | Window: {actual_duration_s:.3f} s",
        fontsize=12,
        y=0.985,
    )
    fig.subplots_adjust(top=0.92, bottom=0.06, left=0.09, right=0.97)

    if save_path is not None:
        fig.savefig(save_path, dpi=150)
    if show:
        plt.show(block=True)
    return fig


def main() -> None:
    """示例入口：默认解析 15s 合成文件的前 10 秒并绘制四子图 IF 信号。"""
    # 支持相对项目根目录路径或绝对路径 / Relative to repo root or absolute path
    bin_path = Path("data") / "synthetic_15s_Raw_0.bin"
    rx_index = 0                         # 0..3
    frame_index = 0                      # 0..(loaded_frames - 1)
    chirp_index = 0                      # 0..15
    max_duration_s = DEFAULT_MAX_DURATION_S
    decimate = 1                         # 仅影响概览显示，局部图始终保留全部 256 样点

    adc_data, meta = load_adc_bin(bin_path, max_duration_s=max_duration_s)

    print("=== PyDCA1000 ADC Parse Summary / 解析摘要 ===")
    print(f"BIN file      : {meta['bin_path']}")
    print(f"Bytes read    : {meta['bytes_read']:,} / {meta['file_size_bytes']:,} B")
    print(
        f"Frames loaded : {meta['loaded_frames']} / {meta['target_frames']} "
        f"({meta['actual_duration_s']:.3f} s)"
    )
    print(f"Output shape  : {adc_data.shape} [frame, chirp, rx, sample], dtype={adc_data.dtype}")

    if meta["is_shorter_than_requested"]:
        print(
            f"[Notice / 提示] Recording shorter than {max_duration_s:.2f} s; "
            f"loaded all {meta['loaded_frames']} complete frames ({meta['actual_duration_s']:.3f} s)."
        )
    if meta["trailing_bytes"] > 0:
        print(
            f"[Notice / 提示] Ignored {meta['trailing_bytes']} trailing incomplete bytes "
            "(not zero-padded / 未补零)."
        )

    plot_if_signal(
        adc_data,
        meta,
        rx_index=rx_index,
        frame_index=frame_index,
        chirp_index=chirp_index,
        decimate=decimate,
        show=True,
    )


if __name__ == "__main__":
    main()
