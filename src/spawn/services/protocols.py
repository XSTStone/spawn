"""Core service protocols defining interfaces for dependency injection."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Protocol, runtime_checkable


@runtime_checkable
class PortAllocator(Protocol):
    """Protocol for port allocation services."""

    def allocate(self) -> int:
        """Allocate a port from the pool.

        Returns:
            An available port number.

        Raises:
            PortExhaustedError: When no ports are available.
        """
        ...

    def release(self, port: int) -> None:
        """Return a port to the pool.

        Args:
            port: The port number to release.
        """
        ...

    def is_allocated(self, port: int) -> bool:
        """Check if a port is currently allocated.

        Args:
            port: The port number to check.

        Returns:
            True if the port is allocated, False otherwise.
        """
        ...


@runtime_checkable
class ProcessController(Protocol):
    """Protocol for process lifecycle management."""

    def start(self, port: int, command: list[str], cwd: str) -> int:
        """Start a process using the given port.

        Args:
            port: The port to bind to.
            command: The command and arguments to execute.
            cwd: The working directory for the process.

        Returns:
            The process ID (PID).

        Raises:
            ProcessStartError: When the process fails to start.
        """
        ...

    def stop(self, pid: int) -> None:
        """Stop a process by PID.

        Args:
            pid: The process ID to stop.
        """
        ...

    def is_running(self, pid: int) -> bool:
        """Check if a process is still running.

        Args:
            pid: The process ID to check.

        Returns:
            True if the process is running, False otherwise.
        """
        ...

    def get_status(self, pid: int) -> ProcessStatus:
        """Get detailed status of a process.

        Args:
            pid: The process ID to query.

        Returns:
            ProcessStatus with memory, cpu, uptime info.
        """
        ...


@runtime_checkable
class ServiceRegistry(Protocol):
    """Protocol for service registration and tracking."""

    def register(self, service_id: str, port: int, pid: int, metadata: dict) -> None:
        """Register a new service.

        Args:
            service_id: Unique identifier for the service.
            port: The port the service is using.
            pid: The process ID.
            metadata: Additional service metadata.
        """
        ...

    def unregister(self, service_id: str) -> None:
        """Unregister a service.

        Args:
            service_id: The service ID to remove.
        """
        ...

    def get(self, service_id: str) -> ServiceInfo | None:
        """Get service info by ID.

        Args:
            service_id: The service ID to look up.

        Returns:
            ServiceInfo if found, None otherwise.
        """
        ...

    def list_all(self) -> list[ServiceInfo]:
        """List all registered services.

        Returns:
            A list of all registered services.
        """
        ...

    def update_status(self, service_id: str, status: str) -> None:
        """Update the status of a service.

        Args:
            service_id: The service ID to update.
            status: The new status string.
        """
        ...


class PortExhaustedError(Exception):
    """Raised when no ports are available in the pool."""
    pass


class ProcessStartError(Exception):
    """Raised when a process fails to start."""
    pass


class ProcessNotFoundError(Exception):
    """Raised when a process is not found."""
    pass


class ServiceNotFoundError(Exception):
    """Raised when a service is not found."""
    pass


class ServiceAlreadyExistsError(Exception):
    """Raised when attempting to register a service that already exists."""
    pass


class ProcessState(Enum):
    """Process state enumeration."""
    RUNNING = "running"
    STOPPED = "stopped"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class ProcessStatus:
    """Immutable process status information."""
    pid: int
    state: ProcessState
    memory_mb: float
    cpu_percent: float
    uptime_seconds: float


@dataclass(frozen=True)
class ServiceInfo:
    """Immutable service information."""
    service_id: str
    port: int
    pid: int
    status: str
    metadata: dict
