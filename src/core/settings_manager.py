"""
持久化设置管理。用 JSON 替代 MATLAB 的 settings.txt (TSV 格式)。
"""

import json
from pathlib import Path
from dataclasses import dataclass, field, asdict


@dataclass
class AppSettings:
    com_port: int = 1
    device_type: str = "xWRL6432/xWRL1432"
    chirp_config: str = ".\\chirp_configs\\xWRL6432_presenceDetection.cfg"
    adc_data_file: str = ".\\data\\test.bin"
    uart_baudrate: int = 115200
    dca1000_ip: str = "192.168.33.180"
    system_ip: str = "192.168.33.30"
    json_config_override: str = ""
    capture_stop_mode: str = "infinite"
    duration_sec: int = 5

    DEVICE_TYPES = [
        "xWRL6432/xWRL1432",
        "xWR6843/xWR1843/xWR1642",
        "xWRL6844",
    ]

    @classmethod
    def load(cls, path: str | Path) -> "AppSettings":
        path = Path(path)
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
        return cls()

    def save(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(asdict(self), f, indent=2, ensure_ascii=False)