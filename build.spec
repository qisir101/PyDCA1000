# -*- mode: python ; coding: utf-8 -*-
# PyDCA1000 正式 Windows 单目录（onedir）多入口打包配置
#
# 目标目录结构（PyInstaller 6.x onedir 共享 _internal 布局）：
#
# dist/PyDCA1000/
# ├── PyDCA1000.exe                  # 主采集程序
# ├── ADC_Demo.exe                   # 独立 ADC 解析与合成数据演示程序
# ├── README.md                      # 发行版链接适配 README (中文)
# ├── README_EN.md                   # 发行版链接适配 README (English)
# ├── LICENSE                        # 项目自身 MIT 许可证
# ├── licenses/                      # 第三方声明与全部适用许可原文
# └── _internal/
#     ├── configs/                   # 仅白名单示例 CFG/JSON + README.md（无 settings.json / datacard_current.json）
#     ├── src/bin/                   # 6 个未修改原件 TI CLI/DLL（绕过 PyInstaller 处理与 UPX，SHA256 严格校验）+ README.md
#     ├── examples/                  # 独立示例脚本 + README.md
#     ├── docs/                      # 三份双语正式文档
#     ├── data/                      # 空运行数据目录
#     └── ...                        # 共享的 Python / PySide6 / NumPy / Matplotlib / DLL 依赖

import hashlib
import os
import re
import shutil
import sys
from pathlib import Path

block_cipher = None

# Conda（Windows）将标准库扩展依赖 DLL（如 _ctypes 所需的 ffi.dll）放在 <sys.prefix>\Library\bin。
# 动态加入当前构建进程 PATH，仅让 PyInstaller 按依赖图按需收集所需 DLL，不硬编码个人绝对路径。
_conda_lib_bin = Path(sys.prefix) / "Library" / "bin"
if _conda_lib_bin.is_dir():
    _cur_path = os.environ.get("PATH", "")
    _lib_bin_str = str(_conda_lib_bin)
    if _lib_bin_str.lower() not in _cur_path.lower():
        os.environ["PATH"] = f"{_lib_bin_str}{os.pathsep}{_cur_path}"

project_root = Path(SPEC).resolve().parent
bin_dir = project_root / "src" / "bin"
configs_dir = project_root / "configs"
examples_dir = project_root / "examples"
docs_dir = project_root / "docs"
licenses_dir = project_root / "licenses"


# ----------------------------------------------------------------------
# 1. 前置检查：6 个 TI 运行原件（构建后原样复制，不经 PyInstaller binaries/UPX）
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
        "\n缺少打包所需的 TI DCA1000 CLI / DLL 原件：\n"
        f"{missing_list}\n\n"
        "请确认以上 6 个文件位于 src/bin/，然后重新执行打包。\n"
    )


# ----------------------------------------------------------------------
# 2. 白名单公开数据资源收集（严禁扫入私有 configs、settings.json、历史日志）
# ----------------------------------------------------------------------

def _require_files(items: list[tuple[Path, str]]) -> list[tuple[str, str]]:
    collected = []
    for src_path, dest_dir in items:
        if not src_path.is_file():
            raise SystemExit(f"\n缺少必需的发行资源文件: {src_path}\n")
        collected.append((str(src_path), dest_dir))
    return collected


shared_datas = _require_files([
    # 白名单示例配置（不收集 settings.json、datacard_current.json 或本地私有配置）
    (configs_dir / "IWR6843ISK-ODS_demo.cfg", "configs"),
    (configs_dir / "DCA1000EVM_demo.json", "configs"),
    (configs_dir / "README.md", "configs"),
    # src/bin 说明文档（6 个二进制文件在 COLLECT 后原样复制并校验 SHA256）
    (bin_dir / "README.md", "src/bin"),
    # 独立示例脚本与说明
    (examples_dir / "README.md", "examples"),
    (examples_dir / "parse_adc_data.py", "examples"),
    (examples_dir / "generate_synthetic_adc.py", "examples"),
    (examples_dir / "adc_demo.py", "examples"),
    # 三份正式双语文档与干净示例截图
    (docs_dir / "INSTALL_AND_BUILD.md", "docs"),
    (docs_dir / "USER_GUIDE.md", "docs"),
    (docs_dir / "ADC_DATA_FORMAT.md", "docs"),
    (docs_dir / "images" / "pydca1000_gui_zh.png", "docs/images"),
    (docs_dir / "images" / "pydca1000_gui_en.png", "docs/images"),
    (docs_dir / "images" / "adc_if_4subplots.png", "docs/images"),
])

common_excludes = [
    ".traces",
    "src/bin/CLI_LogFile.txt",
    "build",
    "dist",
    "task_runs",
    "matlab_src",
    "__pycache__",
    "*.pyc",
    "*.pyo",
    "tkinter",
    "_tkinter",
]


# ----------------------------------------------------------------------
# 3. 双入口 Analysis / PYZ / EXE
# ----------------------------------------------------------------------

