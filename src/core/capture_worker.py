"""
DCA1000 采集工作线程。

在 QThread 中按顺序调用 DCA1000EVM_CLI_Control.exe，
通过信号将日志和状态推送到 GUI。

注意: start_record 在所有模式下都立即返回，不会阻塞。
录制由 DCA1000 固件在后台执行，需要 worker 等待适当时机后
调用 stop_record 结束录制并保存文件。
"""

import queue
import subprocess
import sys
import threading
import time
from pathlib import Path

_WIN = sys.platform == "win32"
if _WIN:
    import ctypes
    from ctypes import wintypes

from PySide6.QtCore import QThread, Signal

from src.core.paths import get_bin_dir
from src.core.uart_sender import send_chirp_config
from src.i18n import get_language, tr

# 稳定采集结果状态（不依赖界面显示语言）
RESULT_SUCCESS = "success"
RESULT_INTERRUPTED = "interrupted"
RESULT_FAILED = "failed"


class CaptureWorker(QThread):
    """异步执行 DCA1000 采集流程的工作线程。

    业务结果通过独立信号 `capture_result(status, summary)` 发出，
    不覆盖原生 `QThread.finished()` 信号，每次 `run()` 保证仅发出一次终态结果。
    """

    log = Signal(str)
    error = Signal(str)
    step_changed = Signal(str)
    capture_result = Signal(str, str)  # (result_status, summary_message)

    def __init__(self, config: dict, parent=None):
        """
        config 字典包含:
            - json_config:        configs/datacard_current.json 完整路径
            - capture_stop_mode:  "infinite" / "duration"
            - com_port:           雷达配置 COM 口号 (纯数字)
            - chirp_cfg:          chirp .cfg 文件路径
            - uart_baudrate:      串口波特率 (默认 115200)
            - device_type:        设备类型字符串
            - low_power:          是否低功耗设备 (bool)
            - duration_sec:       按时长模式的秒数
            - bin_dir:            (可选) TI CLI 目录覆盖，默认使用 src/bin/
            - language:           (可选) 日志显示语言，默认读取当前 i18n 语言
        """
        super().__init__(parent)
        self.cfg = config
        self._bin_dir = Path(config["bin_dir"]) if config.get("bin_dir") else get_bin_dir()
        self._lang = config.get("language") or get_language()
        self._cancelled = False
        self._stop_requested = False
        self._start_record_proc = None
        self._record_started = False

    # ------------------------------------------------------------------
    # 公共 API
    # ------------------------------------------------------------------

    def cancel(self):
        """请求取消当前采集。"""
        if not self._cancelled:
            self._cancelled = True
            self.log.emit(tr("worker.cancel_requested", lang=self._lang))

    def request_stop(self):
        """请求停止录制 (infinite 模式手动停止)。"""
        if not self._stop_requested:
            self._stop_requested = True
            self.log.emit(tr("worker.stop_requested", lang=self._lang))

    # ------------------------------------------------------------------
    # 线程主循环（统一业务结果出口，保证仅发出一次 capture_result）
    # ------------------------------------------------------------------

    def run(self):
        """QThread 入口。"""
        status = RESULT_FAILED
        summary = ""
        try:
            status, summary = self._do_capture()
        except Exception as exc:
            self.error.emit(tr("worker.exception", lang=self._lang, error=exc))
            if self._record_started:
                self._best_effort_stop_record()
            status = RESULT_FAILED
            summary = str(exc)
        finally:
            self._terminate_start_record()

        self.capture_result.emit(status, summary)

    # ------------------------------------------------------------------
    # 采集步骤
    # ------------------------------------------------------------------

    def _do_capture(self) -> tuple[str, str]:
        exe = self._exe("DCA1000EVM_CLI_Control.exe")
        json_cfg = self.cfg["json_config"]
        stop_mode = self.cfg.get("capture_stop_mode", "infinite")
        self._record_started = False

        # ---- Step 1: reset_ar_device ----
        if self._cancelled or self._stop_requested:
            return RESULT_INTERRUPTED, tr("worker.cancelled_before_record", lang=self._lang)
        self.step_changed.emit(tr("status.starting", lang=self._lang))
        ok, err_summary = self._run_exe(exe, ["reset_ar_device", json_cfg])
        if not ok:
            return RESULT_FAILED, err_summary
        self._sleep(3, tr("worker.wait_reset", lang=self._lang))

        # ---- Step 2: fpga ----
        if self._cancelled or self._stop_requested:
            return RESULT_INTERRUPTED, tr("worker.cancelled_before_record", lang=self._lang)
        ok, err_summary = self._run_exe(exe, ["fpga", json_cfg])
        if not ok:
            return RESULT_FAILED, err_summary

        # ---- Step 3: record ----
        if self._cancelled or self._stop_requested:
            return RESULT_INTERRUPTED, tr("worker.cancelled_before_record", lang=self._lang)
        ok, err_summary = self._run_exe(exe, ["record", json_cfg])
        if not ok:
            return RESULT_FAILED, err_summary

        # ---- Step 4: start_record (常驻进程，不等待退出) ----
        if self._cancelled or self._stop_requested:
            return RESULT_INTERRUPTED, tr("worker.cancelled_before_record", lang=self._lang)
        self.step_changed.emit(tr("status.capturing", lang=self._lang))
        ok, err_summary = self._run_start_record(exe, json_cfg)
        if not ok:
            return RESULT_FAILED, err_summary
        self._record_started = True

        # ---- Step 5: UART 发送 chirp 配置 ----
        if self._cancelled or self._stop_requested:
            self.step_changed.emit(tr("status.stopping", lang=self._lang))
            stop_ok, stop_err = self._run_stop_record(exe, json_cfg, stop_mode)
            self._record_started = False
            if not stop_ok:
                return RESULT_FAILED, stop_err
            return RESULT_INTERRUPTED, tr("worker.cancelled_before_record", lang=self._lang)

        self.step_changed.emit(tr("status.sending_chirp", lang=self._lang))
        uart_ok = send_chirp_config(
            com_port=self.cfg["com_port"],
            cfg_path=self.cfg["chirp_cfg"],
            baudrate=self.cfg.get("uart_baudrate", 115200),
            low_power=self.cfg.get("low_power", False),
            log_fn=lambda msg: self.log.emit(msg),
            error_fn=lambda msg: self.error.emit(msg),
            lang=self._lang,
        )
        if not uart_ok:
            # 录制已启动，按 TI 现有流程尽力执行 stop_record（不强杀进程）
            self._best_effort_stop_record()
            return RESULT_FAILED, tr("worker.uart_failed", lang=self._lang)

        # ---- Step 6: 等待录制 ----
        cancelled = False
        if stop_mode == "infinite":
            self.log.emit(tr("worker.recording", lang=self._lang))
            elapsed = 0
            while not self._stop_requested and not self._cancelled:
                self.step_changed.emit(
                    tr(
                        "status.capturing_elapsed",
                        lang=self._lang,
                        elapsed=self._format_elapsed(elapsed),
                    )
                )
                self._interruptible_sleep(1.0)
                elapsed += 1
            cancelled = self._cancelled
        elif stop_mode == "duration":
            # 文档 7.3 节: DLL 的 duration 计时器从收到第一个 packet 开始，
            # 而非 start_record 调用时刻。加 1s 缓冲。
            duration_sec = self.cfg.get("duration_sec", 5)
            self.log.emit(tr("worker.duration_notice", lang=self._lang))
            self.log.emit(tr("worker.recording", lang=self._lang))
            self._countdown_sleep(duration_sec + 1)
            cancelled = self._cancelled

        # ---- Step 7: stop_record ----
        # 无论是否取消，都需要调用 stop_record；stop_record 失败优先于中断/成功
        self.step_changed.emit(tr("status.stopping", lang=self._lang))
        stop_ok, stop_err = self._run_stop_record(exe, json_cfg, stop_mode)
        self._record_started = False
        if not stop_ok:
            return RESULT_FAILED, stop_err
        if cancelled:
            return RESULT_INTERRUPTED, tr("worker.interrupted_saved", lang=self._lang)

        # ---- 完成 ----
        self.step_changed.emit(tr("status.completed", lang=self._lang))
        return RESULT_SUCCESS, tr("worker.completed_saved", lang=self._lang)

    # ------------------------------------------------------------------
    # 内部辅助（不直接发出 capture_result，由 run() 统一收口）
    # ------------------------------------------------------------------

    def _best_effort_stop_record(self):
        """在 start_record 已启动后发生 UART 失败或异常时，尽力执行 stop_record。"""
        if not self._record_started:
            return
        self._record_started = False
        try:
            exe = self._exe("DCA1000EVM_CLI_Control.exe")
            json_cfg = self.cfg["json_config"]
            stop_mode = self.cfg.get("capture_stop_mode", "infinite")
            self.step_changed.emit(tr("status.stopping", lang=self._lang))
            self._run_stop_record(exe, json_cfg, stop_mode)
        except Exception as exc:
            self.error.emit(tr("worker.exception", lang=self._lang, error=exc))

    def _run_start_record(self, exe: str, json_cfg: str) -> tuple[bool, str]:
        """异步启动 start_record (常驻进程，不等待退出)。

        DCA1000 文档 10.1: start_record 是非阻塞调用，但进程本身
        在录制期间保持运行。用 Popen 启动，读几秒输出确认启动成功。
        """
        cmd = [exe, "start_record", json_cfg]
        self.log.emit(f"[CMD] {' '.join(cmd)}")

        try:
            popen_kwargs = dict(
                cwd=str(self._bin_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            if _WIN:
                popen_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
            proc = subprocess.Popen(cmd, **popen_kwargs)
        except FileNotFoundError:
            self.error.emit(tr("worker.exe_not_found", lang=self._lang, exe=exe))
            return False, tr("worker.exe_not_found_short", lang=self._lang)

        self._start_record_proc = proc

        q: queue.Queue[str | None] = queue.Queue()

        def _reader():
            if proc.stdout is not None:
                for line in proc.stdout:
                    q.put(line.rstrip("\n"))
            q.put(None)

        t = threading.Thread(target=_reader, daemon=True)
        t.start()

        ok = True
        fail_summary = ""
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                while True:
                    try:
                        line = q.get_nowait()
                    except queue.Empty:
                        break
                    if line is None:
                        break
                    if line:
                        self.log.emit(line)
                        if "fail" in line.lower() or "error" in line.lower():
                            ok = False
                            fail_summary = tr("worker.start_record_failed", lang=self._lang)
                if proc.returncode != 0 and ok:
                    ok = False
                    self.error.emit(
                        tr("worker.start_record_exit", lang=self._lang, code=proc.returncode)
                    )
                    fail_summary = tr("worker.start_record_failed", lang=self._lang)
                break
            try:
                line = q.get(timeout=0.2)
                if line is None:
                    break
                self.log.emit(line)
                if "success" in line.lower():
                    ok = True
                    break
                if "fail" in line.lower() or "error" in line.lower():
                    ok = False
                    self.error.emit(line)
                    fail_summary = tr("worker.start_record_failed", lang=self._lang)
                    break
            except queue.Empty:
                continue

        if ok and _WIN:
            self._hide_record_windows()

        return ok, fail_summary

    def _terminate_start_record(self):
        """清理 start_record 进程引用，不强制终止进程。"""
        self._start_record_proc = None

    if _WIN:
        def _find_record_windows(self) -> list[tuple[int, str]]:
            """查找 DCA1000EVM_CLI_Record.exe 的控制台窗口。"""
            results = []
            expected_title = str(self._bin_dir / "DCA1000EVM_CLI_Record.exe")

            user32 = ctypes.windll.user32
            EnumWindows = user32.EnumWindows
            GetWindowTextLengthW = user32.GetWindowTextLengthW
            GetWindowTextW = user32.GetWindowTextW
            WNDENUMPROC = ctypes.WINFUNCTYPE(
                ctypes.c_bool, wintypes.HWND, wintypes.LPARAM
            )

            def callback(hwnd, _):
                length = GetWindowTextLengthW(hwnd)
                if length > 0:
                    buf = ctypes.create_unicode_buffer(length + 1)
                    GetWindowTextW(hwnd, buf, length + 1)
                    title = buf.value
                    if title == expected_title:
                        results.append((hwnd, title))
                return True

            EnumWindows(WNDENUMPROC(callback), 0)
            return results

        def _hide_record_windows(self):
            """隐藏 Record.exe 控制台窗口。"""
            try:
                user32 = ctypes.windll.user32
                wins = self._find_record_windows()
                if wins:
                    for hwnd, _ in wins:
                        user32.ShowWindow(hwnd, 0)  # SW_HIDE
            except Exception:
                pass

    @staticmethod
    def _format_elapsed(seconds: int) -> str:
        """将秒数格式化为可读时间。"""
        h, rem = divmod(seconds, 3600)
        m, s = divmod(rem, 60)
        if h > 0:
            return f"{h}h {m}m {s}s"
        if m > 0:
            return f"{m}m {s}s"
        return f"{s}s"

    @staticmethod
    def _format_hms(seconds: int) -> str:
        """始终格式化为 Xh Xm Xs。"""
        h, rem = divmod(seconds, 3600)
        m, s = divmod(rem, 60)
        return f"{h}h {m}m {s}s"

    def _exe(self, name: str) -> str:
        return str(self._bin_dir / name)

    def _run_stop_record(self, exe: str, json_cfg: str, stop_mode: str) -> tuple[bool, str]:
        """执行 stop_record，duration 模式下容忍 'No record process is running'。"""
        cmd = [exe, "stop_record", json_cfg]
        self.log.emit(f"[CMD] {' '.join(cmd)}")

        try:
            proc = subprocess.run(
                cmd,
                cwd=str(self._bin_dir),
                capture_output=True,
                text=True,
                timeout=30,
                **({"creationflags": subprocess.CREATE_NO_WINDOW} if _WIN else {}),
            )
        except subprocess.TimeoutExpired:
            self.error.emit(tr("worker.stop_record_timeout", lang=self._lang))
            return False, tr("worker.stop_record_timeout_short", lang=self._lang)
        except FileNotFoundError:
            self.error.emit(tr("worker.exe_not_found", lang=self._lang, exe=exe))
            return False, tr("worker.exe_not_found_short", lang=self._lang)

        if proc.stdout:
            self.log.emit(proc.stdout.strip())
        if proc.stderr:
            self.log.emit(f"[STDERR] {proc.stderr.strip()}")

        if proc.returncode != 0:
            stdout = (proc.stdout or "").lower()
            if stop_mode == "duration" and "no record process" in stdout:
                self.log.emit(tr("worker.stop_record_auto_stopped", lang=self._lang))
                return True, ""
            self.error.emit(
                tr("worker.stop_record_nonzero", lang=self._lang, code=proc.returncode)
            )
            return False, tr("worker.exit_code_short", lang=self._lang, code=proc.returncode)

        return True, ""

    def _run_exe(self, exe: str, args: list[str], timeout: int = 30) -> tuple[bool, str]:
        """同步执行一条 CLI 命令。cwd 固定设为 src/bin/。"""
        cmd = [exe] + args
        self.log.emit(f"[CMD] {' '.join(cmd)}")

        try:
            proc = subprocess.run(
                cmd,
                cwd=str(self._bin_dir),
                capture_output=True,
                text=True,
                timeout=timeout,
                **({"creationflags": subprocess.CREATE_NO_WINDOW} if _WIN else {}),
            )
        except subprocess.TimeoutExpired:
            self.error.emit(
                tr("worker.cmd_timeout", lang=self._lang, timeout=timeout, cmd=" ".join(cmd))
            )
            return False, tr("worker.cmd_timeout_short", lang=self._lang)
        except FileNotFoundError:
            self.error.emit(tr("worker.exe_not_found", lang=self._lang, exe=exe))
            return False, tr("worker.exe_not_found_short", lang=self._lang)

        if proc.stdout:
            self.log.emit(proc.stdout.strip())
        if proc.stderr:
            self.log.emit(f"[STDERR] {proc.stderr.strip()}")

        if proc.returncode != 0:
            self.error.emit(
                tr(
                    "worker.cmd_nonzero",
                    lang=self._lang,
                    code=proc.returncode,
                    cmd=" ".join(cmd),
                )
            )
            return False, tr("worker.exit_code_short", lang=self._lang, code=proc.returncode)

        return True, ""

    def _sleep(self, seconds: float, reason: str = ""):
        """带取消/停止检查的分段睡眠。"""
        if reason:
            self.log.emit(tr("worker.wait_prefix", lang=self._lang, reason=reason))
        interval = 0.1
        elapsed = 0.0
        while elapsed < seconds:
            if self._cancelled or self._stop_requested:
                return
            time.sleep(min(interval, seconds - elapsed))
            elapsed += interval

    def _interruptible_sleep(self, seconds: float):
        """带取消和停止检查的分段睡眠 (1s 粒度)。"""
        interval = 0.1
        elapsed = 0.0
        while elapsed < seconds:
            if self._cancelled or self._stop_requested:
                return
            time.sleep(min(interval, seconds - elapsed))
            elapsed += interval

    def _countdown_sleep(self, seconds: int):
        """倒计时睡眠，每秒更新状态栏剩余时间。"""
        for remaining in range(seconds, 0, -1):
            if self._cancelled:
                return
            self.step_changed.emit(
                tr(
                    "status.capturing_remaining",
                    lang=self._lang,
                    remaining=self._format_hms(remaining),
                )
            )
            self._interruptible_sleep(1.0)
