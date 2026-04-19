"""Port manager with pool-based allocation.

Allocates ports from a configurable range (default 50000-60000).
Thread-safe implementation using a set for O(1) lookup.
"""

from __future__ import annotations

import threading
from typing import Callable

from .protocols import PortExhaustedError


class PortManager:
    """Manages port allocation from a configurable pool.

    Args:
        min_port: Minimum port number (inclusive). Defaults to 50000.
        max_port: Maximum port number (exclusive). Defaults to 60000.
        allocation_hook: Optional callback invoked on each allocation.
                        Receives (port, allocated: bool).
    """

    def __init__(
        self,
        min_port: int = 50000,
        max_port: int = 60000,
        allocation_hook: Callable[[int, bool], None] | None = None,
    ) -> None:
        if min_port < 1 or max_port > 65535:
            raise ValueError(f"Port must be between 1 and 65535, got {min_port}-{max_port}")
        if min_port >= max_port:
            raise ValueError(f"min_port ({min_port}) must be less than max_port ({max_port})")

        self._min_port = min_port
        self._max_port = max_port
        self._allocation_hook = allocation_hook
        self._allocated: set[int] = set()
        self._lock = threading.Lock()

    def allocate(self) -> int:
        """Allocate a port from the pool.

        Returns:
            An available port number.

        Raises:
            PortExhaustedError: When no ports are available.
        """
        with self._lock:
            for port in range(self._min_port, self._max_port):
                if port not in self._allocated:
                    self._allocated.add(port)
                    if self._allocation_hook:
                        self._allocation_hook(port, True)
                    return port

            raise PortExhaustedError(
                f"No ports available in range {self._min_port}-{self._max_port}"
            )

    def release(self, port: int) -> None:
        """Return a port to the pool.

        Args:
            port: The port number to release.

        Raises:
            ValueError: If the port is not currently allocated.
        """
        with self._lock:
            if port not in self._allocated:
                raise ValueError(f"Port {port} is not currently allocated")
            self._allocated.discard(port)
            if self._allocation_hook:
                self._allocation_hook(port, False)

    def is_allocated(self, port: int) -> bool:
        """Check if a port is currently allocated.

        Args:
            port: The port number to check.

        Returns:
            True if the port is allocated, False otherwise.
        """
        with self._lock:
            return port in self._allocated

    def get_allocated_count(self) -> int:
        """Return the number of currently allocated ports.

        Returns:
            The count of allocated ports.
        """
        with self._lock:
            return len(self._allocated)

    def get_available_count(self) -> int:
        """Return the number of available ports.

        Returns:
            The count of available ports.
        """
        with self._lock:
            return (self._max_port - self._min_port) - len(self._allocated)

    @property
    def min_port(self) -> int:
        """Minimum port number (inclusive)."""
        return self._min_port

    @property
    def max_port(self) -> int:
        """Maximum port number (exclusive)."""
        return self._max_port
