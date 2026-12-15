"""Least-privilege etcd key permissions for node identities."""

from dataclasses import dataclass

from hanix.schema import RuntimeRecord, SchemaError


@dataclass(frozen=True)
class EtcdIdentity:
    """Identify one node's authenticated etcd client certificate."""

    node_id: str
    certificate_name: str


class PermissionPolicy:
    """Authorize node observations while reserving controller-owned prefixes."""

    def __init__(self, identity: EtcdIdentity) -> None:
        """Store the node identity used to derive its writable prefix."""
        if not identity.node_id or identity.node_id != identity.certificate_name:
            raise ValueError("certificate identity must match node identity")
        self._identity = identity

    def can_write(self, key: str) -> bool:
        """Return whether this node may write the key under its observation scope."""
        prefix = f"/hanix/v1/nodes/{self._identity.node_id}/observed/"
        return key.startswith(prefix)

    def validate_write(self, record: RuntimeRecord) -> None:
        """Reject records outside the node's owned observation scope."""
        if not self.can_write(record.key) or record.writer != "agent":
            raise SchemaError("node identity cannot write this etcd record")
