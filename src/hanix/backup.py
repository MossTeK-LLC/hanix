"""Explicit ZFS backup and restore planning without automatic promotion."""

from dataclasses import dataclass


@dataclass(frozen=True)
class BackupPolicy:
    """Declare snapshot cadence, RPO, and off-host destination requirements."""

    rpo_minutes: int
    destination: str
    app_consistent: bool = False

    def validate(self) -> None:
        """Reject missing RPO or local-only backup destinations."""
        if self.rpo_minutes < 1 or not self.destination or ":" not in self.destination:
            raise ValueError("backup requires positive RPO and an off-host destination")


@dataclass(frozen=True)
class BackupPlan:
    """Describe one immutable ZFS snapshot transfer operation."""

    dataset: str
    snapshot: str
    destination: str
    automatic_promotion: bool = False

    def send_command(self) -> tuple[str, ...]:
        """Return an argument array for a compressed ZFS send operation."""
        return ("zfs", "send", "-c", self.snapshot)

    def receive_command(self) -> tuple[str, ...]:
        """Return a separately executed argument array for remote receive."""
        return ("ssh", self.destination, "zfs", "receive", self.dataset)


class RestoreVerifier:
    """Verify restored application data using an expected marker value."""

    def verify(self, marker: str | None, expected: str) -> bool:
        """Return true only when restored data contains the expected marker."""
        return bool(marker) and marker == expected
