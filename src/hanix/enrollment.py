"""Typed enrollment inputs and sanitized planning boundaries."""

import re
from dataclasses import dataclass
from typing import Literal


class EnrollmentError(ValueError):
    """Identify an enrollment request that cannot be safely planned."""


@dataclass(frozen=True)
class EnrollmentRequest:
    """Describe the operator inputs required to enroll one node."""

    hostname: str
    role: Literal["master", "slave"]
    extra_groups: tuple[str, ...]
    system: Literal["x86_64-linux", "aarch64-linux"]
    hardware_profile: str
    install_disk: str
    fleet_revision: str
    fleet_remote: str
    ssh_public_keys: tuple[str, ...]
    bootstrap_credential_path: str
    host_id: str


@dataclass(frozen=True)
class EnrollmentPlan:
    """Expose safe enrollment facts without credentials or private material."""

    hostname: str
    role: str
    extra_groups: tuple[str, ...]
    system: str
    hardware_profile: str
    install_disk: str
    fleet_revision: str
    fleet_remote: str
    ssh_key_count: int
    bootstrap_credential_path: str
    host_id: str

    def as_dict(self) -> dict[str, object]:
        """Return a serializable plan that contains no key values."""
        return {
            "hostname": self.hostname,
            "role": self.role,
            "extra_groups": list(self.extra_groups),
            "system": self.system,
            "hardware_profile": self.hardware_profile,
            "install_disk": self.install_disk,
            "fleet_revision": self.fleet_revision,
            "fleet_remote": self.fleet_remote,
            "ssh_key_count": self.ssh_key_count,
            "bootstrap_credential_path": self.bootstrap_credential_path,
            "host_id": self.host_id,
        }


class EnrollmentPlanner:
    """Validate enrollment inputs and construct a sanitized plan."""

    _hostname = re.compile(r"^[a-z][a-z0-9-]*[a-z0-9]$|^[a-z]$")
    _host_id = re.compile(r"^[0-9a-fA-F]{8}$")
    _revision = re.compile(r"^[0-9a-fA-F]{40}$")
    _disk = re.compile(r"^/dev/disk/by-id/[A-Za-z0-9._:+@-]+$")

    def plan(self, request: EnrollmentRequest) -> EnrollmentPlan:
        """Validate one request and return only safe, non-secret facts."""
        self._validate_request(request)
        return EnrollmentPlan(
            hostname=request.hostname,
            role=request.role,
            extra_groups=request.extra_groups,
            system=request.system,
            hardware_profile=request.hardware_profile,
            install_disk=request.install_disk,
            fleet_revision=request.fleet_revision,
            fleet_remote=request.fleet_remote,
            ssh_key_count=len(request.ssh_public_keys),
            bootstrap_credential_path=request.bootstrap_credential_path,
            host_id=request.host_id.lower(),
        )

    def _validate_request(self, request: EnrollmentRequest) -> None:
        """Reject incomplete, conflicting, unstable, or secret-bearing inputs."""
        if not self._hostname.fullmatch(request.hostname):
            raise EnrollmentError("hostname must be a lowercase DNS-safe identifier")
        if request.role not in {"master", "slave"}:
            raise EnrollmentError("role must be master or slave")
        if any(
            not group or group in {"masters", "slaves"}
            for group in request.extra_groups
        ):
            raise EnrollmentError(
                "extra groups must be non-empty and cannot replace role groups"
            )
        if len(set(request.extra_groups)) != len(request.extra_groups):
            raise EnrollmentError("extra groups must be unique")
        if request.system not in {"x86_64-linux", "aarch64-linux"}:
            raise EnrollmentError("unsupported system architecture")
        if not request.hardware_profile:
            raise EnrollmentError("hardware profile is required")
        if not self._disk.fullmatch(request.install_disk):
            raise EnrollmentError("install disk must use a stable /dev/disk/by-id path")
        if not self._revision.fullmatch(request.fleet_revision):
            raise EnrollmentError("fleet revision must be a full immutable commit")
        if not request.fleet_remote.startswith(("https://", "ssh://")):
            raise EnrollmentError("fleet remote must use an explicit HTTPS or SSH URL")
        if not request.ssh_public_keys or any(
            not key.startswith(("ssh-ed25519 ", "ssh-rsa ", "ecdsa-sha2-"))
            for key in request.ssh_public_keys
        ):
            raise EnrollmentError("at least one valid SSH public key is required")
        if not request.bootstrap_credential_path.startswith("/"):
            raise EnrollmentError(
                "bootstrap credential must be an absolute path reference"
            )
        if not self._host_id.fullmatch(request.host_id):
            raise EnrollmentError(
                "ZFS hostId must be exactly eight hexadecimal characters"
            )
