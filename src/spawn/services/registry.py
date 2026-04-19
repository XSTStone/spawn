"""Service registry for tracking spawned services.

Maintains a registry of all spawned services with their status,
port assignments, and metadata.
"""

from __future__ import annotations

import threading
from typing import Callable

from .protocols import (
    ServiceAlreadyExistsError,
    ServiceInfo,
    ServiceNotFoundError,
)


class ServiceRegistryImpl:
    """Thread-safe service registry.

    Args:
        status_hook: Optional callback invoked when service status changes.
    """

    def __init__(
        self,
        status_hook: Callable[[str, str], None] | None = None,
    ) -> None:
        self._services: dict[str, ServiceInfo] = {}
        self._lock = threading.Lock()
        self._status_hook = status_hook

    def register(
        self,
        service_id: str,
        port: int,
        pid: int,
        metadata: dict,
    ) -> None:
        """Register a new service.

        Args:
            service_id: Unique identifier for the service.
            port: The port the service is using.
            pid: The process ID.
            metadata: Additional service metadata.

        Raises:
            ServiceAlreadyExistsError: If service_id already exists.
        """
        with self._lock:
            if service_id in self._services:
                raise ServiceAlreadyExistsError(
                    f"Service '{service_id}' is already registered"
                )
            info = ServiceInfo(
                service_id=service_id,
                port=port,
                pid=pid,
                status="starting",
                metadata=dict(metadata),
            )
            self._services[service_id] = info

        if self._status_hook:
            self._status_hook(service_id, "starting")

    def unregister(self, service_id: str) -> None:
        """Unregister a service.

        Args:
            service_id: The service ID to remove.

        Raises:
            ServiceNotFoundError: If service_id is not found.
        """
        with self._lock:
            if service_id not in self._services:
                raise ServiceNotFoundError(
                    f"Service '{service_id}' not found"
                )
            del self._services[service_id]

    def get(self, service_id: str) -> ServiceInfo | None:
        """Get service info by ID.

        Args:
            service_id: The service ID to look up.

        Returns:
            ServiceInfo if found, None otherwise.
        """
        with self._lock:
            return self._services.get(service_id)

    def list_all(self) -> list[ServiceInfo]:
        """List all registered services.

        Returns:
            A list of all registered services.
        """
        with self._lock:
            return [info for info in self._services.values()]

    def list_by_status(self, status: str) -> list[ServiceInfo]:
        """List services filtered by status.

        Args:
            status: The status to filter by.

        Returns:
            A list of services with the given status.
        """
        with self._lock:
            return [
                info for info in self._services.values()
                if info.status == status
            ]

    def update_status(self, service_id: str, status: str) -> None:
        """Update the status of a service.

        Args:
            service_id: The service ID to update.
            status: The new status string.

        Raises:
            ServiceNotFoundError: If service_id is not found.
        """
        with self._lock:
            if service_id not in self._services:
                raise ServiceNotFoundError(
                    f"Service '{service_id}' not found"
                )
            old_info = self._services[service_id]
            self._services[service_id] = ServiceInfo(
                service_id=old_info.service_id,
                port=old_info.port,
                pid=old_info.pid,
                status=status,
                metadata=old_info.metadata,
            )

        if self._status_hook:
            self._status_hook(service_id, status)

    def update_pid(self, service_id: str, pid: int) -> None:
        """Update the PID of a service.

        Args:
            service_id: The service ID to update.
            pid: The new process ID.

        Raises:
            ServiceNotFoundError: If service_id is not found.
        """
        with self._lock:
            if service_id not in self._services:
                raise ServiceNotFoundError(
                    f"Service '{service_id}' not found"
                )
            old_info = self._services[service_id]
            self._services[service_id] = ServiceInfo(
                service_id=old_info.service_id,
                port=old_info.port,
                pid=pid,
                status=old_info.status,
                metadata=old_info.metadata,
            )

    def get_count(self) -> int:
        """Get the number of registered services.

        Returns:
            The count of registered services.
        """
        with self._lock:
            return len(self._services)

    def clear(self) -> None:
        """Remove all registered services."""
        with self._lock:
            self._services.clear()
