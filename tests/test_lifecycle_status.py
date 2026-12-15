"""Tests for global and native lifecycle status handling."""

from hanix.lifecycle_status import LifecycleStatus, NodeStatus


class TestLifecycleStatus:
    """Verify global ordering and native pass-through semantics."""

    def test_global_is_per_node_and_native_is_not_assignment(self) -> None:
        """Keep each global status and do not synthesize native ownership."""
        handler = LifecycleStatus()
        statuses = (
            NodeStatus("node-b", "ready", True),
            NodeStatus("node-a", "starting", False),
        )
        assert handler.global_status(statuses) == (statuses[1], statuses[0])
        assert handler.native_status(statuses[0]) == statuses[0]
