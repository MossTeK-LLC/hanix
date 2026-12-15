"""Bounded ownership-aware readiness reconciliation."""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from hanix.health import ReadinessChecker
from hanix.systemd import SystemdAdapter


@dataclass(frozen=True)
class OwnershipObservation:
    """Identify the currently observed owner and generation."""

    node_id: str
    session_id: str
    generation: int
    fresh: bool


class ReadinessReconciler:
    """Publish healthy only after current ownership and probes agree."""

    def __init__(
        self,
        node_id: str,
        session_id: str,
        systemd: SystemdAdapter,
        health: ReadinessChecker | None = None,
        *,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        """Store identity, unit-state boundary, and bounded probe dependencies."""
        self._node_id = node_id
        self._session_id = session_id
        self._systemd = systemd
        self._health = health
        self._sleep = sleep

    async def reconcile(
        self,
        observation: OwnershipObservation,
        generation: int,
        units: tuple[str, ...],
        *,
        attempts: int = 3,
        interval: float = 0.1,
        probe: Callable[[], bool] | None = None,
    ) -> str:
        """Return healthy only for a fresh matching owner and ready graph."""
        if attempts < 1 or interval < 0:
            raise ValueError("readiness attempts and interval are invalid")
        if (
            not observation.fresh
            or observation.node_id != self._node_id
            or observation.session_id != self._session_id
            or observation.generation != generation
        ):
            return "unknown"
        for attempt in range(attempts):
            states = [await self._systemd.state(unit) for unit in units]
            ready = all(
                state.active == "active" and state.substate == "running"
                for state in states
            )
            if (
                ready
                and (probe is None or probe())
                and (self._health is None or self._health.healthy())
            ):
                return "healthy"
            if attempt + 1 < attempts:
                await self._sleep(interval)
        return "unhealthy"
