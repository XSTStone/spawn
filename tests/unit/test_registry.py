"""Comprehensive tests for ServiceRegistry.

Tests cover:
- Basic register/get/unregister
- Error cases (duplicate, not found)
- Status filtering
- Hook callbacks
- Thread safety
"""

import threading
import time

import pytest

from spawn.services.registry import ServiceRegistryImpl
from spawn.services.protocols import (
    ServiceAlreadyExistsError,
    ServiceInfo,
    ServiceNotFoundError,
)


class TestServiceRegistryBasic:
    """Basic registry operations tests."""

    @pytest.fixture
    def registry(self):
        return ServiceRegistryImpl()

    def test_register_and_get(self, registry):
        """Can register a service and retrieve it."""
        registry.register(
            service_id="test-service",
            port=50001,
            pid=12345,
            metadata={"version": "1.0"},
        )
        info = registry.get("test-service")
        assert info is not None
        assert info.service_id == "test-service"
        assert info.port == 50001
        assert info.pid == 12345
        assert info.metadata == {"version": "1.0"}

    def test_get_returns_none_for_unknown(self, registry):
        """get() returns None for unknown service_id."""
        assert registry.get("unknown") is None

    def test_unregister_removes_service(self, registry):
        """unregister() removes the service."""
        registry.register(
            service_id="test-service",
            port=50001,
            pid=12345,
            metadata={},
        )
        registry.unregister("test-service")
        assert registry.get("test-service") is None

    def test_list_all_returns_all_services(self, registry):
        """list_all() returns all registered services."""
        registry.register("s1", 50001, 100, {})
        registry.register("s2", 50002, 101, {})
        registry.register("s3", 50003, 102, {})
        services = registry.list_all()
        assert len(services) == 3
        service_ids = {s.service_id for s in services}
        assert service_ids == {"s1", "s2", "s3"}


class TestServiceRegistryErrors:
    """Error handling tests."""

    @pytest.fixture
    def registry(self):
        return ServiceRegistryImpl()

    def test_register_duplicate_raises(self, registry):
        """Registering the same service_id twice raises ServiceAlreadyExistsError."""
        registry.register("test-service", 50001, 100, {})
        with pytest.raises(ServiceAlreadyExistsError) as exc_info:
            registry.register("test-service", 50002, 101, {})
        assert "test-service" in str(exc_info.value)

    def test_unregister_unknown_raises(self, registry):
        """Unregistering an unknown service raises ServiceNotFoundError."""
        with pytest.raises(ServiceNotFoundError) as exc_info:
            registry.unregister("unknown")
        assert "unknown" in str(exc_info.value)

    def test_update_status_unknown_raises(self, registry):
        """Updating status of unknown service raises ServiceNotFoundError."""
        with pytest.raises(ServiceNotFoundError):
            registry.update_status("unknown", "running")

    def test_update_pid_unknown_raises(self, registry):
        """Updating PID of unknown service raises ServiceNotFoundError."""
        with pytest.raises(ServiceNotFoundError):
            registry.update_pid("unknown", 99999)


class TestServiceRegistryStatus:
    """Status management tests."""

    @pytest.fixture
    def registry(self):
        return ServiceRegistryImpl()

    def test_initial_status_is_starting(self, registry):
        """Newly registered services have status 'starting'."""
        registry.register("s1", 50001, 100, {})
        info = registry.get("s1")
        assert info.status == "starting"

    def test_update_status_changes_status(self, registry):
        """update_status() changes the service status."""
        registry.register("s1", 50001, 100, {})
        registry.update_status("s1", "running")
        info = registry.get("s1")
        assert info.status == "running"

    def test_update_pid_changes_pid(self, registry):
        """update_pid() changes the service PID."""
        registry.register("s1", 50001, 100, {})
        registry.update_pid("s1", 200)
        info = registry.get("s1")
        assert info.pid == 200

    def test_list_by_status_filters(self, registry):
        """list_by_status() returns only services with matching status."""
        registry.register("s1", 50001, 100, {})
        registry.register("s2", 50002, 101, {})
        registry.register("s3", 50003, 102, {})
        registry.update_status("s1", "running")
        registry.update_status("s3", "running")
        running = registry.list_by_status("running")
        assert len(running) == 2
        service_ids = {s.service_id for s in running}
        assert service_ids == {"s1", "s3"}


class TestServiceRegistryHooks:
    """Hook callback tests."""

    def test_status_hook_called_on_register(self):
        """status_hook is called when service is registered."""
        calls = []
        registry = ServiceRegistryImpl(
            status_hook=lambda sid, s: calls.append((sid, s))
        )
        registry.register("s1", 50001, 100, {})
        assert calls == [("s1", "starting")]

    def test_status_hook_called_on_update_status(self):
        """status_hook is called when status is updated."""
        calls = []
        registry = ServiceRegistryImpl(
            status_hook=lambda sid, s: calls.append((sid, s))
        )
        registry.register("s1", 50001, 100, {})
        registry.update_status("s1", "running")
        assert calls == [("s1", "starting"), ("s1", "running")]


class TestServiceRegistryConcurrency:
    """Thread safety tests."""

    def test_concurrent_register(self):
        """Multiple threads can register services concurrently."""
        registry = ServiceRegistryImpl()
        errors = []

        def register(i):
            try:
                registry.register(f"s{i}", 50000 + i, 100 + i, {})
            except ServiceAlreadyExistsError:
                pass
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=register, args=(i,)) for i in range(50)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0
        assert registry.get_count() == 50

    def test_concurrent_read_write(self):
        """Reads and writes can happen concurrently."""
        registry = ServiceRegistryImpl()
        for i in range(10):
            registry.register(f"s{i}", 50000 + i, 100 + i, {})

        results = []
        errors = []

        def read():
            for _ in range(100):
                try:
                    services = registry.list_all()
                    results.append(len(services))
                except Exception as e:
                    errors.append(e)

        def write():
            for i in range(10, 20):
                try:
                    registry.register(f"s{i}", 50000 + i, 100 + i, {})
                    time.sleep(0.001)
                except ServiceAlreadyExistsError:
                    pass
                except Exception as e:
                    errors.append(e)

        threads = [
            threading.Thread(target=read),
            threading.Thread(target=write),
            threading.Thread(target=read),
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0
        assert all(r >= 10 for r in results)


class TestServiceRegistryClear:
    """Clear functionality tests."""

    def test_clear_removes_all_services(self):
        """clear() removes all registered services."""
        registry = ServiceRegistryImpl()
        registry.register("s1", 50001, 100, {})
        registry.register("s2", 50002, 101, {})
        assert registry.get_count() == 2
        registry.clear()
        assert registry.get_count() == 0
        assert registry.list_all() == []


class TestServiceRegistryMetadata:
    """Metadata handling tests."""

    @pytest.fixture
    def registry(self):
        return ServiceRegistryImpl()

    def test_metadata_is_copied(self, registry):
        """Metadata is copied, not stored by reference."""
        original = {"key": "value"}
        registry.register("s1", 50001, 100, original)
        original["key"] = "modified"
        info = registry.get("s1")
        assert info.metadata["key"] == "value"

    def test_metadata_can_be_empty(self, registry):
        """Metadata can be an empty dict."""
        registry.register("s1", 50001, 100, {})
        info = registry.get("s1")
        assert info.metadata == {}
