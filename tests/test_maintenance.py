"""Tests for maintenance and rebuild safety decisions."""

from hanix.maintenance import MaintenanceGuard


class TestMaintenanceGuard:
    """Verify safe retention, blocking, and incompatible generation drain."""

    def test_maintenance_and_generation_rules(self) -> None:
        """Do not claim maintenance nodes or activate old specifications."""
        guard = MaintenanceGuard()
        assert (
            guard.decide(
                maintenance=True,
                assigned=False,
                healthy=False,
                current_digest="a",
                target_digest="a",
            ).action
            == "block"
        )
        assert (
            guard.decide(
                maintenance=False,
                assigned=True,
                healthy=True,
                current_digest="a",
                target_digest="a",
            ).action
            == "retain"
        )
        assert (
            guard.decide(
                maintenance=False,
                assigned=True,
                healthy=True,
                current_digest="a",
                target_digest="b",
            ).action
            == "drain"
        )
