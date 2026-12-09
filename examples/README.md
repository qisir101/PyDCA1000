# PyDCA1000 独立解析示例与合成数据生成器

[English section](#english)

本目录包含三个文件：

- [`generate_synthetic_adc.py`](generate_synthetic_adc.py)：独立合成数据生成器（生成 15 秒 / 300 帧 / 19,660,800 字节 QIQI 模拟数据，默认输出 `data/synthetic_15s_Raw_0.bin`，默认禁止覆盖已有文件）。
- [`parse_adc_data.py`](parse_adc_data.py)：独立 QIQI 解析与四子图 IF 绘图脚本（与 GUI / TI CLI 完全解耦，可单文件复制到其他项目）。
- [`adc_demo.py`](adc_demo.py)：极简 PySide6 启动入口，用于打包为便携版中的 `ADC_Demo.exe`（仅调用上述两个模块，不复制解码或绘图逻辑）。

## 1. 使用便携版 `ADC_Demo.exe`（无需安装 Python）

如果你下载的是 Windows 便携发行版，请直接双击解压目录根部的 `ADC_Demo.exe` 即可一键生成模拟数据或打开已有 BIN 并查看四子图。便携版不含可交互的独立 Python 解释器，不能直接用命令行执行 `.py` 脚本。

## 2. 从源码运行与导入（需要 Python 3.10+）

安装示例所需依赖（未包含在主程序 `requirements.txt` 中）：

```powershell
python -m pip install numpy matplotlib
```

在仓库根目录依次运行：

```powershell
# 1) 生成 15 秒合成 QIQI 数据（非真实测量；默认不覆盖已有文件，如需覆盖加 --overwrite）
python examples/generate_synthetic_adc.py

# 2) 解析前 10 秒（200 帧）并弹出四子图 IF 信号窗口（手动关闭）
python examples/parse_adc_data.py

# 3) 或启动极简对话框界面
python examples/adc_demo.py
```

作为 Python 模块导入复用：

- `from examples.generate_synthetic_adc import generate_adc`
- `from examples.parse_adc_data import decode_qiqi_int16, load_adc_bin, plot_if_signal`

## 3. 固定参数与四子图说明

- 固定对应 `configs/IWR6843ISK-ODS_demo.cfg` + `configs/DCA1000EVM_demo.json`：`4 RX`、`1 TX`、`256` 采样点、`5 MHz`、`16` Chirps/帧、`50 ms` 帧周期、小端 signed `int16` **QIQI**（`int16 -> float32 -> complex64`）、无包头。
- 四子图包含：上两幅（共享物理时间 X 轴，秒，保留每个 Chirp/Frame 间 `NaN` 断开，默认全 819,200 样点）+ 下两幅（独立快时间 X 轴，μs，单 Chirp 256 点，步长 0.2 μs）。
- 不支持自动识别其他配置、低功耗型号、IIQQ 或含包头文件。详见 [docs/ADC_DATA_FORMAT.md](../docs/ADC_DATA_FORMAT.md)。

---

# English

This directory contains three files:

- [`generate_synthetic_adc.py`](generate_synthetic_adc.py): standalone generator creating 15 s (300 frames, 19,660,800 bytes) of synthetic QIQI data (`data/synthetic_15s_Raw_0.bin`, refuses to overwrite existing files unless `--overwrite` / `overwrite=True`).
- [`parse_adc_data.py`](parse_adc_data.py): standalone QIQI parser and 4-subplot IF plotter (fully decoupled from GUI and TI CLI).
- [`adc_demo.py`](adc_demo.py): thin PySide6 launcher packaged as `ADC_Demo.exe` (delegates directly to the two modules above).

## 1. Using Portable `ADC_Demo.exe` (No Python Required)

In the Windows portable distribution, double-click `ADC_Demo.exe` at the root of the extracted folder. The portable package is not a general Python interpreter environment for executing arbitrary `.py` scripts directly.

## 2. Running or Importing from Source

Install optional example dependencies (kept out of core `requirements.txt`):

```powershell
python -m pip install numpy matplotlib
```

Run from the repository root:

```powershell
python examples/generate_synthetic_adc.py
python examples/parse_adc_data.py
python examples/adc_demo.py
```

Both `generate_synthetic_adc.py` and `parse_adc_data.py` can also be copied and imported independently into other Python projects. See [docs/ADC_DATA_FORMAT.md](../docs/ADC_DATA_FORMAT.md) for fixed QIQI assumptions and 4-subplot details.
