"""生成与 PyDCA1000 demo 兼容的合成 QIQI ADC 文件。
Generate synthetic QIQI ADC data compatible with the PyDCA1000 demo.

仅用于解析与绘图测试，不是真实雷达测量数据。
For parser and plotting tests only; not measured radar data.
Run from the repository root: python examples/generate_synthetic_adc.py
"""
from pathlib import Path
import argparse
import numpy as np

# 与 IWR6843ISK-ODS_demo.cfg 一致 / Match the demo CFG
NUM_RX = 4
NUM_TX = 1
NUM_SAMPLES = 256
NUM_CHIRPS = 16
FRAME_PERIOD_S = 0.05
CHIRP_PERIOD_S = 160e-6
SAMPLE_RATE_HZ = 5_000_000.0
DURATION_S = 15.0
NUM_FRAMES = round(DURATION_S / FRAME_PERIOD_S)
SEED = 6843


def generate_adc(output: Path, overwrite: bool = False) -> None:
    """逐帧生成 QIQI int16 小端数据 / Write little-endian QIQI data frame by frame."""
    rng = np.random.default_rng(SEED)
    fast_time = np.arange(NUM_SAMPLES, dtype=np.float64)[None, None, :] / SAMPLE_RATE_HZ
    rx = np.arange(NUM_RX, dtype=np.float64)[None, :, None]
    chirp_time = np.arange(NUM_CHIRPS, dtype=np.float64)[:, None, None] * CHIRP_PERIOD_S
    output = Path(output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    # 默认禁止覆盖真实采集文件 / Do not overwrite existing recordings by default.
    with output.open('wb' if overwrite else 'xb') as f:
        for frame in range(NUM_FRAMES):
            slow_time = frame * FRAME_PERIOD_S + chirp_time
            # 两个合成 IF 分量，含慢时间与 RX 相位差 / Two synthetic IF tones with slow-time and RX phase shifts.
            z = (
                8000.0 * np.exp(1j * (2 * np.pi * (250_000.0 * fast_time + 2.0 * slow_time) + 0.35 * rx))
                + 3000.0 * np.exp(1j * (2 * np.pi * (625_000.0 * fast_time - 3.0 * slow_time) - 0.50 * rx + 0.7))
            )
            z += 120.0 * (rng.standard_normal(z.shape) + 1j * rng.standard_normal(z.shape))
            # [chirp, RX, sample, Q/I]，每个复数点先 Q 后 I。
            # [chirp, RX, sample, Q/I], Q before I for each complex sample.
            raw = np.empty(z.shape + (2,), dtype='<i2')
            raw[..., 0] = np.clip(np.rint(np.imag(z)), -32768, 32767).astype('<i2')
            raw[..., 1] = np.clip(np.rint(np.real(z)), -32768, 32767).astype('<i2')
            f.write(raw.tobytes(order='C'))
    expected = NUM_FRAMES * NUM_CHIRPS * NUM_RX * NUM_SAMPLES * 4
    actual = output.stat().st_size
    if actual != expected:
        raise IOError(f'Unexpected file size: {actual} != {expected}')
    print(f'合成文件 / Synthetic file: {output}')
    print(f'Frames: {NUM_FRAMES}; duration: {NUM_FRAMES * FRAME_PERIOD_S:.3f} s')
    print(f'Shape: ({NUM_FRAMES}, {NUM_CHIRPS}, {NUM_RX}, {NUM_SAMPLES})')
    print(f'Size: {actual:,} bytes ({actual / 1024**2:.2f} MiB)')
    print('Format: signed int16, little-endian, QIQI')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('data/synthetic_15s_Raw_0.bin'),
                        help='输出文件 / Output path (relative to current working directory)')
    parser.add_argument('--overwrite', action='store_true', help='允许覆盖 / Allow overwrite')
    args = parser.parse_args()
    generate_adc(args.output, args.overwrite)


if __name__ == '__main__':
    main()
