"""Tests for generation-safe assignment execution."""

import asyncio

from hanix.execution import AssignmentExecutor, AssignmentRequest
from hanix.systemd import SystemdAdapter, UnitState
from hanix.unitgraph import UnitGraph


class MemoryUnits:
    """Provide deterministic asynchronous unit state for agent tests."""

    def __init__(self) -> None:
        """Initialize stopped units and a start log."""
        self.states = {"web.service": "inactive"}
        self.started: list[str] = []

    async def state(self, unit: str) -> UnitState:
        """Return the current synthetic state."""
        return UnitState(unit, self.states[unit], "dead", "success")

    async def start(self, unit: str) -> None:
        """Record one start and make the unit active."""
        self.started.append(unit)
        self.states[unit] = "active"

    async def stop(self, unit: str) -> None:
        """Stop one synthetic unit."""
        self.states[unit] = "inactive"


class TestAssignmentExecutor:
    """Verify stale, duplicate, and valid assignment handling."""

    def _request(self, generation: int = 1) -> AssignmentRequest:
        """Build a matching assignment request."""
        return AssignmentRequest(
            "web",
            "node-a",
            "session-a",
            generation,
            "digest",
            "digest",
            True,
            UnitGraph("web.service"),
        )

    def test_stale_and_duplicate_requests(self) -> None:
        """Ignore stale identities and avoid duplicate starts."""
        units = MemoryUnits()
        executor = AssignmentExecutor(
            "node-a", "session-a", SystemdAdapter({"web.service"}, units)
        )
        assert asyncio.run(executor.execute(self._request())).state == "starting"
        assert asyncio.run(executor.execute(self._request())).reason == "already active"
        assert (
            asyncio.run(executor.execute(self._request(0))).reason == "stale generation"
        )
        assert units.started == ["web.service"]

    def test_mismatch_cannot_start(self) -> None:
        """Reject a request for another session before touching systemd."""
        units = MemoryUnits()
        executor = AssignmentExecutor(
            "node-a", "session-a", SystemdAdapter({"web.service"}, units)
        )
        request = self._request()
        request = AssignmentRequest(**{**request.__dict__, "session_id": "old"})
        assert asyncio.run(executor.execute(request)).state == "ignored"
        assert units.started == []
