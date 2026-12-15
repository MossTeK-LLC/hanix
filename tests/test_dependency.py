"""Tests for provider dependency validation."""

import pytest

from hanix.dependency import Dependency, DependencyError, DependencyGraph, Provider


class TestDependencyGraph:
    """Verify provider capabilities, readiness, and cycle detection."""

    def test_required_provider_and_readiness(self) -> None:
        """Accept a ready provider and report its capability readiness."""
        graph = DependencyGraph((Provider("database", frozenset({"sql"}), True),))
        dependency = Dependency("database", "sql")
        graph.validate({"app": (dependency,)})
        assert graph.ready(dependency)

    def test_missing_provider_and_cycle_rejected(self) -> None:
        """Reject unavailable required providers and dependency cycles."""
        graph = DependencyGraph(())
        with pytest.raises(DependencyError, match="unavailable"):
            graph.validate({"app": (Dependency("database", "sql"),)})
        provider = DependencyGraph(
            (
                Provider("app", frozenset({"ready"}), True),
                Provider("other", frozenset({"ready"}), True),
            )
        )
        with pytest.raises(DependencyError, match="cycle"):
            provider.validate(
                {
                    "app": (Dependency("other", "ready"),),
                    "other": (Dependency("app", "ready"),),
                }
            )
