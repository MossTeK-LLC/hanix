"""Bounded node resource observation with explicit unknown metrics."""

import time
from dataclasses import dataclass
from typing import Callable

import psutil  # type: ignore[import-untyped]


@dataclass(frozen=True)
class ResourceSnapshot:
    """Represent normalized capacity metrics and their observation time."""

    memory_bytes: int | None
    cpu_percent: float | None
    disk_bytes: int | None
    observed_at: float


class ResourceObserver:
    """Collect inexpensive host metrics and invalidate stale observations."""

    def __init__(
        self,
        disk_reader: Callable[[], int],
        *,
        clock: Callable[[], float] = time.monotonic,
        stale_after: float = 30.0,
    ) -> None:
        """Store metric boundaries and the monotonic freshness policy."""
        if stale_after <= 0:
            raise ValueError("stale interval must be positive")
        self._disk_reader = disk_reader
        self._clock = clock
        self._stale_after = stale_after

    def observe(self) -> ResourceSnapshot:
        """Return one snapshot, preserving unknown values on metric failures."""
        now = self._clock()
        memory = self._read_memory()
        cpu = self._read_cpu()
        try:
            disk = self._disk_reader()
        except OSError:
            disk = None
        return ResourceSnapshot(memory, cpu, disk, now)

    def fresh(self, snapshot: ResourceSnapshot) -> ResourceSnapshot:
        """Return the snapshot only while its monotonic age is bounded."""
        if self._clock() - snapshot.observed_at > self._stale_after:
            return ResourceSnapshot(None, None, None, snapshot.observed_at)
        return snapshot

    def _read_memory(self) -> int | None:
        """Read available memory in bytes without applying ARC assumptions."""
        try:
            return int(psutil.virtual_memory().available)
        except (OSError, AttributeError):
            return None

    def _read_cpu(self) -> float | None:
        """Read the non-blocking CPU utilization estimate."""
        try:
            return float(psutil.cpu_percent(interval=None))
        except (OSError, ValueError):
            return None
