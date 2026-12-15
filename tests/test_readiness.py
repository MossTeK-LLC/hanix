"""Tests for bounded owner and readiness reconciliation."""

import asyncio

from hanix.health import HealthPolicy, ReadinessChecker
from hanix.readiness import OwnershipObservation, ReadinessReconciler
from hanix.systemd import SystemdAdapter, UnitState


class MemoryUnits:
    """Provide a fixed systemd state for readiness tests."""

    def __init__(self, active: str = "active", substate: str = "running") -> None:
        """Initialize the fixed unit state."""
        self._state = (active, substate)

    async def state(self, unit: str) -> UnitState:
        """Return the fixed state."""
        return UnitState(unit, self._state[0], self._state[1], "success")

    async def start(self, unit: str) -> None:
        """Leave readiness state unchanged."""

    async def stop(self, unit: str) -> None:
        """Leave readiness state unchanged."""


class TestReadinessReconciler:
    """Verify fresh ownership, unit readiness, and health failures."""

    def _observation(
        self, generation: int = 1, fresh: bool = True
    ) -> OwnershipObservation:
        """Build a matching or stale owner observation."""
        return OwnershipObservation("node-a", "session-a", generation, fresh)

    def test_ready_and_unhealthy_http_results(self) -> None:
        """Healthy requires all units and the configured probe."""
        health = ReadinessChecker(HealthPolicy("systemd"))
        ready = ReadinessReconciler(
            "node-a",
            "session-a",
            SystemdAdapter({"web.service"}, MemoryUnits()),
            health,
        )
        assert (
            asyncio.run(
                ready.reconcile(
                    self._observation(), 1, ("web.service",), probe=lambda: True
                )
            )
            == "healthy"
        )
        assert (
            asyncio.run(
                ready.reconcile(
                    self._observation(), 1, ("web.service",), probe=lambda: False
                )
            )
            == "unhealthy"
        )

    def test_stale_owner_is_unknown(self) -> None:
        """A stale observation cannot publish health."""
        ready = ReadinessReconciler(
            "node-a", "session-a", SystemdAdapter({"web.service"}, MemoryUnits())
        )
        assert (
            asyncio.run(
                ready.reconcile(self._observation(fresh=False), 1, ("web.service",))
            )
            == "unknown"
        )