a_main = Analysis(
    [str(project_root / "main.py")],
    pathex=[str(project_root)],
    binaries=[],
    datas=shared_datas,
    hiddenimports=[
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
        "serial",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=common_excludes,
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

a_demo = Analysis(
    [str(examples_dir / "adc_demo.py")],
    pathex=[str(project_root), str(examples_dir)],
    binaries=[],
    datas=[],
    hiddenimports=[
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
        "matplotlib.backends.backend_qtagg",
        "numpy",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=common_excludes,
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)


def _merge_toc_checked(toc_a, toc_b, label: str):
    """合并双入口的 binaries/datas，严格检测同名不同源冲突，避免静默覆盖。"""
    seen: dict[str, str] = {}
    merged = []
    for entry in list(toc_a) + list(toc_b):
        dest, src = entry[0], entry[1]
        key = dest.replace("\\", "/").lower()
        if key in seen:
            if Path(seen[key]).resolve() != Path(src).resolve():
                raise SystemExit(
                    f"\n合并 {label} 时检测到同名冲突: {dest}\n"
                    f"  条目 A: {seen[key]}\n"
                    f"  条目 B: {src}\n"
                )
            continue
        seen[key] = src
        merged.append(entry)
    return merged


def _exclude_qt_virtualkeyboard(toc):
    """排除未使用的 Qt Virtual Keyboard 二进制、插件及专属资源（精确匹配，不影响其他 Qt 模块）。"""
    filtered = []
    for entry in toc:
        dest_norm = entry[0].replace("\\", "/").lower()
        src_norm = entry[1].replace("\\", "/").lower()
        dest_name = Path(dest_norm).name
        src_name = Path(src_norm).name
        if (
            "virtualkeyboard" in dest_name
            or "virtualkeyboard" in src_name
            or "/qtvirtualkeyboard/" in dest_norm
            or "/virtualkeyboard/" in dest_norm
        ):
            continue
        filtered.append(entry)
    return filtered


merged_binaries = _exclude_qt_virtualkeyboard(
    _merge_toc_checked(a_main.binaries, a_demo.binaries, "binaries")
)
merged_datas = _exclude_qt_virtualkeyboard(
    _merge_toc_checked(a_main.datas, a_demo.datas, "datas")
)

pyz_main = PYZ(a_main.pure, a_main.zipped_data, cipher=block_cipher)
exe_main = EXE(
    pyz_main,
    a_main.scripts,
    [],
    exclude_binaries=True,
    name="PyDCA1000",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

pyz_demo = PYZ(a_demo.pure, a_demo.zipped_data, cipher=block_cipher)
exe_demo = EXE(
    pyz_demo,
    a_demo.scripts,
    [],
    exclude_binaries=True,
    name="ADC_Demo",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

# 共享同一 _internal/ 的单目录发行结构（禁用 UPX 以避免干扰二进制完整性）
coll = COLLECT(
    exe_main,
    exe_demo,
    merged_binaries,
    a_main.zipfiles,
    a_demo.zipfiles,
    merged_datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="PyDCA1000",
)


# ----------------------------------------------------------------------
# 4. 构建后组装：原样复制 6 个 TI 文件并校验 SHA256 + 复制 LICENSE/licenses + 生成发行版 README
# ----------------------------------------------------------------------

dist_root = Path(DISTPATH) / "PyDCA1000"
internal_root = dist_root / "_internal"

# 确保空数据目录与配置目录存在
(internal_root / "configs").mkdir(parents=True, exist_ok=True)
(internal_root / "data").mkdir(parents=True, exist_ok=True)
dist_bin_dir = internal_root / "src" / "bin"
dist_bin_dir.mkdir(parents=True, exist_ok=True)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


# 原样复制 6 个 TI 运行原件并逐项验证 SHA256 完全一致
for name in required_ti_files:
    src_file = bin_dir / name
    dst_file = dist_bin_dir / name
    shutil.copy2(src_file, dst_file)
    if _sha256(src_file) != _sha256(dst_file):
        raise SystemExit(f"\nTI 文件 SHA256 校验失败: {name}\n")

# 根目录仅放置项目 LICENSE、licenses/ 与发行版 README/README_EN
shutil.copy2(project_root / "LICENSE", dist_root / "LICENSE")

dist_licenses_dir = dist_root / "licenses"
if dist_licenses_dir.exists():
    shutil.rmtree(dist_licenses_dir)
if not licenses_dir.is_dir():
    raise SystemExit(f"\n未找到 licenses 目录: {licenses_dir}\n")
shutil.copytree(licenses_dir, dist_licenses_dir)


def _adapt_readme_for_release(text: str) -> str:
    """将源码 README 相对链接适配为发行包目录结构（不修改源码 README）。"""
    # 将 docs/、examples/、configs/、src/bin/ 的 Markdown 相对链接指向 _internal/ 下对应位置
    pattern = re.compile(r"(\]\()((?:docs|examples|configs|src/bin)/[^)]+\))")
    return pattern.sub(r"\1_internal/\2", text)


for readme_name in ("README.md", "README_EN.md"):
    src_readme = project_root / readme_name
    if not src_readme.is_file():
        raise SystemExit(f"\n未找到 {src_readme}\n")
    adapted = _adapt_readme_for_release(src_readme.read_text(encoding="utf-8"))
    (dist_root / readme_name).write_text(adapted, encoding="utf-8")

# 适配 _internal/ 下各 Markdown 文档指向根部 licenses/ 的相对路径（不修改源码文档）
_lic_link_re = re.compile(r"(\]\()((?:\.\./)+licenses/[^)]+\))")
for rel_md in (
    "docs/INSTALL_AND_BUILD.md",
    "configs/README.md",
    "src/bin/README.md",
):
    target_md = internal_root / rel_md
    if target_md.is_file():
        orig = target_md.read_text(encoding="utf-8")
        fixed = _lic_link_re.sub(r"\1../\2", orig)
        target_md.write_text(fixed, encoding="utf-8")
