"""Tests for scoped node identity permissions."""

import pytest

from hanix.permission import EtcdIdentity, PermissionPolicy
from hanix.schema import RuntimeRecord, SchemaError


class TestPermissionPolicy:
    """Verify node isolation and identity matching."""

    def test_node_writes_only_its_observation_prefix(self) -> None:
        """Allow node A's observations and reject node B and assignments."""
        policy = PermissionPolicy(EtcdIdentity("node-a", "node-a"))
        assert policy.can_write("/hanix/v1/nodes/node-a/observed/health")
        assert not policy.can_write("/hanix/v1/nodes/node-b/observed/health")
        assert not policy.can_write("/hanix/v1/assignments/app")

    def test_record_writer_is_enforced(self) -> None:
        """Reject an agent record with a controller-owned writer scope."""
        policy = PermissionPolicy(EtcdIdentity("node-a", "node-a"))
        record = RuntimeRecord(
            "health",
            "/hanix/v1/nodes/node-a/observed/health",
            "controller",
            {"ready": True},
        )
        with pytest.raises(SchemaError):
            policy.validate_write(record)
