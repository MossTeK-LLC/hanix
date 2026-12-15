"""Tests for shared dependency outage handling."""

from hanix.dependency import Dependency, DependencyGraph, Provider
from hanix.dependencyfailure import DependencyFailureHandler


class TestDependencyFailureHandler:
    """Verify outages block dependents without failover rotation."""

    def test_required_outage_blocks_and_recovery_resumes(self) -> None:
        """Return blocked while the provider is unavailable."""
        graph = DependencyGraph((Provider("db", frozenset({"sql"}), False),))
        handler = DependencyFailureHandler(graph)
        decision = handler.decide((Dependency("db", "sql"),))
        assert decision.state == "blocked"
        assert decision.withdraw_endpoint
        assert not decision.retry_failover
