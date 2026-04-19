"""Comprehensive tests for ProcessManager.

Tests cover:
- Basic start/stop/is_running
- Error cases (not found, start failures)
- Status retrieval
- Multiple processes
- Graceful shutdown
- Hook callbacks
"""

import os
import signal
import subprocess
import tempfile
import threading
import time
from unittest.mock import MagicMock, patch

import pytest

from spawn.services.process_manager import ProcessManager
from spawn.services.protocols import (
    ProcessNotFoundError,
    ProcessStartError,
    ProcessState,
)


class TestProcessManagerBasic:
    """Basic process lifecycle tests."""

    @pytest.fixture
    def pm(self):
        """Create a ProcessManager instance."""
        return ProcessManager(stop_timeout=1.0)

    def test_start_returns_pid(self, pm):
        """start() returns a positive PID."""
        with tempfile.TemporaryDirectory() as tmpdir:
            pid = pm.start(
                port=50001,
                command=["sleep", "10"],
                cwd=tmpdir,
            )
            assert isinstance(pid, int)
            assert pid > 0
            pm.stop(pid)

    def test_start_and_is_running(self, pm):
        """A started process reports as running."""
        with tempfile.TemporaryDirectory() as tmpdir:
            pid = pm.start(
                port=50001,
                command=["sleep", "10"],
                cwd=tmpdir,
            )
            try:
                assert pm.is_running(pid)
            finally:
                pm.stop(pid)
            assert not pm.is_running(pid)

    def test_stop_terminates_process(self, pm):
        """stop() terminates the process."""
        with tempfile.TemporaryDirectory() as tmpdir:
            pid = pm.start(
                port=50001,
                command=["sleep", "10"],
                cwd=tmpdir,
            )
            pm.stop(pid)
            assert not pm.is_running(pid)

    def test_stop_raises_for_unknown_pid(self, pm):
        """stop() raises ProcessNotFoundError for unknown PID."""
        with pytest.raises(ProcessNotFoundError):
            pm.stop(99999)

    def test_is_running_false_for_unknown_pid(self, pm):
        """is_running() returns False for unknown PID."""
        assert not pm.is_running(99999)


class TestProcessManagerStatus:
    """Process status retrieval tests."""

    @pytest.fixture
    def pm(self):
        return ProcessManager(stop_timeout=1.0)

    def test_get_status_returns_process_status(self, pm):
        """get_status() returns a ProcessStatus object."""
        with tempfile.TemporaryDirectory() as tmpdir:
            pid = pm.start(
                port=50001,
                command=["sleep", "10"],
                cwd=tmpdir,
            )
            try:
                status = pm.get_status(pid)
                assert status.pid == pid
                assert status.state == ProcessState.RUNNING
                assert status.uptime_seconds >= 0
            finally:
                pm.stop(pid)

    def test_get_status_raises_for_unknown_pid(self, pm):
        """get_status() raises ProcessNotFoundError for unknown PID."""
        with pytest.raises(ProcessNotFoundError):
            pm.get_status(99999)

    def test_status_shows_stopped_after_termination(self, pm):
        """Status shows STOPPED after process exits."""
        with tempfile.TemporaryDirectory() as tmpdir:
            pid = pm.start(
                port=50001,
                command=["python3", "-c", "import time; time.sleep(0.1)"],
                cwd=tmpdir,
            )
            time.sleep(0.5)
            status = pm.get_status(pid)
            assert status.state == ProcessState.STOPPED


class TestProcessManagerMultiple:
    """Multiple process management tests."""

    @pytest.fixture
    def pm(self):
        return ProcessManager(stop_timeout=1.0)

    def test_manage_multiple_processes(self, pm):
        """Can manage multiple processes simultaneously."""
        with tempfile.TemporaryDirectory() as tmpdir:
            pid1 = pm.start(port=50001, command=["sleep", "20"], cwd=tmpdir)
            pid2 = pm.start(port=50002, command=["sleep", "20"], cwd=tmpdir)
            pid3 = pm.start(port=50003, command=["sleep", "20"], cwd=tmpdir)

            try:
                assert pm.is_running(pid1)
                assert pm.is_running(pid2)
                assert pm.is_running(pid3)
                assert len(pm.list_pids()) == 3
            finally:
                pm.stop(pid1)
                pm.stop(pid2)
                pm.stop(pid3)

            assert not pm.is_running(pid1)
            assert not pm.is_running(pid2)
            assert not pm.is_running(pid3)

    def test_stop_one_does_not_affect_others(self, pm):
        """Stopping one process doesn't affect others."""
        with tempfile.TemporaryDirectory() as tmpdir:
            pid1 = pm.start(port=50001, command=["sleep", "20"], cwd=tmpdir)
            pid2 = pm.start(port=50002, command=["sleep", "20"], cwd=tmpdir)

            try:
                pm.stop(pid1)
                assert not pm.is_running(pid1)
                assert pm.is_running(pid2)
            finally:
                pm.stop(pid2)


