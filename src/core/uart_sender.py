"""
UART 串口发送模块 — 向 TI mmWave 雷达发送 chirp .cfg 配置。

替代 MATLAB 的 sendconfiguration.m / configureControlPort.m。

协议细节:
- 8N1, 默认 115200 baud, timeout 10s
- 逐字符发送 (1ms 间隔), 低功耗设备 CR/LF 终止, 标准设备 LF 终止
- 跳过 16 个不支持的命令 + 注释行 + 空行
- baudRate 命令: 修改串口波特率 (不发送到设备)
- 响应: "Done" = 成功, "Error" = 终止, "not recognized" = 终止, "Debug:" = 记录并继续
"""

import time
from pathlib import Path

import serial

from src.i18n import tr


_UNSUPPORTED_COMMANDS = {
    "dynamicRACfarCfg",
    "staticRACfarCfg",
    "dynamicRangeAngleCfg",
    "dynamic2DAngleCfg",
    "staticRangeAngleCfg",
    "antGeometry0",
    "antGeometry1",
    "antPhaseRot",
    "fovCfg",
    "numZones",
    "totNumRows",
    "sensorPosition",
    "occStateMach",
    "interiorBounds",
    "cuboidDef",
    "zoneNeighDef",
}


def send_chirp_config(
    com_port: int,
    cfg_path: str,
    baudrate: int = 115200,
    low_power: bool = False,
    log_fn=None,
    error_fn=None,
    lang: str | None = None,
) -> bool:
    """
    通过 UART 发送 chirp .cfg 配置到 TI mmWave 雷达。

    参数:
        com_port:   COM 口号 (纯数字)
        cfg_path:   .cfg 文件路径
        baudrate:   初始波特率 (默认 115200)
        low_power:  是否低功耗设备 (决定行终止符)
        log_fn:     日志回调 (可选)
        error_fn:   错误回调 (可选)
        lang:       日志显示语言 (可选，默认使用当前界面语言)

    返回:
        True 成功, False 失败
    """
    cfg_path = Path(cfg_path)
    if not cfg_path.exists():
        if error_fn:
            error_fn(tr("uart.cfg_not_found", lang=lang, path=cfg_path))
        return False

    port_name = f"COM{com_port}"
    terminator = "\r\n" if low_power else "\n"

    if log_fn:
        log_fn(tr("uart.open_port", lang=lang, port=port_name, baudrate=baudrate))

    try:
        ser = serial.Serial(
            port=port_name,
            baudrate=baudrate,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            timeout=10,
        )
        ser.reset_input_buffer()
        ser.reset_output_buffer()
    except serial.SerialException as e:
        if error_fn:
            error_fn(tr("uart.open_failed", lang=lang, port=port_name, error=e))
        return False

    current_baudrate = baudrate
    success = True

    try:
        with open(cfg_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        for line_num, line in enumerate(lines, 1):
            line = line.rstrip("\r\n")

            if len(line) <= 1:
                continue

            if line.startswith("%"):
                continue

            tokens = line.split()
            cmd = tokens[0]

            if cmd in _UNSUPPORTED_COMMANDS:
                continue

            if cmd == "baudRate" and len(tokens) >= 2:
                try:
                    new_baud = int(tokens[1])
                except ValueError:
                    if error_fn:
                        error_fn(
                            tr("uart.invalid_baudrate", lang=lang, line=line_num, value=tokens[1])
                        )
                    success = False
                    break

                if log_fn:
                    log_fn(
                        tr("uart.switch_baudrate", lang=lang, old=current_baudrate, new=new_baud)
                    )

                ser.close()
                time.sleep(0.5)
                try:
                    ser = serial.Serial(
                        port=port_name,
                        baudrate=new_baud,
                        bytesize=serial.EIGHTBITS,
                        parity=serial.PARITY_NONE,
                        stopbits=serial.STOPBITS_ONE,
                        timeout=10,
                    )
                    ser.reset_input_buffer()
                    ser.reset_output_buffer()
                except serial.SerialException as e:
                    if error_fn:
                        error_fn(tr("uart.reopen_failed", lang=lang, error=e))
                    success = False
                    break

                current_baudrate = new_baud
                continue

            _write_line_slow(ser, line, terminator)

            for _ in range(3):
                try:
                    response = ser.readline().decode("utf-8", errors="replace").strip()
                except Exception:
                    response = ""

                if not response:
                    continue

                if "Done" in response:
                    if log_fn:
                        log_fn(f"[UART] {cmd}: Done")
                    break
                elif "Error" in response:
                    if error_fn:
                        error_fn(
                            tr("uart.line_error", lang=lang, line=line_num, cmd=cmd, response=response)
                        )
                    success = False
                    break
                elif "not recognized" in response:
                    # 命令不被识别，终止执行
                    if error_fn:
                        error_fn(
                            tr(
                                "uart.cmd_not_recognized",
                                lang=lang,
                                line=line_num,
                                cmd=cmd,
                                response=response,
                            )
                        )
                    success = False
                    break
                elif "Debug:" in response:
                    # 调试信息，记录但不影响执行
                    if log_fn:
                        log_fn(f"[UART] {cmd}: {response}")
                    break
            else:
                pass

            if not success:
                break

    except Exception as e:
        if error_fn:
            error_fn(tr("uart.exception", lang=lang, error=e))
        success = False
    finally:
        if ser.is_open:
            ser.close()
        if log_fn:
            log_fn(tr("uart.port_closed", lang=lang))

    return success


def _write_line_slow(ser: serial.Serial, line: str, terminator: str):
    """逐字符发送一行命令，最后附加行终止符。

    字符间 1ms 延迟，避免雷达 UART 缓冲区溢出。
    """
    for ch in line:
        ser.write(ch.encode("ascii"))
        time.sleep(0.001)
    ser.write(terminator.encode("ascii"))
