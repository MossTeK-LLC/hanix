"""Tests for quorum-preserving staged rollout planning."""

from hanix.rollout import RolloutNode, RolloutPlanner


class TestRolloutPlanner:
    """Verify serial activation, mixed revisions, and safe pauses."""

    def test_selects_one_healthy_node_and_reports_mixed_revisions(self) -> None:
        """Select one pending node without hiding the mixed fleet state."""
        planner = RolloutPlanner(
            (
                RolloutNode("master-a", "master", True, "old"),
                RolloutNode("master-b", "master", True, "old"),
                RolloutNode("master-c", "master", True, "new"),
            ),
            "new",
        )
        plan = planner.plan()
        assert plan.status == "active"
        assert plan.next_node == "master-a"
        assert plan.revisions == ("new", "old")

    def test_failed_quorum_pauses_rollout(self) -> None:
        """Pause instead of activating when a master quorum is unavailable."""
        planner = RolloutPlanner(
            (
                RolloutNode("master-a", "master", False, "old"),
                RolloutNode("master-b", "master", True, "old"),
                RolloutNode("master-c", "master", False, "old"),
            ),
            "new",
        )
        plan = planner.plan()
        assert plan.status == "paused"
        assert plan.next_node is None