class TestProcessManagerErrors:
    """Error handling tests."""

    @pytest.fixture
    def pm(self):
        return ProcessManager(stop_timeout=1.0)

    def test_start_with_nonexistent_command(self, pm):
        """Starting with nonexistent command raises ProcessStartError."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with pytest.raises(ProcessStartError) as exc_info:
                pm.start(
                    port=50001,
                    command=["nonexistent_command_xyz"],
                    cwd=tmpdir,
                )
            assert "not found" in str(exc_info.value)

    def test_start_with_invalid_directory(self, pm):
        """Starting with invalid directory raises ProcessStartError."""
        with pytest.raises(ProcessStartError):
            pm.start(
                port=50001,
                command=["echo", "hello"],
                cwd="/nonexistent/directory/xyz",
            )


class TestProcessManagerHooks:
    """Hook callback tests."""

    def test_status_hook_called_on_start(self):
        """status_hook is called when process starts."""
        calls = []
        pm = ProcessManager(
            stop_timeout=1.0,
            status_hook=lambda pid, state: calls.append((pid, state)),
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            pid = pm.start(
                port=50001,
                command=["sleep", "10"],
                cwd=tmpdir,
            )
            try:
                assert len(calls) == 1
                assert calls[0][0] == pid
                assert calls[0][1] == ProcessState.RUNNING
            finally:
                pm.stop(pid)

    def test_status_hook_called_on_stop(self):
        """status_hook is called when process stops."""
        calls = []
        pm = ProcessManager(
            stop_timeout=1.0,
            status_hook=lambda pid, state: calls.append((pid, state)),
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            pid = pm.start(
                port=50001,
                command=["sleep", "10"],
                cwd=tmpdir,
            )
            pm.stop(pid)
            assert len(calls) == 2
            assert calls[1][0] == pid
            assert calls[1][1] == ProcessState.STOPPED


class TestProcessManagerStopAll:
    """Stop all functionality tests."""

    @pytest.fixture
    def pm(self):
        return ProcessManager(stop_timeout=1.0)

    def test_stop_all_terminates_everything(self, pm):
        """stop_all() terminates all managed processes."""
        with tempfile.TemporaryDirectory() as tmpdir:
            pid1 = pm.start(port=50001, command=["sleep", "20"], cwd=tmpdir)
            pid2 = pm.start(port=50002, command=["sleep", "20"], cwd=tmpdir)

            pm.stop_all()

            assert not pm.is_running(pid1)
            assert not pm.is_running(pid2)
            assert len(pm.list_pids()) == 0


class TestProcessManagerConcurrency:
    """Concurrency tests."""

    def test_concurrent_stop_same_pid(self):
        """Multiple threads stopping the same PID is safe."""
        pm = ProcessManager(stop_timeout=0.1)
        with tempfile.TemporaryDirectory() as tmpdir:
            pid = pm.start(
                port=50001,
                command=["sleep", "20"],
                cwd=tmpdir,
            )

            errors = []

            def stop():
                try:
                    pm.stop(pid)
                except ProcessNotFoundError:
                    pass
                except Exception as e:
                    errors.append(e)

            threads = [threading.Thread(target=stop) for _ in range(5)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()

            assert len(errors) == 0
            assert not pm.is_running(pid)

    def test_concurrent_is_running(self):
        """is_running() is safe to call from multiple threads."""
        pm = ProcessManager(stop_timeout=0.1)
        with tempfile.TemporaryDirectory() as tmpdir:
            pid = pm.start(
                port=50001,
                command=["sleep", "20"],
                cwd=tmpdir,
            )

            results = []

            def check():
                for _ in range(100):
                    results.append(pm.is_running(pid))

            threads = [threading.Thread(target=check) for _ in range(10)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()

            pm.stop(pid)
            assert all(r for r in results)
