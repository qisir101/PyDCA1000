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

from src.core.uart_sender import send_chirp_config

_BIN_DIR = (Path(__file__).resolve().parent.parent / "bin").resolve(strict=True)


class CaptureWorker(QThread):
    """异步执行 DCA1000 采集流程的工作线程。"""

    log = Signal(str)
    error = Signal(str)
    step_changed = Signal(str)
    finished = Signal(bool, str)

    def __init__(self, config: dict, parent=None):
        """
        config 字典包含:
            - json_config:        datacard_current.json 完整路径
            - capture_stop_mode:  "infinite" / "duration"
            - com_port:           雷达配置 COM 口号 (纯数字)
            - chirp_cfg:          chirp .cfg 文件路径
            - uart_baudrate:      串口波特率 (默认 115200)
            - device_type:        设备类型字符串
            - low_power:          是否低功耗设备 (bool)
            - sensor_stop_cfg:    sensor_stop .cfg 路径
            - sensor_restart_cfg: sensor_restart .cfg 路径
            - duration_sec:       按时长模式的秒数
        """
        super().__init__(parent)
        self.cfg = config
        self._cancelled = False
        self._stop_requested = False
        self._start_record_proc = None

    # ------------------------------------------------------------------
    # 公共 API
    # ------------------------------------------------------------------

    def cancel(self):
        """请求取消当前采集。"""
        self._cancelled = True
        self.log.emit("[用户] 取消采集请求已发送")

    def request_stop(self):
        """请求停止录制 (infinite 模式手动停止)。"""
        self._stop_requested = True
        self.log.emit("[手动] 正在停止录制...")

    # ------------------------------------------------------------------
    # 线程主循环
    # ------------------------------------------------------------------

    def run(self):
        """QThread 入口。"""
        try:
            self._do_capture()
        except Exception as exc:
            self.error.emit(f"采集流程异常: {exc}")
            self.finished.emit(False, str(exc))
        finally:
            self._terminate_start_record()

    # ------------------------------------------------------------------
    # 采集步骤
    # ------------------------------------------------------------------

    def _do_capture(self):
        exe = self._exe("DCA1000EVM_CLI_Control.exe")
        json_cfg = self.cfg["json_config"]
        stop_mode = self.cfg.get("capture_stop_mode", "infinite")

        # ---- Step 1: reset_ar_device ----
        if self._cancelled:
            return
        self.step_changed.emit("开始采集")
        ok = self._run_exe(exe, ["reset_ar_device", json_cfg])
        if not ok:
            return
        self._sleep(3, "等待设备复位 (3s)")

        # ---- Step 2: fpga ----
        if self._cancelled:
            return
        ok = self._run_exe(exe, ["fpga", json_cfg])
        if not ok:
            return

        # ---- Step 3: record ----
        if self._cancelled:
            return
        ok = self._run_exe(exe, ["record", json_cfg])
        if not ok:
            return

        # ---- Step 4: start_record (常驻进程，不等待退出) ----
        if self._cancelled:
            return
        self.step_changed.emit("正在采集...")
        ok = self._run_start_record(exe, json_cfg)
        if not ok:
            return

        # ---- Step 5: UART 发送 chirp 配置 ----
        if self._cancelled:
            return
        self.step_changed.emit("发送 Chirp 配置...")
        uart_ok = send_chirp_config(
            com_port=self.cfg["com_port"],
            cfg_path=self.cfg["chirp_cfg"],
            baudrate=self.cfg.get("uart_baudrate", 115200),
            low_power=self.cfg.get("low_power", False),
            log_fn=lambda msg: self.log.emit(msg),
            error_fn=lambda msg: self.error.emit(msg),
        )
        if not uart_ok:
            self.finished.emit(False, "UART 配置发送失败")
            return

        # ---- Step 6: 等待录制 ----
        cancelled = False
        if stop_mode == "infinite":
            self.log.emit("正在录制中...")
            # infinite 模式: 循环等待直到用户点击停止或取消
            elapsed = 0
            while not self._stop_requested and not self._cancelled:
                self.step_changed.emit(
                    f"正在采集... {self._format_elapsed(elapsed)}"
                )
                self._interruptible_sleep(1.0)
                elapsed += 1
            cancelled = self._cancelled
        elif stop_mode == "duration":
            # 文档 7.3 节: DLL 的 duration 计时器从收到第一个 packet 开始，
            # 而非 start_record 调用时刻。加 1s 缓冲。
            duration_sec = self.cfg.get("duration_sec", 5)
            self.log.emit(f"[注意] DLL 计时从首个数据包开始，实际录制可能略短于设定值")
            self.log.emit("正在录制中...")
            self._countdown_sleep(duration_sec + 1)
            cancelled = self._cancelled

        # ---- Step 7: stop_record ----
        # 无论是否取消，都需要调用 stop_record 停止录制进程
        self.step_changed.emit("正在停止录制...")
        ok = self._run_stop_record(exe, json_cfg, stop_mode)
        if cancelled:
            self.finished.emit(True, "用户中断录制，数据已保存")
            return
        if not ok:
            return

        # ---- 完成 ----
        self.step_changed.emit("采集完成")
        self.finished.emit(True, "采集完成，数据已保存")

    # ------------------------------------------------------------------
    # 内部辅助
    # ------------------------------------------------------------------

    def _run_start_record(self, exe: str, json_cfg: str) -> bool:
        """异步启动 start_record (常驻进程，不等待退出)。

        DCA1000 文档 10.1: start_record 是非阻塞调用，但进程本身
        在录制期间保持运行。用 Popen 启动，读几秒输出确认启动成功。
        """
        cmd = [exe, "start_record", json_cfg]
        self.log.emit(f"[CMD] {' '.join(cmd)}")

        try:
            popen_kwargs = dict(
                cwd=str(_BIN_DIR),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            if _WIN:
                popen_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
            proc = subprocess.Popen(cmd, **popen_kwargs)
        except FileNotFoundError:
            self.error.emit(f"找不到可执行文件: {exe}")
            self.finished.emit(False, "找不到 exe")
            return False

        self._start_record_proc = proc

        q: queue.Queue[str | None] = queue.Queue()

        def _reader():
            for line in proc.stdout:
                q.put(line.rstrip("\n"))
            q.put(None)

        t = threading.Thread(target=_reader, daemon=True)
        t.start()

        ok = True
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                try:
                    line = q.get_nowait()
                    if line:
                        self.log.emit(line)
                        if "fail" in line.lower() or "error" in line.lower():
                            ok = False
                except queue.Empty:
                    pass
                if proc.returncode != 0 and ok:
                    ok = False
                    self.error.emit(
                        f"start_record 退出，退出码 {proc.returncode}"
                    )
                    self.finished.emit(False, "start_record 失败")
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
                    break
            except queue.Empty:
                continue

        if ok and _WIN:
            self._hide_record_windows()

        return ok

    def _terminate_start_record(self):
        """清理 start_record 进程引用。

        不强制终止进程，让 Record.exe 自己控制退出。
        如果进程仍在运行，只是清理引用，不等待。
        """
        self._start_record_proc = None

    if _WIN:
        def _find_record_windows(self) -> list[tuple[int, str]]:
            """查找 DCA1000EVM_CLI_Record.exe 的控制台窗口。

            窗口标题是 exe 的完整路径，使用项目的 bin 目录路径精确匹配。
            """
            results = []
            # 构建预期的窗口标题（exe 完整路径）
            expected_title = str(_BIN_DIR / "DCA1000EVM_CLI_Record.exe")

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
                    # 精确匹配完整路径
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
        """将秒数格式化为可读时间。

        < 60s:   "Ns"
        < 60min: "Nm Ns"
        >= 60min: "Nh Nm Ns"
        """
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
        return str(_BIN_DIR / name)

    def _run_stop_record(self, exe: str, json_cfg: str, stop_mode: str) -> bool:
        """执行 stop_record，duration 模式下容忍 'No record process is running'。

        文档 7.3 节: duration 模式下 DLL 会自动发送 stop_record，
        因此我们显式调用时进程可能已结束，这不算错误。
        """
        cmd = [exe, "stop_record", json_cfg]
        self.log.emit(f"[CMD] {' '.join(cmd)}")

        try:
            proc = subprocess.run(
                cmd,
                cwd=str(_BIN_DIR),
                capture_output=True,
                text=True,
                timeout=30,
                **({"creationflags": subprocess.CREATE_NO_WINDOW} if _WIN else {}),
            )
        except subprocess.TimeoutExpired:
            self.error.emit(f"stop_record 超时 (>30s)")
            self.finished.emit(False, "stop_record 超时")
            return False
        except FileNotFoundError:
            self.error.emit(f"找不到可执行文件: {exe}")
            self.finished.emit(False, "找不到 exe")
            return False

        if proc.stdout:
            self.log.emit(proc.stdout.strip())
        if proc.stderr:
            self.log.emit(f"[STDERR] {proc.stderr.strip()}")

        if proc.returncode != 0:
            stdout = (proc.stdout or "").lower()
            if stop_mode == "duration" and "no record process" in stdout:
                self.log.emit("[信息] DLL 已自动停止录制 (duration 模式)")
                return True
            self.error.emit(
                f"stop_record 返回非零退出码 ({proc.returncode})"
            )
            self.finished.emit(False, f"退出码 {proc.returncode}")
            return False

        return True

    def _run_exe(self, exe: str, args: list[str], timeout: int = 30) -> bool:
        """同步执行一条 CLI 命令。

        cwd 固定设为 src/bin/，确保 .exe 能正确加载同目录下的 DLL 依赖。
        """
        cmd = [exe] + args
        self.log.emit(f"[CMD] {' '.join(cmd)}")

        try:
            proc = subprocess.run(
                cmd,
                cwd=str(_BIN_DIR),
                capture_output=True,
                text=True,
                timeout=timeout,
                **({"creationflags": subprocess.CREATE_NO_WINDOW} if _WIN else {}),
            )
        except subprocess.TimeoutExpired:
            self.error.emit(f"命令超时 (>{timeout}s): {' '.join(cmd)}")
            self.finished.emit(False, "命令超时")
            return False
        except FileNotFoundError:
            self.error.emit(f"找不到可执行文件: {exe}")
            self.finished.emit(False, "找不到 exe")
            return False

        if proc.stdout:
            self.log.emit(proc.stdout.strip())
        if proc.stderr:
            self.log.emit(f"[STDERR] {proc.stderr.strip()}")

        if proc.returncode != 0:
            self.error.emit(
                f"命令返回非零退出码 ({proc.returncode}): {' '.join(cmd)}"
            )
            self.finished.emit(False, f"退出码 {proc.returncode}")
            return False

        return True

    def _sleep(self, seconds: float, reason: str = ""):
        """带取消检查的分段睡眠。"""
        if reason:
            self.log.emit(f"[等待] {reason}")
        interval = 0.1
        elapsed = 0.0
        while elapsed < seconds:
            if self._cancelled:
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
                f"正在采集... 剩余 {self._format_hms(remaining)}"
            )
            self._interruptible_sleep(1.0)
