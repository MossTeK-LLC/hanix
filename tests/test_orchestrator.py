"""Tests for integrated exclusive ownership and conservative failover."""

from hanix.fencing import FenceProof
from hanix.orchestrator import HaCoordinator, OrchestratorNode


class TestHaCoordinator:
    """Verify assignment, duplicate retention, and unknown-owner blocking."""

    def test_partition_blocks_and_verified_fence_releases(self) -> None:
        """A lost owner cannot be replaced until an independent fence is proven."""
        coordinator = HaCoordinator("web")
        first = coordinator.assign(
            (
                OrchestratorNode("node-a", "session-a"),
                OrchestratorNode("node-b", "session-b"),
            )
        )
        assert first.state == "assigned"
        assert (
            coordinator.assign((OrchestratorNode("node-b", "session-b"),)).state
            == "retained"
        )
        assert coordinator.failover().state == "blocked"
        assert (
            coordinator.failover(fence=FenceProof("node-a", "session-a", True)).state
            == "released"
        )
