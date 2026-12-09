"""
设备类型 → 默认 DCA1000 JSON 模板映射。
"""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DeviceConfig:
    display_name: str
    low_power: bool
    json_template: str                           # 首选默认 DCA1000 JSON 模板文件名
    fallback_json_templates: tuple[str, ...] = ()  # 兼容备选模板文件名


# 所有可选设备映射（当前仅 IWR6843ISK-ODS + DCA1000EVM 已完成实际硬件验证）
DEVICE_MAP: dict[str, DeviceConfig] = {
    "xWR6843/xWR1843/xWR1642": DeviceConfig(
        display_name="xWR6843 / xWR1843 / xWR1642",
        low_power=False,
        json_template="DCA1000EVM_demo.json",
        fallback_json_templates=("datacard_config.json",),
    ),
    "xWRL6432/xWRL1432": DeviceConfig(
        display_name="xWRL6432 / xWRL1432",
        low_power=True,
        json_template="datacard_config_lowPower.json",
    ),
    "xWRL6844": DeviceConfig(
        display_name="xWRL6844",
        low_power=True,
        json_template="datacard_config_L6844.json",
    ),
}


def get_expected_json_templates(device_type: str) -> tuple[str, ...]:
    """返回指定设备类型按优先级排列的默认 JSON 模板文件名列表。"""
    device_cfg = DEVICE_MAP[device_type]
    return (device_cfg.json_template, *device_cfg.fallback_json_templates)


def resolve_default_json_template(device_type: str, configs_dir: Path) -> Path:
    """在 configs_dir 中查找指定设备类型的默认 JSON 模板。

    若首选模板存在则返回首选模板；否则按顺序检查兼容备选模板；
    若均不存在，返回首选模板路径以便调用方明确报错。
    """
    candidates = get_expected_json_templates(device_type)
    for name in candidates:
        candidate = configs_dir / name
        if candidate.is_file():
            return candidate
    return configs_dir / candidates[0]
