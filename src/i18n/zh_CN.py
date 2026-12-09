"""简体中文翻译字典。"""

TRANSLATIONS: dict[str, str] = {
    # 顶部语言切换
    "lang.label": "语言:",

    # 配置面板分组
    "group.device": "设备与连接",
    "group.network": "DCA1000 网络设置",
    "group.dca_config": "DCA1000 配置",
    "group.capture": "采集配置",
    "group.mode": "录制模式",

    # 表单标签
    "label.com_port": "配置 COM 口:",
    "label.device_type": "设备型号:",
    "label.system_ip": "本机 IP:",
    "label.dca1000_ip": "DCA1000 IP:",
    "label.custom_json": "自定义 JSON:",
    "label.chirp_cfg": "Chirp 配置文件:",
    "label.output_file": "输出数据文件:",
    "label.stop_mode": "停止方式:",
    "label.duration": "录制时长:",

    # 占位文字与后缀
    "placeholder.custom_json": "留空则使用设备默认模板",
    "suffix.hour": " 时",
    "suffix.minute": " 分",
    "suffix.second": " 秒",

    # 录制模式选项
    "mode.infinite": "不限时 (手动停止)",
    "mode.duration": "按时长",

    # 按钮
    "btn.start_capture": "开始采集",
    "btn.stop_recording": "停止录制",
    "btn.cancel_capture": "取消采集",
    "btn.clear_cli_log": "清除 CLI 日志",
    "btn.clear_log": "清空日志",
    "btn.save_log": "保存日志",

    # 文件对话框
    "dialog.select_chirp.title": "选择 Chirp 配置文件",
    "dialog.select_chirp.filter": "CFG 文件 (*.cfg);;所有文件 (*)",
    "dialog.select_output.title": "选择输出数据文件",
    "dialog.select_output.filter": "BIN 文件 (*.bin);;所有文件 (*)",
    "dialog.select_json.title": "选择 DCA1000 JSON 配置文件",
    "dialog.select_json.filter": "JSON 文件 (*.json);;所有文件 (*)",
    "dialog.save_log.title": "保存日志",
    "dialog.save_log.filter": "文本文件 (*.txt);;所有文件 (*)",

    # 状态栏
    "status.ready": "就绪",
    "status.starting": "开始采集",
    "status.capturing": "正在采集...",
    "status.capturing_elapsed": "正在采集... {elapsed}",
    "status.capturing_remaining": "正在采集... 剩余 {remaining}",
    "status.sending_chirp": "发送 Chirp 配置...",
    "status.stopping": "正在停止录制...",
    "status.completed": "采集完成",
    "status.interrupted": "采集中断",
    "status.failed": "采集失败",
    "status.closing_wait": "正在停止采集后关闭窗口...",

    # 主窗口提示框与校验
    "msg.settings_warning.title": "设置加载提示",
    "msg.settings_save_error.title": "设置保存失败",
    "msg.settings_save_error.body": "无法保存设置文件 {path}:\n{error}",
    "msg.settings_corrupted_new": (
        "无法解析设置文件 {path}，当前已使用默认设置运行，原文件未被覆盖。\n错误详情: {error}"
    ),
    "msg.settings_corrupted_legacy": (
        "无法解析旧设置文件 {path}，当前已使用默认设置运行，原文件未被覆盖。\n错误详情: {error}"
    ),
    "msg.settings_migration_save_failed": (
        "已读取旧设置 {legacy_path}，但无法写入新位置 {new_path}。\n错误详情: {error}"
    ),
    "msg.config_error.title": "配置错误",
    "msg.json_error.title": "JSON 配置错误",
    "msg.missing_chirp_cfg": "未找到 Chirp 配置文件:\n{path}",
    "msg.missing_custom_json": "未找到指定的自定义 DCA1000 JSON 文件:\n{path}",
    "msg.missing_default_json": (
        "未找到设备 {device} 的默认 DCA1000 JSON 模板。\n"
        "请将以下文件之一放入 {configs_dir}，或在界面中指定自定义 JSON:\n{templates}"
    ),
    "msg.invalid_duration": "按时长模式下的录制时长必须大于 0 秒。",
    "msg.missing_output_file": "请指定输出数据文件路径。",
    "msg.missing_ti_binaries.title": "缺少 TI DCA1000 运行文件",
    "msg.missing_ti_binaries.body": (
        "无法开始采集，以下 TI DCA1000 CLI / DLL 运行文件缺失：\n{files}\n\n"
        "请确认这些文件位于：\n{bin_dir}\n"
        "如文件缺失或需要更新，请参阅 docs/INSTALL_AND_BUILD.md。"
    ),
    "msg.clear_cli_failed.title": "清除失败",
    "msg.clear_cli_failed.body": "无法清除 CLI 日志文件:\n{error}",
    "msg.save_log_failed.title": "保存失败",
    "msg.save_log_failed.body": "无法保存日志文件:\n{error}",

    # 主窗口日志
    "log.capture_start": "========== 开始采集 ==========",
    "log.capture_end": "========== 采集结束 ==========",
    "log.error_prefix": "[错误] {msg}",
    "log.result.success": "[完成] {summary}",
    "log.result.interrupted": "[中断] {summary}",
    "log.result.failed": "[失败] {summary}",
    "log.cli_log_cleared": "[操作] 已清除 CLI 日志: {name}",
    "log.cli_log_missing": "[操作] CLI 日志文件不存在: {name}",
    "log.log_saved": "[操作] 日志已保存: {path}",
    "log.settings_migrated": "[设置] 已从旧设置迁移至 {path}（旧文件已保留）",
    "log.settings_legacy_kept": "[设置] 已优先加载 {new_path}，根目录旧设置 {legacy_path} 已保留",
    "log.close_wait": "[关闭] 正在等待采集线程安全退出...",
    "log.close_timeout": "[警告] 等待采集线程退出超时，请等待底层 CLI 命令结束或稍后再关闭窗口（未强制终止线程）。",

    # Worker 日志与结果
    "worker.cancel_requested": "[用户] 取消采集请求已发送",
    "worker.stop_requested": "[手动] 正在停止录制...",
    "worker.exception": "采集流程异常: {error}",
    "worker.wait_reset": "等待设备复位 (3s)",
    "worker.wait_prefix": "[等待] {reason}",
    "worker.uart_failed": "UART 配置发送失败",
    "worker.recording": "正在录制中...",
    "worker.duration_notice": "[注意] DLL 计时从首个数据包开始，实际录制可能略短于设定值",
    "worker.interrupted_saved": "用户中断录制，数据已保存",
    "worker.cancelled_before_record": "用户取消采集",
    "worker.completed_saved": "采集完成，数据已保存",
    "worker.exe_not_found": "找不到可执行文件: {exe}",
    "worker.exe_not_found_short": "找不到可执行文件",
    "worker.start_record_exit": "start_record 退出，退出码 {code}",
    "worker.start_record_failed": "start_record 失败",
    "worker.stop_record_timeout": "stop_record 超时 (>30s)",
    "worker.stop_record_timeout_short": "stop_record 超时",
    "worker.stop_record_auto_stopped": "[信息] DLL 已自动停止录制 (duration 模式)",
    "worker.stop_record_nonzero": "stop_record 返回非零退出码 ({code})",
    "worker.cmd_timeout": "命令超时 (>{timeout}s): {cmd}",
    "worker.cmd_timeout_short": "命令超时",
    "worker.cmd_nonzero": "命令返回非零退出码 ({code}): {cmd}",
    "worker.exit_code_short": "退出码 {code}",

    # UART 日志与错误
    "uart.cfg_not_found": "Chirp 配置文件不存在: {path}",
    "uart.open_port": "[UART] 打开 {port} @ {baudrate} baud",
    "uart.open_failed": "无法打开串口 {port}: {error}",
    "uart.invalid_baudrate": "第 {line} 行: 无效波特率 {value}",
    "uart.switch_baudrate": "[UART] 切换波特率: {old} -> {new}",
    "uart.reopen_failed": "切换波特率后无法重新打开串口: {error}",
    "uart.line_error": "第 {line} 行 [{cmd}]: {response}",
    "uart.cmd_not_recognized": "第 {line} 行 [{cmd}]: 命令不被识别 - {response}",
    "uart.exception": "UART 发送异常: {error}",
    "uart.port_closed": "[UART] 串口已关闭",
}
