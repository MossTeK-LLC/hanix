"""Tests for bounded failure records and cooldown behavior."""

from hanix.failure import FailureTracker


class TestFailureTracker:
    """Verify cooldowns, durable records, and exhaustion."""

    def test_failure_is_cooled_then_exhausted(self) -> None:
        """Allow retry after cooldown but stop after application limit."""
        now = [0.0]
        tracker = FailureTracker(
            max_node_attempts=2,
            max_failover_attempts=2,
            cooldown_seconds=5,
            clock=lambda: now[0],
        )
        first = tracker.record("web", "node-a", 1, "start failed")
        assert first.attempts == 1
        assert not tracker.eligible("web", "node-a", 1)
        now[0] = 5
        assert tracker.eligible("web", "node-a", 1)
        tracker.record("web", "node-b", 1, "health failed")
        assert tracker.exhausted("web", 1)
