"""Maintenance and rebuild safety decisions for singleton ownership."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MaintenanceDecision:
    """Describe whether a node may accept or switch an assignment."""

    action: str
    reason: str


class MaintenanceGuard:
    """Prevent unsafe claims and incompatible activation during maintenance."""

    def decide(
        self,
        *,
        maintenance: bool,
        assigned: bool,
        healthy: bool,
        current_digest: str,
        target_digest: str,
    ) -> MaintenanceDecision:
        """Preserve healthy ownership and block incompatible old generations."""
        if maintenance and not assigned:
            return MaintenanceDecision("block", "node is in maintenance")
        if assigned and healthy and current_digest == target_digest:
            return MaintenanceDecision("retain", "healthy compatible owner retained")
        if assigned and current_digest != target_digest:
            return MaintenanceDecision(
                "drain", "incompatible generation requires drain"
            )
        return MaintenanceDecision("allow", "assignment may proceed")
