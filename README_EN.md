# PyDCA1000

English | [中文](README.md)

PyDCA1000 is a lightweight Windows x64 GUI tool for capturing raw ADC data from TI mmWave radar boards via **TI DCA1000EVM**, built with Python/PySide6 and the TI DCA1000 CLI. It features instant Chinese/English UI switching and a standalone no-hardware ADC parser demo.

![PyDCA1000 Main Window](docs/images/pydca1000_gui_en.png)

## 1. Windows Portable Release

- Download entry: Once published, the Windows portable archive will be available on [GitHub Releases](https://github.com/qisir101/PyDCA1000/releases).

After extracting the complete Windows x64 ZIP archive, users can run `PyDCA1000.exe` and `ADC_Demo.exe` without installing Python, Conda, MATLAB Runtime, or PyInstaller.

## 2. Quick Start (Portable Capture)

1. Download and **fully extract** the Windows x64 ZIP into a writable directory (keep both EXEs together with `_internal/` and `licenses/`; never copy only the EXEs).
2. Prepare your hardware: flash compatible radar firmware, connect radar USB and DCA1000EVM Ethernet, set your PC Ethernet adapter to a static IP (default Host `192.168.33.30`, DCA1000 `192.168.33.180`), and check the radar UART COM port in Windows Device Manager.
3. Double-click `PyDCA1000.exe` (switch between `简体中文` and `English` at the top right).
4. Choose the COM port, device model (default `xWR6843/xWR1843/xWR1642`), Chirp CFG (default `_internal\configs\IWR6843ISK-ODS_demo.cfg`; leaving Custom JSON blank loads `_internal\configs\DCA1000EVM_demo.json`), output path, and recording mode (Manual Stop or Duration).
5. Click **Start Capture**, then click **Stop Recording** or wait for the countdown to finish.
   - DCA1000 writes `<prefix>_Raw_0.bin` (PyDCA1000 automatically increments prefixes `_1`, `_2`, ... to prevent overwriting existing captures).
   - Default output directory is `_internal\data\` in portable builds (`data\` when running from source); logs can be exported via **Save Log**.

> Hardware capture still requires TI radar hardware, DCA1000EVM, compatible firmware, serial drivers, and proper static IP configuration.

## 3. Try Without Hardware (`ADC_Demo.exe`)

Double-click `ADC_Demo.exe` in the extracted folder:

1. Click **Generate 15 s Synthetic BIN & Plot**: generates a 15-second (300-frame, 19,660,800-byte) synthetic QIQI test file (explicitly synthetic, never silently overwrites existing files), parses the first 10 seconds (200 frames), and opens a 4-subplot IF figure (top 2: full physical-time overview in seconds; bottom 2: single-chirp fast-time waveform in μs).
2. Or click **Open Existing BIN File & Plot** to inspect any local `*_Raw_0.bin` matching the demo configuration.

![4-Subplot IF Signal Demo](docs/images/adc_if_4subplots.png)

## 4. Features and Verified Scope

| Area | Details |
| --- | --- |
| Capture Engine | Async DCA1000 CLI orchestration + UART `.cfg` sender; Infinite (Manual Stop) and Duration modes |
| GUI & Settings | High-DPI PySide6 UI, instant ZH/EN switching, overwrite protection, persistent `configs/settings.json` |
| Standalone Parser | Fixed-demo QIQI decoder (`[frame, chirp, rx, sample]`), first-10 s reader, 4-subplot IF plot |
| Verified Hardware | **Windows 10/11 + IWR6843ISK-ODS + DCA1000EVM** (TI Radar Toolbox `4.00.00.05` CLI) |
| Unverified Scope | Other selectable device groups (`xWRL6432/xWRL1432`, `xWRL6844`) and non-demo formats are not comprehensively hardware-tested |

## 5. Run from Source

Requires Python 3.10+ (verified locally with Python 3.13.13):

```powershell
git clone https://github.com/qisir101/PyDCA1000.git
cd PyDCA1000
python -m pip install -r requirements.txt
python main.py
```

If the required DCA1000 CLI runtime files are missing from `src/bin/`, follow the [Installation and Build Guide](docs/INSTALL_AND_BUILD.md) to restore them from the official TI Radar Toolbox (or place them in `_internal/src/bin/` for the portable build). Standalone parser dependencies and PyInstaller build commands are also documented there.

## 6. Documentation and Licensing

- [Installation, Source Run, and Build Guide](docs/INSTALL_AND_BUILD.md)
- [User Guide (Capture GUI & ADC Demo)](docs/USER_GUIDE.md)
- [Raw ADC Data Format and Parsing (QIQI)](docs/ADC_DATA_FORMAT.md)
- [Standalone Python Parser & Synthetic Generator Guide](examples/README.md)
- [Configuration Directory Guide](configs/README.md)
- [Third-Party Notices and Licenses](licenses/THIRD_PARTY_NOTICES.md)

PyDCA1000's project-authored source code is licensed under the [MIT License](LICENSE). This project uses the TI Radar Toolbox DCA1000 CLI tools and other third-party runtime libraries, each governed by its original license; see the [licenses](licenses/) directory for details. PyDCA1000 is an independently maintained open-source research tool with no official affiliation with or endorsement from Texas Instruments.
