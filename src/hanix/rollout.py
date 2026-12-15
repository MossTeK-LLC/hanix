"""Quorum-preserving staged fleet rollout planning."""

from dataclasses import dataclass
from typing import Literal

RolloutStatus = Literal["ready", "active", "paused", "complete"]


@dataclass(frozen=True)
class RolloutNode:
    """Describe one node's role, health, and installed revision."""

    node_id: str
    role: Literal["master", "slave"]
    healthy: bool
    revision: str


@dataclass(frozen=True)
class RolloutPlan:
    """Describe the next safe activation and observed revision set."""

    status: RolloutStatus
    next_node: str | None
    revisions: tuple[str, ...]
    reason: str | None = None


class RolloutPlanner:
    """Select serial activations without intentionally losing master quorum."""

    def __init__(self, nodes: tuple[RolloutNode, ...], target_revision: str) -> None:
        """Store the immutable node inventory and desired revision."""
        if not target_revision or not nodes:
            raise ValueError("rollout requires nodes and a target revision")
        self._nodes = nodes
        self._target = target_revision

    def plan(self) -> RolloutPlan:
        """Return the next healthy activation while preserving quorum."""
        masters = [node for node in self._nodes if node.role == "master"]
        healthy_masters = [node for node in masters if node.healthy]
        if len(healthy_masters) <= len(masters) // 2:
            return RolloutPlan(
                "paused",
                None,
                self._revisions(),
                "healthy master quorum is unavailable",
            )
        pending = [node for node in self._nodes if node.revision != self._target]
        if not pending:
            return RolloutPlan("complete", None, self._revisions())
        node = next((candidate for candidate in pending if candidate.healthy), None)
        if node is None:
            return RolloutPlan("paused", None, self._revisions(), "no healthy target")
        return RolloutPlan("active", node.node_id, self._revisions())

    def _revisions(self) -> tuple[str, ...]:
        """Return sorted distinct revisions currently observed in the fleet."""
        return tuple(sorted({node.revision for node in self._nodes}))
