"""Comprehensive tests for PortManager.

Tests cover:
- Basic allocation and release
- Range boundaries
- Error cases (exhaustion, invalid release)
- Edge cases (0, empty range, boundary values)
- Thread safety
- Hook callbacks
"""

import pytest
import threading
import time
from collections import Counter

from spawn.services.port_manager import PortManager
from spawn.services.protocols import PortExhaustedError


class TestPortManagerBasic:
    """Basic allocation and release functionality."""

    def test_allocate_returns_port_in_range(self):
        """Allocated port is within the configured range."""
        pm = PortManager(min_port=50000, max_port=50010)
        port = pm.allocate()
        assert 50000 <= port < 50010

    def test_allocate_returns_different_ports(self):
        """Multiple allocations return different ports."""
        pm = PortManager(min_port=50000, max_port=50020)
        ports = [pm.allocate() for _ in range(5)]
        assert len(set(ports)) == 5

    def test_allocate_updates_allocated_count(self):
        """Allocation increases the allocated count."""
        pm = PortManager(min_port=50000, max_port=50010)
        assert pm.get_allocated_count() == 0
        pm.allocate()
        assert pm.get_allocated_count() == 1
        pm.allocate()
        assert pm.get_allocated_count() == 2

    def test_release_returns_port_to_pool(self):
        """Released port becomes available again."""
        pm = PortManager(min_port=50000, max_port=50010)
        port = pm.allocate()
        assert pm.is_allocated(port)
        pm.release(port)
        assert not pm.is_allocated(port)

    def test_released_port_can_be_reallocated(self):
        """A released port can be allocated again."""
        pm = PortManager(min_port=50000, max_port=50010)
        port1 = pm.allocate()
        pm.release(port1)
        port2 = pm.allocate()
        assert port1 == port2

    def test_allocate_decrements_available_count(self):
        """Allocation decrements available count."""
        pm = PortManager(min_port=50000, max_port=50010)
        assert pm.get_available_count() == 10
        pm.allocate()
        assert pm.get_available_count() == 9


class TestPortManagerBoundaries:
    """Boundary value tests."""

    def test_allocate_minimum_port(self):
        """Can allocate the minimum port."""
        pm = PortManager(min_port=1, max_port=100)
        port = pm.allocate()
        assert port == 1

    def test_allocate_maximum_minus_one(self):
        """Can allocate max_port - 1 (the last valid port)."""
        pm = PortManager(min_port=1, max_port=65535)
        # Allocate all but one (65533 ports), leaving one remaining
        for _ in range(65533):
            pm.allocate()
        port = pm.allocate()
        assert port == 65534

    def test_single_port_pool(self):
        """A pool with only one port works correctly."""
        pm = PortManager(min_port=50000, max_port=50001)
        port1 = pm.allocate()
        assert port1 == 50000
        with pytest.raises(PortExhaustedError):
            pm.allocate()
        pm.release(port1)
        port2 = pm.allocate()
        assert port2 == 50000


class TestPortManagerErrors:
    """Error condition tests."""

    def test_allocate_raises_when_exhausted(self):
        """Allocation raises PortExhaustedError when pool is empty."""
        pm = PortManager(min_port=50000, max_port=50002)
        pm.allocate()
        pm.allocate()
        with pytest.raises(PortExhaustedError):
            pm.allocate()

    def test_allocate_error_message_contains_range(self):
        """Error message includes the port range."""
        pm = PortManager(min_port=50000, max_port=50001)
        pm.allocate()
        with pytest.raises(PortExhaustedError) as exc_info:
            pm.allocate()
        assert "50000" in str(exc_info.value)
        assert "50001" in str(exc_info.value)

    def test_release_raises_for_unallocated_port(self):
        """Releasing an unallocated port raises ValueError."""
        pm = PortManager(min_port=50000, max_port=50010)
        with pytest.raises(ValueError):
            pm.release(50000)

    def test_release_raises_for_already_released_port(self):
        """Releasing an already released port raises ValueError."""
        pm = PortManager(min_port=50000, max_port=50010)
        port = pm.allocate()
        pm.release(port)
        with pytest.raises(ValueError):
            pm.release(port)

    def test_invalid_port_range_raises(self):
        """Invalid port range raises ValueError."""
        with pytest.raises(ValueError):
            PortManager(min_port=0, max_port=100)
        with pytest.raises(ValueError):
            PortManager(min_port=1, max_port=65536)
        with pytest.raises(ValueError):
            PortManager(min_port=100, max_port=50)


