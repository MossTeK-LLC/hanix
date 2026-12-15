"""Guarded singleton application reconciliation state machine."""

from dataclasses import dataclass
from typing import Literal

AppState = Literal[
    "disabled",
    "stopped",
    "pending",
    "starting",
    "healthy",
    "unhealthy",
    "failing_over",
    "blocked",
    "failed",
    "unknown",
]


class StateTransitionError(ValueError):
    """Identify a transition that would conflate safety states."""


@dataclass(frozen=True)
class ApplicationState:
    """Record desired enablement, assignment, observation, and current state."""

    state: AppState
    enabled: bool
    assigned_node: str | None = None
    observed_active: bool | None = None
    ready: bool | None = None
    dependency_ready: bool | None = None
    owner_proven: bool = False


class ApplicationStateMachine:
    """Apply explicit state transitions without treating unknown as healthy."""

    _allowed: dict[AppState, frozenset[AppState]] = {
        "disabled": frozenset({"stopped", "pending"}),
        "stopped": frozenset({"pending", "disabled", "unknown"}),
        "pending": frozenset({"starting", "blocked", "failed", "stopped"}),
        "starting": frozenset({"healthy", "unhealthy", "failed", "blocked", "unknown"}),
        "healthy": frozenset({"unhealthy", "failing_over", "stopped", "unknown"}),
        "unhealthy": frozenset(
            {"starting", "failing_over", "failed", "blocked", "stopped"}
        ),
        "failing_over": frozenset({"pending", "blocked", "failed", "unknown"}),
        "blocked": frozenset({"pending", "stopped", "unknown"}),
        "failed": frozenset({"pending", "blocked", "stopped"}),
        "unknown": frozenset({"pending", "blocked", "stopped"}),
    }

    def transition(
        self, current: ApplicationState, target: AppState
    ) -> ApplicationState:
        """Return a guarded target state while preserving observation facts."""
        if target not in self._allowed[current.state]:
            raise StateTransitionError(
                f"invalid application transition {current.state} -> {target}"
            )
        if target == "healthy" and not (
            current.enabled
            and current.assigned_node
            and current.owner_proven
            and current.observed_active is True
            and current.ready is True
            and current.dependency_ready is not False
        ):
            raise StateTransitionError(
                "healthy requires matching owner, active unit, and readiness"
            )
        return ApplicationState(
            target,
            current.enabled,
            current.assigned_node,
            current.observed_active,
            current.ready,
            current.dependency_ready,
            current.owner_proven,
        )
