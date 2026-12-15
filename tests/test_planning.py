"""Tests for safe read-only installation planning."""

from dataclasses import replace

import pytest

from hanix.enrollment import EnrollmentPlanner, EnrollmentRequest
from hanix.hardware import DiskFact
from hanix.planning import InstallationPlanner, InstallationRequest, PlanningError


class TestInstallationPlanner:
    """Check exact target planning and destructive-path blocking."""

    def _request(self) -> InstallationRequest:
        """Build a complete synthetic installation request."""
        enrollment = EnrollmentRequest(
            hostname="node-one",
            role="slave",
            extra_groups=(),
            system="x86_64-linux",
            hardware_profile="uefi-zfs",
            install_disk="/dev/disk/by-id/wwn-1",
            fleet_revision="a" * 40,
            fleet_remote="https://github.example/fleet.git",
            ssh_public_keys=("ssh-ed25519 AAAA synthetic",),
            bootstrap_credential_path="/run/secrets/bootstrap",
            host_id="deadbeef",
        )
        return InstallationRequest(
            enrollment=enrollment,
            mode="fresh",
            selected_disk="/dev/disk/by-id/wwn-1",
            discovered_disks=(
                DiskFact("/dev/disk/by-id/wwn-1", "serial-1", 100, "disk", ()),
            ),
            mounted_paths=(),
            profile_known=True,
            backup_acknowledged=True,
            generated_declaration='{ role = "slave"; }',
        )

    def test_fresh_plan_is_review_only(self) -> None:
        """Show exact disk and confirmation requirement without executing writes."""
        plan = InstallationPlanner(EnrollmentPlanner()).plan(self._request())
        assert plan.selected_disk.endswith("wwn-1")
        assert plan.destructive is True
        assert plan.confirmation_required is True
        assert plan.as_dict()["mode"] == "fresh"

    @pytest.mark.parametrize(
        "field,value",
        [
            ("backup_acknowledged", False),
            ("profile_known", False),
            ("selected_disk", "/dev/disk/by-id/wwn-missing"),
            ("mounted_paths", ("/dev/disk/by-id/wwn-1",)),
        ],
    )
    def test_blocks_unsafe_plan(self, field: str, value: object) -> None:
        """Block destructive planning when a prerequisite is absent or ambiguous."""
        with pytest.raises(PlanningError):
            InstallationPlanner(EnrollmentPlanner()).plan(
                replace(self._request(), **{field: value})
            )
