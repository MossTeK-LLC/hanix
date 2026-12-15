"""Tests for the etcd client boundary."""

from dataclasses import dataclass

import pytest

from hanix.etcd import EtcdClient, EtcdEndpoint, EtcdError


@dataclass
class FakeLease:
    """Record lease lifecycle calls."""

    refreshed: bool = False
    revoked: bool = False

    def refresh(self) -> None:
        """Record a renewal request."""
        self.refreshed = True

    def revoke(self) -> None:
        """Record a revoke request."""
        self.revoked = True


class FakeTransactions:
    """Provide the transaction expressions used by the adapter."""

    def version(self, key: str) -> tuple[str, str]:
        """Return a comparable version expression."""
        return ("version", key)

    def put(self, key: str, value: str) -> tuple[str, str, str]:
        """Return a put operation."""
        return ("put", key, value)


class FakeClient:
    """Expose the etcd methods needed to test adapter behavior."""

    def __init__(self) -> None:
        """Initialize fake state."""
        self.transactions = FakeTransactions()
        self.lease_value = FakeLease()
        self.closed = False

    def status(self) -> None:
        """Accept a health check."""

    def close(self) -> None:
        """Record client closure."""
        self.closed = True

    def lease(self, ttl: int) -> FakeLease:
        """Return the fake lease."""
        assert ttl == 30
        return self.lease_value

    def transaction(self, **kwargs: object) -> tuple[bool, object]:
        """Return a successful transaction result."""
        assert kwargs["compare"] == [False]
        return True, None


class TestEtcdClient:
    """Verify endpoint selection and coordination operation boundaries."""

    def test_failover_and_lease_lifecycle(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Skip a failed endpoint and preserve lease lifecycle calls."""
        clients = [FakeClient()]

        def create(**kwargs: object) -> FakeClient:
            """Fail the first endpoint and return the second client."""
            if kwargs["host"] == "bad":
                raise OSError("offline")
            return clients[0]

        monkeypatch.setattr("hanix.etcd.etcd3.client", create)
        client = EtcdClient((EtcdEndpoint("bad"), EtcdEndpoint("good")))
        client.connect()
        lease = client.grant_lease(30)
        client.renew_lease(lease)
        client.revoke_lease(lease)
        assert lease.refreshed
        assert lease.revoked

    def test_disconnected_operations_fail_closed(self) -> None:
        """Reject coordination writes before an authenticated connection exists."""
        client = EtcdClient((EtcdEndpoint("node"),))
        with pytest.raises(EtcdError, match="not connected"):
            client.compare_and_swap("/hanix/v1/key", 0, "value")
