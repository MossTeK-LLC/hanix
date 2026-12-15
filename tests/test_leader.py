"""Tests for lease-bound controller election."""

import pytest

from hanix.leader import LeaderElector


class FakeLease:
    """Represent one fake leadership lease."""


class FakeClient:
    """Provide atomic single-owner election behavior."""

    def __init__(self) -> None:
        """Initialize owner and lease state."""
        self.owner: bytes | None = None
        self.leases: list[FakeLease] = []

    def grant_lease(self, ttl: int) -> FakeLease:
        """Return a new lease."""
        lease = FakeLease()
        self.leases.append(lease)
        return lease

    def renew_lease(self, lease: FakeLease) -> None:
        """Accept renewal of a current lease."""
        assert lease in self.leases

    def put_if_absent(self, key: str, value: str, lease: FakeLease) -> bool:
        """Claim the key only when no owner exists."""
        if self.owner is not None:
            return False
        self.owner = value.encode()
        return True

    def get(self, key: str) -> bytes | None:
        """Return the current owner."""
        return self.owner


class TestLeaderElector:
    """Verify one winner and fail-closed leadership loss."""

    def test_one_winner_and_renewal(self) -> None:
        """Allow one controller to acquire and renew leadership."""
        client = FakeClient()
        first = LeaderElector(client, "controller-a", "session-a")
        second = LeaderElector(client, "controller-b", "session-b")
        assert first.acquire()
        assert not second.acquire()
        first.renew()

    def test_old_leader_stops_after_loss(self) -> None:
        """Reject renewal after the durable owner changes."""
        client = FakeClient()
        elector = LeaderElector(client, "controller-a", "session-a")
        assert elector.acquire()
        client.owner = b"session-b"
        with pytest.raises(RuntimeError, match="leadership was lost"):
            elector.renew()
