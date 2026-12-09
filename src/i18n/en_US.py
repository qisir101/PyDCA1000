"""English (en_US) translation catalog."""

TRANSLATIONS: dict[str, str] = {
    # Top language selector
    "lang.label": "Language:",

    # Config panel groups
    "group.device": "Device && Connection",
    "group.network": "DCA1000 Network Settings",
    "group.dca_config": "DCA1000 Configuration",
    "group.capture": "Capture Settings",
    "group.mode": "Recording Mode",

    # Form labels
    "label.com_port": "Config COM Port:",
    "label.device_type": "Device Model:",
    "label.system_ip": "Host IP:",
    "label.dca1000_ip": "DCA1000 IP:",
    "label.custom_json": "Custom JSON:",
    "label.chirp_cfg": "Chirp Config (.cfg):",
    "label.output_file": "Output Data File:",
    "label.stop_mode": "Stop Mode:",
    "label.duration": "Duration:",

    # Placeholders and suffixes
    "placeholder.custom_json": "Leave blank to use device default template",
    "suffix.hour": " h",
    "suffix.minute": " m",
    "suffix.second": " s",

    # Recording mode options
    "mode.infinite": "Infinite (Manual Stop)",
    "mode.duration": "Duration",

    # Buttons
    "btn.start_capture": "Start Capture",
    "btn.stop_recording": "Stop Recording",
    "btn.cancel_capture": "Cancel Capture",
    "btn.clear_cli_log": "Clear CLI Log",
    "btn.clear_log": "Clear Log",
    "btn.save_log": "Save Log",

    # File dialogs
    "dialog.select_chirp.title": "Select Chirp Configuration File",
    "dialog.select_chirp.filter": "CFG Files (*.cfg);;All Files (*)",
    "dialog.select_output.title": "Select Output Data File",
    "dialog.select_output.filter": "BIN Files (*.bin);;All Files (*)",
    "dialog.select_json.title": "Select DCA1000 JSON Configuration File",
    "dialog.select_json.filter": "JSON Files (*.json);;All Files (*)",
    "dialog.save_log.title": "Save Log",
    "dialog.save_log.filter": "Text Files (*.txt);;All Files (*)",

    # Status bar
    "status.ready": "Ready",
    "status.starting": "Starting capture",
    "status.capturing": "Capturing...",
    "status.capturing_elapsed": "Capturing... {elapsed}",
    "status.capturing_remaining": "Capturing... {remaining} remaining",
    "status.sending_chirp": "Sending chirp config...",
    "status.stopping": "Stopping recording...",
    "status.completed": "Capture completed",
    "status.interrupted": "Capture interrupted",
    "status.failed": "Capture failed",
    "status.closing_wait": "Stopping capture before closing...",

    # Main window dialogs & validation
    "msg.settings_warning.title": "Settings Notice",
    "msg.settings_save_error.title": "Failed to Save Settings",
    "msg.settings_save_error.body": "Unable to save settings file {path}:\n{error}",
    "msg.settings_corrupted_new": (
        "Failed to parse settings file {path}. Using default settings; the original file was not overwritten.\n"
        "Details: {error}"
    ),
    "msg.settings_corrupted_legacy": (
        "Failed to parse legacy settings file {path}. Using default settings; the original file was not overwritten.\n"
        "Details: {error}"
    ),
    "msg.settings_migration_save_failed": (
        "Loaded legacy settings from {legacy_path}, but failed to write {new_path}.\n"
        "Details: {error}"
    ),
    "msg.config_error.title": "Configuration Error",
    "msg.json_error.title": "JSON Configuration Error",
    "msg.missing_chirp_cfg": "Chirp configuration file not found:\n{path}",
    "msg.missing_custom_json": "Custom DCA1000 JSON file not found:\n{path}",
    "msg.missing_default_json": (
        "Default DCA1000 JSON template not found for device {device}.\n"
        "Place one of the following files in {configs_dir}, or select a Custom JSON:\n{templates}"
    ),
    "msg.invalid_duration": "Recording duration must be greater than 0 seconds in Duration mode.",
    "msg.missing_output_file": "Please specify an output data file path.",
    "msg.missing_ti_binaries.title": "Missing TI DCA1000 Runtime Files",
    "msg.missing_ti_binaries.body": (
        "Cannot start capture because the following TI DCA1000 CLI / DLL files are missing:\n{files}\n\n"
        "Expected directory:\n{bin_dir}\n"
        "See docs/INSTALL_AND_BUILD.md to restore or update these files."
    ),
    "msg.clear_cli_failed.title": "Clear Failed",
    "msg.clear_cli_failed.body": "Unable to clear CLI log file:\n{error}",
    "msg.save_log_failed.title": "Save Failed",
    "msg.save_log_failed.body": "Unable to save log file:\n{error}",

    # Main window logs
    "log.capture_start": "========== Capture Started ==========",
    "log.capture_end": "========== Capture Ended ==========",
    "log.error_prefix": "[Error] {msg}",
    "log.result.success": "[Completed] {summary}",
    "log.result.interrupted": "[Interrupted] {summary}",
    "log.result.failed": "[Failed] {summary}",
    "log.cli_log_cleared": "[Action] Cleared CLI log: {name}",
    "log.cli_log_missing": "[Action] CLI log file does not exist: {name}",
    "log.log_saved": "[Action] Log saved: {path}",
    "log.settings_migrated": "[Settings] Migrated legacy settings to {path} (legacy file kept)",
    "log.settings_legacy_kept": "[Settings] Loaded {new_path}; legacy root file {legacy_path} kept",
    "log.close_wait": "[Close] Waiting for capture thread to exit safely...",
    "log.close_timeout": "[Warning] Timed out waiting for capture thread to exit; please wait for the CLI command to finish before closing (thread was not force-terminated).",

    # Worker logs & results
    "worker.cancel_requested": "[User] Capture cancellation requested",
    "worker.stop_requested": "[Manual] Stopping recording...",
    "worker.exception": "Capture workflow exception: {error}",
    "worker.wait_reset": "Waiting for device reset (3s)",
    "worker.wait_prefix": "[Wait] {reason}",
    "worker.uart_failed": "Failed to send UART configuration",
    "worker.recording": "Recording in progress...",
    "worker.duration_notice": "[Notice] DLL timing starts on the first data packet; actual duration may be slightly shorter than configured",
    "worker.interrupted_saved": "Recording interrupted by user; captured data saved",
    "worker.cancelled_before_record": "Capture cancelled by user",
    "worker.completed_saved": "Capture completed; data saved",
    "worker.exe_not_found": "Executable not found: {exe}",
    "worker.exe_not_found_short": "Executable not found",
    "worker.start_record_exit": "start_record exited with code {code}",
    "worker.start_record_failed": "start_record failed",
    "worker.stop_record_timeout": "stop_record timed out (>30s)",
    "worker.stop_record_timeout_short": "stop_record timed out",
    "worker.stop_record_auto_stopped": "[Info] DLL already stopped recording automatically (duration mode)",
    "worker.stop_record_nonzero": "stop_record returned non-zero exit code ({code})",
    "worker.cmd_timeout": "Command timed out (>{timeout}s): {cmd}",
    "worker.cmd_timeout_short": "Command timed out",
    "worker.cmd_nonzero": "Command returned non-zero exit code ({code}): {cmd}",
    "worker.exit_code_short": "Exit code {code}",

    # UART logs & errors
    "uart.cfg_not_found": "Chirp configuration file not found: {path}",
    "uart.open_port": "[UART] Opening {port} @ {baudrate} baud",
    "uart.open_failed": "Unable to open serial port {port}: {error}",
    "uart.invalid_baudrate": "Line {line}: invalid baud rate {value}",
    "uart.switch_baudrate": "[UART] Switching baud rate: {old} -> {new}",
    "uart.reopen_failed": "Unable to reopen serial port after baud rate change: {error}",
    "uart.line_error": "Line {line} [{cmd}]: {response}",
    "uart.cmd_not_recognized": "Line {line} [{cmd}]: command not recognized - {response}",
    "uart.exception": "UART transmission exception: {error}",
    "uart.port_closed": "[UART] Serial port closed",
}
