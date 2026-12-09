"""
应用程序路径解析与旧路径迁移辅助模块。

统一处理源码运行与 PyInstaller one-folder 打包运行时的基准目录，
避免相对路径依赖进程启动时的当前工作目录 (CWD)。
"""

from __future__ import annotations

import sys
from pathlib import Path


def get_app_base_dir() -> Path:
    """返回项目资源基准目录。

    - 源码运行: 项目根目录 (包含 main.py、configs/、src/bin/)
    - PyInstaller one-folder 运行: sys._MEIPASS (即 dist/PyDCA1000/_internal/)
    """
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS).resolve()
    return Path(__file__).resolve().parent.parent.parent


def get_configs_dir(base_dir: Path | None = None) -> Path:
    """返回配置目录 configs/ 的绝对路径。"""
    return (base_dir or get_app_base_dir()) / "configs"


def get_bin_dir(base_dir: Path | None = None) -> Path:
    """返回 TI CLI 工具目录 src/bin/ 的绝对路径。"""
    return (base_dir or get_app_base_dir()) / "src" / "bin"


def get_data_dir(base_dir: Path | None = None) -> Path:
    """返回默认数据输出目录 data/ 的绝对路径。"""
    return (base_dir or get_app_base_dir()) / "data"


def get_settings_path(base_dir: Path | None = None) -> Path:
    """返回当前持久化设置文件路径 configs/settings.json。"""
    return get_configs_dir(base_dir) / "settings.json"


def get_legacy_settings_path(base_dir: Path | None = None) -> Path:
    """返回旧版根目录设置文件路径 settings.json。"""
    return (base_dir or get_app_base_dir()) / "settings.json"


def resolve_project_path(raw_path: str | Path, base_dir: Path | None = None) -> Path:
    """将用户输入或配置中的路径解析为 Path。

    - 绝对路径保持原样（不随意重写用户外部路径）。
    - 相对路径统一以项目资源基准目录解析，而非当前工作目录。
    """
    path = Path(raw_path)
    if path.is_absolute():
        return path
    return ((base_dir or get_app_base_dir()) / path).resolve()


def migrate_legacy_config_path(raw_path: str, base_dir: Path | None = None) -> str:
    """将指向当前项目旧目录 chirp_configs/ 的路径迁移为 configs/。

    规则:
    - 空字符串原样返回。
    - 相对路径若首段为 chirp_configs（含 ./ 或 .\\ 前缀），替换为 configs。
    - 绝对路径仅在明确位于当前项目 <base_dir>/chirp_configs/ 内时转换；
      其他外部路径保持不变。
    """
    text = raw_path.strip()
    if not text:
        return raw_path

    root = (base_dir or get_app_base_dir()).resolve()
    path = Path(text)

    if path.is_absolute():
        legacy_dir = (root / "chirp_configs").resolve()
        new_dir = (root / "configs").resolve()
        try:
            rel = path.resolve().relative_to(legacy_dir)
        except ValueError:
            return raw_path
        return str(new_dir / rel)

    # 相对路径: 规范分隔符并检查首段
    use_backslash = "\\" in text and "/" not in text
    has_dot_prefix = text.startswith(".\\") or text.startswith("./")
    normalized = text.replace("\\", "/")
    if normalized.startswith("./"):
        normalized = normalized[2:]

    parts = [p for p in normalized.split("/") if p]
    if parts and parts[0].lower() == "chirp_configs":
        parts[0] = "configs"
        sep = "\\" if use_backslash else ("\\" if has_dot_prefix and "\\" in text else "/")
        if use_backslash:
            rebuilt = "\\".join(parts)
            return f".\\{rebuilt}" if has_dot_prefix else rebuilt
        rebuilt = "/".join(parts)
        return f"./{rebuilt}" if has_dot_prefix else rebuilt

    return raw_path
