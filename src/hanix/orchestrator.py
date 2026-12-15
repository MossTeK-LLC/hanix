"""Integrated active-passive ownership decisions for the HA gate."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from hanix.fencing import FenceProof, TakeoverGuard

if TYPE_CHECKING:
    from hanix.relinquish import ReleaseProof


@dataclass(frozen=True)
class OrchestratorNode:
    """Describe a node session eligible for one singleton application."""

    node_id: str
    session_id: str
    eligible: bool = True


@dataclass(frozen=True)
class OrchestratorResult:
    """Report one assignment, blocked takeover, or retained owner."""

    state: str
    node_id: str | None
    generation: int
    reason: str


class HaCoordinator:
    """Coordinate exclusive singleton ownership with conservative failover."""

    def __init__(self, instance: str) -> None:
        """Initialize an unassigned instance and takeover guard."""
        self._instance = instance
        self._generation = 0
        self._owner: OrchestratorNode | None = None
        self._healthy = False
        self._guard = TakeoverGuard()

    def assign(self, nodes: tuple[OrchestratorNode, ...]) -> OrchestratorResult:
        """Assign the first eligible node when no owner is active."""
        if self._owner is not None:
            return OrchestratorResult(
                "retained", self._owner.node_id, self._generation, "owner exists"
            )
        for node in sorted(nodes, key=lambda item: item.node_id):
            if node.eligible:
                self._generation += 1
                self._owner = node
                self._healthy = True
                return OrchestratorResult(
                    "assigned", node.node_id, self._generation, "eligible node selected"
                )
        return OrchestratorResult("blocked", None, self._generation, "no eligible node")

    def failover(
        self,
        release: ReleaseProof | None = None,
        fence: FenceProof | None = None,
    ) -> OrchestratorResult:
        """Replace an unhealthy owner only after matching release or fence proof."""
        if self._owner is None:
            return OrchestratorResult("blocked", None, self._generation, "no owner")
        released = release is not None and (
            release.instance == self._instance
            and release.node_id == self._owner.node_id
            and release.session_id == self._owner.session_id
            and release.generation == self._generation
        )
        fenced = (
            fence is not None
            and fence.verified
            and (
                fence.node_id == self._owner.node_id
                and fence.session_id == self._owner.session_id
            )
        )
        if not released and not fenced:
            return OrchestratorResult(
                "blocked",
                self._owner.node_id,
                self._generation,
                "owner not proven stopped or fenced",
            )
        self._owner = None
        self._healthy = False
        return OrchestratorResult(
            "released", None, self._generation, "takeover proof accepted"
        )
