"""Tests for conservative unknown-owner takeover."""

from hanix.fencing import FenceProof, TakeoverGuard


class TestTakeoverGuard:
    """Verify missing and invalid fence evidence remain blocked."""

    def test_only_verified_fence_allows_takeover(self) -> None:
        """Do not treat lease loss or connectivity failure as fencing."""
        guard = TakeoverGuard()
        assert not guard.may_take_over(None)
        assert not guard.may_take_over(FenceProof("node-a", "session-a", False))
        assert guard.may_take_over(FenceProof("node-a", "session-a", True))
