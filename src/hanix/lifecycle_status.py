"""Status handling for global and natively clustered applications."""

from dataclasses import dataclass


@dataclass(frozen=True)
class NodeStatus:
    """Describe one node's observed lifecycle status."""

    node_id: str
    state: str
    ready: bool


class LifecycleStatus:
    """Report global nodes and native services without assigning ownership."""

    def global_status(self, statuses: tuple[NodeStatus, ...]) -> tuple[NodeStatus, ...]:
        """Return deterministic per-node status for a global application."""
        return tuple(sorted(statuses, key=lambda status: status.node_id))

    def native_status(self, status: NodeStatus) -> NodeStatus:
        """Return upstream-native status without scheduler election."""
        return status