class TestPortManagerEdgeCases:
    """Edge case tests."""

    def test_zero_size_pool_raises_on_construction(self):
        """Zero-size pool raises ValueError during construction."""
        with pytest.raises(ValueError):
            PortManager(min_port=50000, max_port=50000)

    def test_is_allocated_false_for_unallocated(self):
        """is_allocated returns False for unallocated ports."""
        pm = PortManager(min_port=50000, max_port=50010)
        assert not pm.is_allocated(50000)
        assert not pm.is_allocated(50005)

    def test_is_allocated_true_for_allocated(self):
        """is_allocated returns True for allocated ports."""
        pm = PortManager(min_port=50000, max_port=50010)
        port = pm.allocate()
        assert pm.is_allocated(port)

    def test_allocation_hook_called_on_allocate(self):
        """allocation_hook is called with (port, True) on allocation."""
        calls = []
        pm = PortManager(
            min_port=50000, max_port=50010,
            allocation_hook=lambda p, b: calls.append((p, b))
        )
        port = pm.allocate()
        assert calls == [(port, True)]

    def test_allocation_hook_called_on_release(self):
        """allocation_hook is called with (port, False) on release."""
        calls = []
        pm = PortManager(
            min_port=50000, max_port=50010,
            allocation_hook=lambda p, b: calls.append((p, b))
        )
        port = pm.allocate()
        pm.release(port)
        assert calls == [(port, True), (port, False)]


class TestPortManagerThreadSafety:
    """Thread safety tests."""

    def test_concurrent_allocation(self):
        """Multiple threads can allocate ports concurrently without collision."""
        pm = PortManager(min_port=50000, max_port=50100)
        ports = []
        lock = threading.Lock()

        def allocate():
            for _ in range(10):
                port = pm.allocate()
                with lock:
                    ports.append(port)

        threads = [threading.Thread(target=allocate) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(ports) == 50
        assert len(set(ports)) == 50  # No duplicates

    def test_concurrent_allocate_and_release(self):
        """Threads can allocate and release concurrently."""
        pm = PortManager(min_port=50000, max_port=50050)
        counter = Counter()
        lock = threading.Lock()

        def allocate_and_release():
            for _ in range(20):
                port = pm.allocate()
                with lock:
                    counter["alloc"] += 1
                time.sleep(0.001)
                pm.release(port)
                with lock:
                    counter["release"] += 1

        threads = [threading.Thread(target=allocate_and_release) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert counter["alloc"] == 100
        assert counter["release"] == 100
        assert pm.get_allocated_count() == 0

    def test_concurrent_is_allocated(self):
        """is_allocated is safe to call from multiple threads."""
        pm = PortManager(min_port=50000, max_port=50020)
        port = pm.allocate()

        def check():
            for _ in range(1000):
                assert pm.is_allocated(port)

        threads = [threading.Thread(target=check) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()


class TestPortManagerProperties:
    """Property access tests."""

    def test_min_port_property(self):
        """min_port property returns configured minimum."""
        pm = PortManager(min_port=60000, max_port=60100)
        assert pm.min_port == 60000

    def test_max_port_property(self):
        """max_port property returns configured maximum."""
        pm = PortManager(min_port=60000, max_port=60100)
        assert pm.max_port == 60100

    def test_default_port_range(self):
        """Default range is 50000-60000."""
        pm = PortManager()
        assert pm.min_port == 50000
        assert pm.max_port == 60000
