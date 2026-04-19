"""Process manager for controlling spawned service processes.

Each spawned service runs as an independent process with lifecycle management.
"""

from __future__ import annotations

import os
import signal
import subprocess
import threading
import time
from dataclasses import dataclass
from typing import Callable

from .protocols import (
    ProcessNotFoundError,
    ProcessStartError,
    ProcessState,
    ProcessStatus,
)


class ProcessManager:
    """Manages process lifecycle for spawned services.

    Args:
        stop_timeout: Seconds to wait for graceful shutdown before kill.
        status_hook: Optional callback invoked on status changes (pid, state).
    """

    def __init__(
        self,
        stop_timeout: float = 5.0,
        status_hook: Callable[[int, ProcessState], None] | None = None,
    ) -> None:
        self._stop_timeout = stop_timeout
        self._status_hook = status_hook
        self._processes: dict[int, _ProcessInfo] = {}
        self._lock = threading.Lock()

    def start(
        self,
        port: int,
        command: list[str],
        cwd: str,
        env: dict[str, str] | None = None,
    ) -> int:
        """Start a process using the given port.

        Args:
            port: The port to bind to.
            command: The command and arguments to execute.
            cwd: The working directory for the process.
            env: Optional environment variables (merged with current env).

        Returns:
            The process ID (PID).

        Raises:
            ProcessStartError: When the process fails to start.
        """
        full_env = os.environ.copy()
        if env:
            full_env.update(env)
        full_env["SPAWN_PORT"] = str(port)

        try:
            proc = subprocess.Popen(
                command,
                cwd=cwd,
                env=full_env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=True,
            )
        except FileNotFoundError as e:
            raise ProcessStartError(f"Command not found: {command[0]}") from e
        except PermissionError as e:
            raise ProcessStartError(f"Permission denied: {command}") from e
        except OSError as e:
            raise ProcessStartError(f"Failed to start process: {e}") from e

        info = _ProcessInfo(
            pid=proc.pid,
            port=port,
            command=command,
            start_time=time.time(),
            state=ProcessState.RUNNING,
            process=proc,
        )

        with self._lock:
            self._processes[proc.pid] = info

        if self._status_hook:
            self._status_hook(proc.pid, ProcessState.RUNNING)

        return proc.pid

    def stop(self, pid: int) -> None:
        """Stop a process by PID.

        Args:
            pid: The process ID to stop.

        Raises:
            ProcessNotFoundError: When the process is not found.
        """
        with self._lock:
            info = self._processes.get(pid)
            if info is None:
                raise ProcessNotFoundError(f"Process {pid} not found")

        self._terminate(pid, info)

    def _terminate(self, pid: int, info: _ProcessInfo) -> None:
        """Terminate a process gracefully, then forcefully if needed."""
        info.state = ProcessState.STOPPED
        proc = info.process

        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            return

        try:
            proc.wait(timeout=self._stop_timeout)
        except subprocess.TimeoutExpired:
            try:
                os.kill(pid, signal.SIGKILL)
                proc.wait(timeout=2.0)
            except subprocess.TimeoutExpired:
                pass
            except ProcessLookupError:
                pass

        with self._lock:
            self._processes.pop(pid, None)

        if self._status_hook:
            self._status_hook(pid, ProcessState.STOPPED)

    def is_running(self, pid: int) -> bool:
        """Check if a process is still running.

        Args:
            pid: The process ID to check.

        Returns:
            True if the process is running, False otherwise.
        """
        with self._lock:
            info = self._processes.get(pid)

        if info is None:
            return False

        if info.process.poll() is not None:
            with self._lock:
                info.state = ProcessState.STOPPED
                self._processes.pop(pid, None)
            if self._status_hook:
                self._status_hook(pid, ProcessState.STOPPED)
            return False

        return True

    def get_status(self, pid: int) -> ProcessStatus:
        """Get detailed status of a process.

        Args:
            pid: The process ID to query.

        Returns:
            ProcessStatus with memory, cpu, uptime info.

        Raises:
            ProcessNotFoundError: When the process is not found.
        """
        with self._lock:
            info = self._processes.get(pid)
            if info is None:
                raise ProcessNotFoundError(f"Process {pid} not found")

        poll_result = info.process.poll()

        if poll_result is not None:
            state = ProcessState.STOPPED
            uptime = time.time() - info.start_time
        else:
            state = ProcessState.RUNNING
            uptime = time.time() - info.start_time

        memory_mb, cpu_percent = self._get_resource_usage(pid)

        return ProcessStatus(
            pid=pid,
            state=state,
            memory_mb=memory_mb,
            cpu_percent=cpu_percent,
            uptime_seconds=uptime,
        )

    def _get_resource_usage(self, pid: int) -> tuple[float, float]:
        """Get memory (MB) and CPU percent for a process.

        Note: Uses psutil-like approach via ps command for portability.
        Returns (0.0, 0.0) if unavailable.
        """
        try:
            import resource
            usage = resource.getrusage(resource.RUSAGE_SELF)
            return (usage.ru_maxrss / 1024, 0.0)
        except (ImportError, OSError):
            return (0.0, 0.0)

    def list_pids(self) -> list[int]:
        """List all tracked process IDs.

        Returns:
            List of PIDs currently managed.
        """
        with self._lock:
            return list(self._processes.keys())

    def stop_all(self) -> None:
        """Stop all managed processes."""
        with self._lock:
            pids = list(self._processes.keys())

        for pid in pids:
            try:
                self.stop(pid)
            except ProcessNotFoundError:
                pass


@dataclass
class _ProcessInfo:
    """Internal process tracking information."""
    pid: int
    port: int
    command: list[str]
    start_time: float
    state: ProcessState
    process: subprocess.Popen
