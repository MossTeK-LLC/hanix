"""Idempotent desired-state reconciliation decisions."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DesiredApplication:
    """Describe one enabled singleton desired by the accepted manifest."""

    instance_id: str
    spec_digest: str
    eligible_nodes: tuple[str, ...]


@dataclass(frozen=True)
class ObservedAssignment:
    """Describe the currently observed owner and health for an instance."""

    instance_id: str
    node_id: str | None
    spec_digest: str
    healthy: bool


@dataclass(frozen=True)
class ReconcileDecision:
    """Describe one idempotent assignment or no-op decision."""

    instance_id: str
    action: str
    node_id: str | None
    reason: str


class Reconciler:
    """Reconcile one bounded decision per app from desired and observed snapshots."""

    def reconcile(
        self,
        desired: tuple[DesiredApplication, ...],
        observed: tuple[ObservedAssignment, ...],
    ) -> tuple[ReconcileDecision, ...]:
        """Return stable decisions without migrating healthy compatible owners."""
        current = {item.instance_id: item for item in observed}
        decisions: list[ReconcileDecision] = []
        for application in sorted(desired, key=lambda item: item.instance_id):
            assignment = current.get(application.instance_id)
            if (
                assignment is not None
                and assignment.healthy
                and assignment.spec_digest == application.spec_digest
                and assignment.node_id in application.eligible_nodes
            ):
                decisions.append(
                    ReconcileDecision(
                        application.instance_id,
                        "noop",
                        assignment.node_id,
                        "healthy owner retained",
                    )
                )
                continue
            node = application.eligible_nodes[0] if application.eligible_nodes else None
            action = "assign" if node is not None else "block"
            decisions.append(
                ReconcileDecision(
                    application.instance_id,
                    action,
                    node,
                    "eligible owner required"
                    if node is not None
                    else "no eligible node",
                )
            )
        return tuple(decisions)
