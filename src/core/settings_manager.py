"""
持久化设置管理。

支持从旧版根目录 settings.json 平滑迁移到 configs/settings.json，
并持久化界面语言设置。
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from src.core.paths import (
    get_app_base_dir,
    get_legacy_settings_path,
    get_settings_path,
    migrate_legacy_config_path,
)


@dataclass
class AppSettings:
    com_port: int = 1
    device_type: str = "xWR6843/xWR1843/xWR1642"
    chirp_config: str = ".\\configs\\IWR6843ISK-ODS_demo.cfg"
    adc_data_file: str = ".\\data\\test.bin"
    uart_baudrate: int = 115200
    dca1000_ip: str = "192.168.33.180"
    system_ip: str = "192.168.33.30"
    json_config_override: str = ""
    capture_stop_mode: str = "infinite"
    duration_sec: int = 5
    language: str = ""  # "", "zh_CN", "en_US"

    DEVICE_TYPES = [
        "xWR6843/xWR1843/xWR1642",
        "xWRL6432/xWRL1432",
        "xWRL6844",
    ]

    @classmethod
    def from_dict(cls, data: dict) -> "AppSettings":
        if not isinstance(data, dict):
            raise ValueError("Settings JSON root must be an object.")
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})

    @classmethod
    def load(cls, path: str | Path) -> "AppSettings":
        path = Path(path)
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return cls.from_dict(data)
        return cls()

    def save(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(asdict(self), f, indent=2, ensure_ascii=False)


@dataclass
class SettingsLoadResult:
    """设置加载与迁移结果。"""

    settings: AppSettings
    status: str  # "loaded" | "migrated" | "defaults" | "corrupted_new" | "corrupted_legacy" | "migration_save_failed"
    settings_path: Path
    legacy_path: Path
    legacy_exists: bool = False
    error_detail: str = ""
    migrated_paths: list[tuple[str, str, str]] = field(default_factory=list)


def load_or_migrate_settings(
    settings_path: str | Path | None = None,
    legacy_path: str | Path | None = None,
    base_dir: Path | None = None,
) -> SettingsLoadResult:
    """优先加载 configs/settings.json；若不存在则尝试从旧 settings.json 迁移。

    规则:
    1. 新设置存在且有效 -> 直接加载；若旧文件同时存在则保留旧文件并记录标记。
    2. 新设置存在但 JSON 损坏 -> 不覆盖原文件，返回默认设置并记录错误。
    3. 新设置不存在而旧设置存在 -> 读取旧设置，仅转换指向当前项目旧目录
       chirp_configs/ 的路径，并写入新位置；旧文件保留不删除。
    4. 旧设置 JSON 损坏或写入新位置失败 -> 不静默覆盖原文件，返回明确状态与错误信息。
    """
    root = (base_dir or get_app_base_dir()).resolve()
    new_path = Path(settings_path) if settings_path is not None else get_settings_path(root)
    old_path = Path(legacy_path) if legacy_path is not None else get_legacy_settings_path(root)
    legacy_exists = old_path.is_file()

    # 1. 新设置文件存在: 优先使用新设置
    if new_path.is_file():
        try:
            settings = AppSettings.load(new_path)
            return SettingsLoadResult(
                settings=settings,
                status="loaded",
                settings_path=new_path,
                legacy_path=old_path,
                legacy_exists=legacy_exists,
            )
        except Exception as exc:
            return SettingsLoadResult(
                settings=AppSettings(),
                status="corrupted_new",
                settings_path=new_path,
                legacy_path=old_path,
                legacy_exists=legacy_exists,
                error_detail=str(exc),
            )

    # 2. 新设置不存在，但旧根目录设置存在: 执行迁移
    if legacy_exists:
        try:
            settings = AppSettings.load(old_path)
        except Exception as exc:
            return SettingsLoadResult(
                settings=AppSettings(),
                status="corrupted_legacy",
                settings_path=new_path,
                legacy_path=old_path,
                legacy_exists=True,
                error_detail=str(exc),
            )

        migrated_paths: list[tuple[str, str, str]] = []
        for attr in ("chirp_config", "json_config_override", "adc_data_file"):
            old_val = getattr(settings, attr)
            if isinstance(old_val, str) and old_val:
                new_val = migrate_legacy_config_path(old_val, base_dir=root)
                if new_val != old_val:
                    setattr(settings, attr, new_val)
                    migrated_paths.append((attr, old_val, new_val))

        try:
            settings.save(new_path)
        except Exception as exc:
            return SettingsLoadResult(
                settings=settings,
                status="migration_save_failed",
                settings_path=new_path,
                legacy_path=old_path,
                legacy_exists=True,
                error_detail=str(exc),
                migrated_paths=migrated_paths,
            )

        return SettingsLoadResult(
            settings=settings,
            status="migrated",
            settings_path=new_path,
            legacy_path=old_path,
            legacy_exists=True,
            migrated_paths=migrated_paths,
        )

    # 3. 均不存在: 使用默认设置
    return SettingsLoadResult(
        settings=AppSettings(),
        status="defaults",
        settings_path=new_path,
        legacy_path=old_path,
        legacy_exists=False,
    )
