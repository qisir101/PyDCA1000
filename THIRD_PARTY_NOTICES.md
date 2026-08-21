# Third-Party Notices

The MIT License in this repository applies only to project-authored material unless a file states otherwise.

## Texas Instruments components

PyDCA1000 interoperates with the Texas Instruments DCA1000EVM CLI. The public source repository does not redistribute the TI executables, DLL files, or official PDF documentation. Users obtain them directly from Texas Instruments and use them under their applicable license terms.

Relevant runtime filenames include:

- `DCA1000EVM_CLI_Control.exe`
- `DCA1000EVM_CLI_Record.exe`
- `RF_API.dll`
- `libgcc_s_dw2-1.dll`
- `libstdc++-6.dll`
- `libwinpthread-1.dll`

Texas Instruments, TI, DCA1000EVM, IWR, AWR, and related names may be trademarks or product names of Texas Instruments Incorporated. PyDCA1000 is independent and is not affiliated with or endorsed by Texas Instruments.

## Python dependencies

Runtime dependencies are installed separately from their normal package indexes and remain under their respective licenses:

- PySide6
- pyserial

PyInstaller is an optional build-time dependency and remains under its own license. Packaging an application does not replace or override the licenses of bundled dependencies.
