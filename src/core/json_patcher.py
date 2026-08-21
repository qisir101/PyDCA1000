"""
修补 DCA1000 JSON 配置文件。

替代 MATLAB 的 changeFileNameInJasonFile.m（按行号替换），
改为标准的 JSON 读写。
"""

import json
from pathlib import Path


def patch_json_config(
    template_path: str | Path,
    output_path: str | Path,
    file_prefix: str,
    file_base_path: str,
    dca1000_ip: str | None = None,
    system_ip: str | None = None,
    capture_stop_mode: str = "infinite",
    duration_ms: int | None = None,
) -> Path:
    """
    读取 JSON 模板，修改采集输出路径和网络配置，写入输出文件。

    参数:
        template_path:  模板 JSON 路径 (如 datacard_config_lowPower.json)
        output_path:    输出 JSON 路径 (通常为 datacard_current.json)
        file_prefix:    输出文件名前缀 (不含扩展名)
        file_base_path: 输出目录路径
        dca1000_ip:     DCA1000 板卡 IP (可选，不传则不修改)
        system_ip:      本机 IP (可选，不传则不修改)

    返回:
        输出文件的 Path
    """
    template_path = Path(template_path)
    output_path = Path(output_path)

    with open(template_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    dca_cfg = config["DCA1000Config"]

    # 修补采集输出配置
    capture = dca_cfg["captureConfig"]
    capture["fileBasePath"] = file_base_path
    capture["filePrefix"] = file_prefix

    # 修补采集停止模式
    capture["captureStopMode"] = capture_stop_mode
    if capture_stop_mode == "duration" and duration_ms is not None:
        capture["durationToCapture_ms"] = duration_ms

    # 修补以太网配置 (可选)
    if dca1000_ip is not None:
        dca_cfg["ethernetConfig"]["DCA1000IPAddress"] = dca1000_ip
        dca_cfg["ethernetConfigUpdate"]["DCA1000IPAddress"] = dca1000_ip

    if system_ip is not None:
        dca_cfg["ethernetConfigUpdate"]["systemIPAddress"] = system_ip

    # 写入
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

    return output_path