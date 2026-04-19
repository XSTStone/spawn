"""Integration tests for the port-process-registry flow.

These tests verify that PortManager, ProcessManager, and ServiceRegistry
work correctly together as a system.
"""

import tempfile
import time

import pytest

from spawn.services.port_manager import PortManager
from spawn.services.process_manager import ProcessManager
from spawn.services.registry import ServiceRegistryImpl


class TestPortProcessRegistryIntegration:
    """Integration tests for the core infrastructure stack."""

    def test_full_lifecycle_port_allocate_process_start_registry(self):
        """Full lifecycle: port allocation -> process start -> registry."""
        port_mgr = PortManager(min_port=50000, max_port=50100)
        proc_mgr = ProcessManager(stop_timeout=1.0)
        registry = ServiceRegistryImpl()

        with tempfile.TemporaryDirectory() as tmpdir:
            port = port_mgr.allocate()

            pid = proc_mgr.start(
                port=port,
                command=["sleep", "10"],
                cwd=tmpdir,
            )

            registry.register(
                service_id="test-service",
                port=port,
                pid=pid,
                metadata={"start_time": time.time()},
            )

            assert port_mgr.is_allocated(port)
            assert proc_mgr.is_running(pid)
            info = registry.get("test-service")
            assert info is not None
            assert info.port == port
            assert info.pid == pid
            assert info.status == "starting"

            proc_mgr.stop(pid)
            registry.unregister("test-service")
            port_mgr.release(port)

            assert not port_mgr.is_allocated(port)
            assert not proc_mgr.is_running(pid)
            assert registry.get("test-service") is None

    def test_multiple_services_independent_lifecycle(self):
        """Multiple services can run independently."""
        port_mgr = PortManager(min_port=50000, max_port=50100)
        proc_mgr = ProcessManager(stop_timeout=1.0)
        registry = ServiceRegistryImpl()

        with tempfile.TemporaryDirectory() as tmpdir:
            services = []
            for i in range(3):
                port = port_mgr.allocate()
                pid = proc_mgr.start(
                    port=port,
                    command=["sleep", "20"],
                    cwd=tmpdir,
                )
                registry.register(
                    service_id=f"service-{i}",
                    port=port,
                    pid=pid,
                    metadata={},
                )
                services.append((port, pid, f"service-{i}"))

            assert port_mgr.get_allocated_count() == 3
            assert len(registry.list_all()) == 3

            for port, pid, service_id in services:
                assert port_mgr.is_allocated(port)
                assert proc_mgr.is_running(pid)
                info = registry.get(service_id)
                assert info.port == port
                assert info.pid == pid

            port1, pid1, sid1 = services[0]
            proc_mgr.stop(pid1)
            registry.unregister(sid1)
            port_mgr.release(port1)

            assert not port_mgr.is_allocated(port1)
            assert not proc_mgr.is_running(pid1)
            assert registry.get(sid1) is None

            assert port_mgr.get_allocated_count() == 2
            assert len(registry.list_all()) == 2

            proc_mgr.stop_all()
            for port, pid, service_id in services[1:]:
                port_mgr.release(port)

    def test_process_crash_removes_from_tracking(self):
        """When a process crashes, it is removed from process tracking."""
        port_mgr = PortManager(min_port=50000, max_port=50100)
        proc_mgr = ProcessManager(stop_timeout=1.0)
        registry = ServiceRegistryImpl()

        with tempfile.TemporaryDirectory() as tmpdir:
            port = port_mgr.allocate()
            pid = proc_mgr.start(
                port=port,
                command=["python3", "-c", "import time; time.sleep(0.2)"],
                cwd=tmpdir,
            )
            registry.register("service-1", port, pid, {})

            time.sleep(0.5)

            # Process has stopped and been cleaned up from tracking
            assert not proc_mgr.is_running(pid)

            # Cannot get status of a process that has been cleaned up
            from spawn.services.protocols import ProcessNotFoundError
            with pytest.raises(ProcessNotFoundError):
                proc_mgr.get_status(pid)

            proc_mgr.stop_all()
            port_mgr.release(port)
            registry.unregister("service-1")

    def test_port_exhaustion_prevents_new_services(self):
        """When ports are exhausted, new services cannot start."""
        port_mgr = PortManager(min_port=50000, max_port=50002)
        proc_mgr = ProcessManager(stop_timeout=1.0)
        registry = ServiceRegistryImpl()

        with tempfile.TemporaryDirectory() as tmpdir:
            p1 = port_mgr.allocate()
            pid1 = proc_mgr.start(port=p1, command=["sleep", "30"], cwd=tmpdir)
            registry.register("s1", p1, pid1, {})

            p2 = port_mgr.allocate()
            pid2 = proc_mgr.start(port=p2, command=["sleep", "30"], cwd=tmpdir)
            registry.register("s2", p2, pid2, {})

            from spawn.services.protocols import PortExhaustedError
            with pytest.raises(PortExhaustedError):
                port_mgr.allocate()

            proc_mgr.stop_all()
            port_mgr.release(p1)
            port_mgr.release(p2)
            registry.clear()

    def test_registry_status_propagates_through_hooks(self):
        """Registry status hooks track service state changes."""
        status_log = []

        def status_hook(service_id: str, status: str):
            status_log.append((service_id, status))

        port_mgr = PortManager(min_port=50000, max_port=50100)
        proc_mgr = ProcessManager(stop_timeout=1.0)
        registry = ServiceRegistryImpl(status_hook=status_hook)

        with tempfile.TemporaryDirectory() as tmpdir:
            port = port_mgr.allocate()
            pid = proc_mgr.start(port=port, command=["sleep", "5"], cwd=tmpdir)
            registry.register("svc", port, pid, {})

            assert status_log == [("svc", "starting")]

            registry.update_status("svc", "running")
            assert status_log == [("svc", "starting"), ("svc", "running")]

            proc_mgr.stop(pid)
            registry.unregister("svc")
            port_mgr.release(port)

            assert status_log[-1] == ("svc", "running")


class TestPortProcessRegistryErrorPropagation:
    """Error propagation tests across module boundaries."""

    def test_unregister_after_process_stop(self):
        """Can unregister a service after its process has stopped."""
        port_mgr = PortManager(min_port=50000, max_port=50100)
        proc_mgr = ProcessManager(stop_timeout=1.0)
        registry = ServiceRegistryImpl()

        with tempfile.TemporaryDirectory() as tmpdir:
            port = port_mgr.allocate()
            pid = proc_mgr.start(
                port=port,
                command=["python3", "-c", "import time; time.sleep(0.1)"],
                cwd=tmpdir,
            )
            registry.register("svc", port, pid, {})

            time.sleep(0.3)

            registry.unregister("svc")
            port_mgr.release(port)

            assert registry.get("svc") is None
            assert not port_mgr.is_allocated(port)
