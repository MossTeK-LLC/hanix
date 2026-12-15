"""Tests for typed enrollment planning."""

from dataclasses import replace

import pytest

from hanix.enrollment import EnrollmentError, EnrollmentPlanner, EnrollmentRequest


class TestEnrollmentPlanner:
    """Check complete planning and safe rejection behavior."""

    def test_plan_excludes_key_values(self) -> None:
        """Return a plan with key count but no public-key material."""
        request = EnrollmentRequest(
            hostname="node-one",
            role="master",
            extra_groups=("workload",),
            system="x86_64-linux",
            hardware_profile="uefi-zfs",
            install_disk="/dev/disk/by-id/wwn-0x1234",
            fleet_revision="a" * 40,
            fleet_remote="https://github.example/fleet.git",
            ssh_public_keys=("ssh-ed25519 AAAA synthetic",),
            bootstrap_credential_path="/run/secrets/bootstrap",
            host_id="deadbeef",
        )
        plan = EnrollmentPlanner().plan(request)
        assert plan.as_dict()["ssh_key_count"] == 1
        assert "ssh-ed25519 AAAA synthetic" not in str(plan.as_dict())

    @pytest.mark.parametrize(
        "field,value",
        [
            ("install_disk", "/dev/sda"),
            ("fleet_revision", "main"),
            ("host_id", "1234"),
            ("fleet_remote", "file:///private"),
        ],
    )
    def test_rejects_unsafe_inputs(self, field: str, value: str) -> None:
        """Reject unstable disks, mutable revisions, invalid IDs, and local remotes."""
        request = EnrollmentRequest(
            hostname="node-one",
            role="slave",
            extra_groups=(),
            system="x86_64-linux",
            hardware_profile="uefi-zfs",
            install_disk="/dev/disk/by-id/wwn-0x1234",
            fleet_revision="a" * 40,
            fleet_remote="https://github.example/fleet.git",
            ssh_public_keys=("ssh-ed25519 AAAA synthetic",),
            bootstrap_credential_path="/run/secrets/bootstrap",
            host_id="deadbeef",
        )
        with pytest.raises(EnrollmentError):
            EnrollmentPlanner().plan(replace(request, **{field: value}))
