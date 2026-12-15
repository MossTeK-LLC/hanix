"""Tests for explicit application reconciliation states."""

import pytest

from hanix.state import ApplicationState, ApplicationStateMachine, StateTransitionError


class TestApplicationStateMachine:
    """Verify unknown and blocked states stay distinct from healthy."""

    def test_healthy_requires_all_matching_facts(self) -> None:
        """Allow healthy only after owner, process, readiness, and dependency proof."""
        machine = ApplicationStateMachine()
        current = ApplicationState("starting", True, "node-a", True, True, True, True)
        assert machine.transition(current, "healthy").state == "healthy"

    def test_unknown_cannot_become_healthy_directly(self) -> None:
        """Require reconciliation before an unknown observation can recover."""
        machine = ApplicationStateMachine()
        current = ApplicationState("unknown", True, "node-a", None, None, None)
        with pytest.raises(StateTransitionError):
            machine.transition(current, "healthy")
        assert machine.transition(current, "blocked").state == "blocked"
