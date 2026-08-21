# -*- mode: python ; coding: utf-8 -*-
# PyDCA1000 打包配置
#
# 目标目录结构（PyInstaller 6.x onedir 默认布局）：
#
# dist/
# └─ PyDCA1000/
#    ├─ PyDCA1000.exe
#    └─ _internal/
#       ├─ chirp_configs/
#       ├─ src/
#       │  └─ bin/
#       └─ ... Python / PySide6 运行依赖
#
# 说明：
# - PyInstaller 自动收集 Python 运行依赖；
# - TI CLI / DLL 从用户本地 src/bin/ 中打包；
# - chirp_configs 即使目前只有 .gitkeep，也会被保留在发行包中；
# - datacard_current.json 是运行时生成文件，不打包。

from pathlib import Path

block_cipher = None

# SPEC 是 PyInstaller 执行 .spec 时提供的当前 spec 文件绝对路径
project_root = Path(SPEC).resolve().parent
bin_dir = project_root / "src" / "bin"
chirp_dir = project_root / "chirp_configs"


# ----------------------------------------------------------------------
# TI DCA1000 CLI / DLL
# ----------------------------------------------------------------------

required_ti_files = [
    "DCA1000EVM_CLI_Control.exe",
    "DCA1000EVM_CLI_Record.exe",
    "RF_API.dll",
    "libgcc_s_dw2-1.dll",
    "libstdc++-6.dll",
    "libwinpthread-1.dll",
]

missing_ti_files = [
    name for name in required_ti_files
    if not (bin_dir / name).is_file()
]

if missing_ti_files:
    missing_list = "\n".join(f"  - {name}" for name in missing_ti_files)
    raise SystemExit(
        "\n缺少打包所需的 TI DCA1000 CLI / DLL：\n"
        f"{missing_list}\n\n"
        "请先从 TI Radar Toolbox 的 AdcDataCaptureTool_DCA1000CLI "
        "目录复制这些文件到 src/bin/，然后重新执行打包。\n"
    )

binaries = [
    (str(bin_dir / name), "src/bin")
    for name in required_ti_files
]


# ----------------------------------------------------------------------
# chirp_configs
# ----------------------------------------------------------------------

if not chirp_dir.is_dir():
    raise SystemExit(
        "\n未找到 chirp_configs 目录，请确认项目目录结构完整。\n"
    )

datas = []

if chirp_dir.is_dir():
    # 只收集真正需要的 CFG / JSON
    # 不打包 .gitkeep
    # 不打包运行时生成的 datacard_current.json
    for pattern in ("*.cfg", "*.json"):
        for path in sorted(chirp_dir.glob(pattern)):
            if path.name.lower() == "datacard_current.json":
                continue
            datas.append(
                (str(path), "chirp_configs")
            )

# ----------------------------------------------------------------------
# PyInstaller Analysis
# ----------------------------------------------------------------------

a = Analysis(
    [str(project_root / "main.py")],
    pathex=[str(project_root)],
    binaries=binaries,
    datas=datas,
    hiddenimports=[
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
        "serial",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        ".traces",
        "src/bin/CLI_LogFile.txt",
        "build",
        "dist",
        "__pycache__",
        "*.pyc",
        "*.pyo",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# onedir 模式
# 对 PyInstaller 6.x，默认支持文件目录就是 _internal；
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="PyDCA1000",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

# 收集为 one-folder 发行目录。
# PyInstaller 6.x 默认将除主 EXE 外的支持文件放到 _internal/。
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="PyDCA1000",
)

dist_chirp_dir = (
    Path(DISTPATH)
    / "PyDCA1000"
    / "_internal"
    / "chirp_configs"
)

dist_chirp_dir.mkdir(parents=True, exist_ok=True)
