"""Tests for explicit backup policy and restore verification."""

import pytest

from hanix.backup import BackupPlan, BackupPolicy, RestoreVerifier


class TestBackupPolicy:
    """Verify off-host policy and non-promoting restore behavior."""

    def test_plan_and_restore(self) -> None:
        """Build a send plan and verify recovered sample data."""
        policy = BackupPolicy(60, "backup.example:/tank/archives", app_consistent=True)
        policy.validate()
        plan = BackupPlan("tank/apps/web", "tank/apps/web@s1", policy.destination)
        assert "zfs" in plan.send_command()
        assert plan.receive_command()[0] == "ssh"
        assert not plan.automatic_promotion
        assert RestoreVerifier().verify("sample-data", "sample-data")
        assert not RestoreVerifier().verify(None, "sample-data")

    def test_local_destination_rejected(self) -> None:
        """Require a separately addressed backup destination."""
        with pytest.raises(ValueError):
            BackupPolicy(0, "/local/archive").validate()
