"""Tests for local fail-closed ownership watchdog behavior."""

import asyncio

from hanix.systemd import SystemdAdapter, UnitState
from hanix.watchdog import OwnershipWatchdog


class MemoryUnits:
    """Record authorized stop requests."""

    def __init__(self) -> None:
        """Initialize the stop log."""
        self.stopped: list[str] = []

    async def state(self, unit: str) -> UnitState:
        """Return a synthetic active state."""
        return UnitState(unit, "active", "running", "success")

    async def start(self, unit: str) -> None:
        """Ignore starts in this stop-focused fake."""

    async def stop(self, unit: str) -> None:
        """Record a stop request."""
        self.stopped.append(unit)


class TestOwnershipWatchdog:
    """Verify deadline and permission loss stop local ownership."""

    def test_lease_loss_stops_once(self) -> None:
        """Stop units after lease loss and keep enforcement idempotent."""
        now = [10.0]
        units = MemoryUnits()
        watchdog = OwnershipWatchdog(
            SystemdAdapter({"web.service", "helper.service"}, units),
            ("helper.service", "web.service"),
            clock=lambda: now[0],
            safety_margin=2.0,
        )
        watchdog.renew(20.0)
        assert not asyncio.run(watchdog.enforce(True))
        now[0] = 19.0
        assert asyncio.run(watchdog.enforce(True))
        assert asyncio.run(watchdog.enforce(False))
        assert units.stopped == ["web.service", "helper.service"]
