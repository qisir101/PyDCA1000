"""
设备类型 → 模板文件映射。
"""

from dataclasses import dataclass

@dataclass(frozen=True)
class DeviceConfig:
    display_name: str
    low_power: bool
    json_template: str           # DCA1000 JSON 配置模板文件名
    sensor_restart_cfg: str      # 传感器重启 .cfg
    sensor_stop_cfg: str         # 传感器停止 .cfg

    # 后续可能加入更多设备特有参数


# 所有支持的设备
DEVICE_MAP: dict[str, DeviceConfig] = {
    "xWR6843/xWR1843/xWR1642": DeviceConfig(
        display_name="xWR6843 / xWR1843 / xWR1642",
        low_power=False,
        json_template="datacard_config.json",
        sensor_restart_cfg="sensor_restart.cfg",
        sensor_stop_cfg="sensor_stop.cfg",
    ),
    "xWRL6432/xWRL1432": DeviceConfig(
        display_name="xWRL6432 / xWRL1432",
        low_power=True,
        json_template="datacard_config_lowPower.json",
        sensor_restart_cfg="sensor_restart_lowPower.cfg",
        sensor_stop_cfg="sensor_stop_lowPower.cfg",
    ),
    "xWRL6844": DeviceConfig(
        display_name="xWRL6844",
        low_power=True,
        json_template="datacard_config_L6844.json",
        sensor_restart_cfg="sensor_restart_lowPower.cfg",
        sensor_stop_cfg="sensor_stop_lowPower.cfg",
    ),
}