"""Tests for the authorized native fresh-install boundary."""

import pytest

from hanix.install import (
    ExistingEnroller,
    ExistingEnrollmentRequest,
    FreshInstaller,
    FreshInstallRequest,
    InstallationError,
)


class FakeInstallerRunner:
    """Capture native installer arguments without touching a target."""

    def __init__(self) -> None:
        """Initialize command capture."""
        self.calls: list[tuple[str, ...]] = []

    def run(self, arguments: tuple[str, ...]) -> str:
        """Record a native installer invocation."""
        self.calls.append(arguments)
        return "installed"


class TestFreshInstaller:
    """Check authorization and exact-system execution behavior."""

    def _request(self) -> FreshInstallRequest:
        """Build a complete synthetic install request."""
        return FreshInstallRequest(
            target_root="/mnt/target",
            system_path="/nix/store/example-system",
            fleet_revision="a" * 40,
            recovery_record_path="/run/hanix/recovery",
            mounted_target=True,
            authorized=True,
        )

    def test_uses_native_nixos_install(self) -> None:
        """Invoke native installation with the exact prebuilt system path."""
        runner = FakeInstallerRunner()
        result = FreshInstaller(runner).install(self._request())
        assert result.system_path == "/nix/store/example-system"
        assert runner.calls[0][:5] == (
            "nixos-install",
            "--root",
            "/mnt/target",
            "--system",
            "/nix/store/example-system",
        )

    @pytest.mark.parametrize(
        "field,value",
        [("authorized", False), ("mounted_target", False), ("target_root", "/")],
    )
    def test_blocks_unsafe_install(self, field: str, value: object) -> None:
        """Refuse installation before invoking any external command."""
        runner = FakeInstallerRunner()
        request = self._request()
        request = request.__class__(**{**request.__dict__, field: value})
        with pytest.raises(InstallationError):
            FreshInstaller(runner).install(request)
        assert not runner.calls


class TestExistingEnroller:
    """Check preservation and rollback boundaries for existing hosts."""

    def _request(self) -> ExistingEnrollmentRequest:
        """Build a complete synthetic existing-host inventory."""
        return ExistingEnrollmentRequest(
            system_path="/nix/store/new-system",
            recovery_generation="/nix/store/known-good",
            root_filesystem="zfs",
            data_filesystems=("zfs",),
            inventory_complete=True,
            authorized=True,
        )

    def test_preserves_storage_and_records_rollback(self) -> None:
        """Activate an existing host without destructive disk commands."""
        runner = FakeInstallerRunner()
        result = ExistingEnroller(runner).enroll(self._request())
        assert result.recovery_generation == "/nix/store/known-good"
        assert runner.calls == [
            ("/nix/store/new-system/bin/switch-to-configuration", "test"),
            ("/nix/store/new-system/bin/switch-to-configuration", "switch"),
        ]
        assert all(
            "format" not in argument for call in runner.calls for argument in call
        )

    def test_rejects_unsupported_filesystem(self) -> None:
        """Reject an existing host that cannot preserve its data safely."""
        runner = FakeInstallerRunner()
        request = self._request().__class__(
            **{**self._request().__dict__, "data_filesystems": ("ext4",)}
        )
        with pytest.raises(InstallationError):
            ExistingEnroller(runner).enroll(request)
        assert not runner.calls

    def test_rolls_back_to_recorded_generation(self) -> None:
        """Use the retained generation for a reversible recovery."""
        runner = FakeInstallerRunner()
        ExistingEnroller(runner).rollback("/nix/store/known-good")
        assert runner.calls == [
            ("/nix/store/known-good/bin/switch-to-configuration", "switch")
        ]
