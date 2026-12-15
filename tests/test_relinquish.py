"""Tests for verified assignment relinquishment."""

import asyncio

from hanix.relinquish import Relinquisher
from hanix.systemd import SystemdAdapter, UnitState


class MemoryUnits:
    """Model units that stop successfully or remain ambiguous."""

    def __init__(self, stopping: bool = False) -> None:
        """Initialize unit state."""
        self.stopping = stopping

    async def state(self, unit: str) -> UnitState:
        """Return stopped or still-active state."""
        return UnitState(
            unit, "active" if self.stopping else "inactive", "running", "success"
        )

    async def start(self, unit: str) -> None:
        """Leave the synthetic state unchanged."""

    async def stop(self, unit: str) -> None:
        """Leave ambiguous state active when configured."""


class TestRelinquisher:
    """Verify stale acknowledgments and ambiguous stops are rejected."""

    def test_release_requires_matching_session_and_stopped_units(self) -> None:
        """Return proof only for a controlled, verified stop."""
        units = MemoryUnits()
        releaser = Relinquisher(
            "node-a", "session-a", SystemdAdapter({"web.service"}, units)
        )
        assert asyncio.run(releaser.release("web", 1, "old", ("web.service",))) is None
        assert (
            asyncio.run(releaser.release("web", 1, "session-a", ("web.service",)))
            is not None
        )
        ambiguous = Relinquisher(
            "node-a", "session-a", SystemdAdapter({"web.service"}, MemoryUnits(True))
        )
        assert (
            asyncio.run(ambiguous.release("web", 1, "session-a", ("web.service",)))
            is None
        )
