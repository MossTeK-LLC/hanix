"""Authorized fresh-install boundary using native NixOS tooling."""

import re
from dataclasses import dataclass
from typing import Protocol


class InstallationError(RuntimeError):
    """Identify an installation request that is unsafe to execute."""


class InstallerRunner(Protocol):
    """Define the external native installer command boundary."""

    def run(self, arguments: tuple[str, ...]) -> str:
        """Run the installer command and return its output."""


@dataclass(frozen=True)
class FreshInstallRequest:
    """Describe an explicitly authorized native NixOS installation."""

    target_root: str
    system_path: str
    fleet_revision: str
    recovery_record_path: str
    mounted_target: bool
    authorized: bool


@dataclass(frozen=True)
class FreshInstallResult:
    """Record the exact system and target used by native installation."""

    target_root: str
    system_path: str
    fleet_revision: str
    installer_output: str


class FreshInstaller:
    """Run `nixos-install` only after target and authorization checks."""

    _revision = re.compile(r"^[0-9a-fA-F]{40}$")

    def __init__(self, runner: InstallerRunner) -> None:
        """Store the injected native installer runner."""
        self._runner = runner

    def install(self, request: FreshInstallRequest) -> FreshInstallResult:
        """Install the exact system path and return an auditable result."""
        self._validate(request)
        output = self._runner.run(
            (
                "nixos-install",
                "--root",
                request.target_root,
                "--system",
                request.system_path,
                "--no-root-passwd",
            )
        )
        return FreshInstallResult(
            request.target_root,
            request.system_path,
            request.fleet_revision,
            output,
        )

    def _validate(self, request: FreshInstallRequest) -> None:
        """Reject root, unmounted, mutable, or unauthorized install targets."""
        if not request.authorized:
            raise InstallationError(
                "fresh installation requires explicit authorization"
            )
        if not request.mounted_target:
            raise InstallationError(
                "fresh installation target must be mounted and verified"
            )
        if not request.target_root.startswith("/") or request.target_root == "/":
            raise InstallationError(
                "installation target must be a non-root absolute path"
            )
        if not request.system_path.startswith("/nix/store/"):
            raise InstallationError(
                "installation requires an exact Nix store system path"
            )
        if not self._revision.fullmatch(request.fleet_revision):
            raise InstallationError(
                "installation requires a full immutable fleet revision"
            )
        if not request.recovery_record_path.startswith("/"):
            raise InstallationError("recovery record path must be absolute")


@dataclass(frozen=True)
class ExistingEnrollmentRequest:
    """Describe a non-destructive enrollment of an existing NixOS host."""

    system_path: str
    recovery_generation: str
    root_filesystem: str
    data_filesystems: tuple[str, ...]
    inventory_complete: bool
    authorized: bool


@dataclass(frozen=True)
class ExistingEnrollmentResult:
    """Record the activated system and preserved recovery generation."""

    system_path: str
    recovery_generation: str
    commands: tuple[tuple[str, ...], ...]


class ExistingEnroller:
    """Activate an existing host without formatting or rewriting its filesystems."""

    def __init__(self, runner: InstallerRunner) -> None:
        """Store the injected command runner for reversible activation."""
        self._runner = runner

    def enroll(self, request: ExistingEnrollmentRequest) -> ExistingEnrollmentResult:
        """Stage and activate a system while retaining its rollback generation."""
        self._validate(request)
        switch = f"{request.system_path}/bin/switch-to-configuration"
        commands = (
            (switch, "test"),
            (switch, "switch"),
        )
        for command in commands:
            self._runner.run(command)
        return ExistingEnrollmentResult(
            request.system_path, request.recovery_generation, commands
        )

    def rollback(self, generation: str) -> None:
        """Restore a previously recorded generation without touching storage."""
        if not generation.startswith("/nix/store/"):
            raise InstallationError("rollback requires a recorded Nix store generation")
        self._runner.run((f"{generation}/bin/switch-to-configuration", "switch"))

    def _validate(self, request: ExistingEnrollmentRequest) -> None:
        """Reject incomplete inventory, unsupported filesystems, and unsafe changes."""
        if not request.authorized:
            raise InstallationError(
                "existing enrollment requires explicit authorization"
            )
        if not request.inventory_complete:
            raise InstallationError(
                "existing enrollment requires complete host inventory"
            )
        if not request.system_path.startswith("/nix/store/"):
            raise InstallationError("existing enrollment requires an exact system path")
        if not request.recovery_generation.startswith("/nix/store/"):
            raise InstallationError(
                "existing enrollment requires a recovery generation"
            )
        if request.root_filesystem != "zfs":
            raise InstallationError("existing enrollment requires a supported ZFS root")
        if any(filesystem != "zfs" for filesystem in request.data_filesystems):
            raise InstallationError(
                "unsupported data filesystem; provide a migration plan"
            )
