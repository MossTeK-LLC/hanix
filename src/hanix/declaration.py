"""Safe rendering of complete declarative node descriptors."""

import json
import re
from dataclasses import dataclass


class DeclarationError(ValueError):
    """Identify node declaration input that cannot be rendered safely."""


@dataclass(frozen=True)
class NodeDeclarationInput:
    """Hold validated host facts required for one node descriptor."""

    hostname: str
    role: str
    groups: tuple[str, ...]
    system: str
    hardware_profile: str
    host_id: str
    root_dataset: str
    boot_partition: str
    initrd_drivers: tuple[str, ...]
    state_version: str


class NodeDeclarationRenderer:
    """Render pure Nix node descriptors without local configuration imports."""

    _name = re.compile(r"^[a-z][a-z0-9-]*[a-z0-9]$|^[a-z]$")
    _host_id = re.compile(r"^[0-9a-fA-F]{8}$")

    def render(self, node: NodeDeclarationInput) -> str:
        """Return a complete reviewable Nix descriptor for one node."""
        self._validate(node)
        groups = self._list(node.groups)
        drivers = self._list(node.initrd_drivers)
        return """{
  role = %s;
  groups = %s;
  system = %s;
  hardwareProfile = %s;
  configuration = [
    ({ ... }: {
      networking.hostName = %s;
      networking.hostId = %s;
      system.stateVersion = %s;
      boot.initrd.availableKernelModules = %s;
      fileSystems."/".device = %s;
      fileSystems."/boot".device = %s;
    })
  ];
}
""" % (
            self._string(node.role),
            groups,
            self._string(node.system),
            self._string(node.hardware_profile),
            self._string(node.hostname),
            self._string(node.host_id.lower()),
            self._string(node.state_version),
            drivers,
            self._string(node.root_dataset),
            self._string(node.boot_partition),
        )

    def _validate(self, node: NodeDeclarationInput) -> None:
        """Reject unsafe identifiers, paths, and incomplete storage facts."""
        if not self._name.fullmatch(node.hostname):
            raise DeclarationError("hostname must be a lowercase DNS-safe identifier")
        if node.role not in {"master", "slave"}:
            raise DeclarationError("role must be master or slave")
        if not node.groups or len(set(node.groups)) != len(node.groups):
            raise DeclarationError("groups must be non-empty and unique")
        if not node.system or not node.hardware_profile or not node.state_version:
            raise DeclarationError("system, profile, and state version are required")
        if not self._host_id.fullmatch(node.host_id):
            raise DeclarationError("hostId must be eight hexadecimal characters")
        if not node.root_dataset or not node.boot_partition.startswith(
            "/dev/disk/by-id/"
        ):
            raise DeclarationError(
                "root dataset and stable boot partition are required"
            )

    def _list(self, values: tuple[str, ...]) -> str:
        """Render a Nix list using escaped string literals."""
        return "[ " + " ".join(self._string(value) for value in values) + " ]"

    def _string(self, value: str) -> str:
        """Encode one value as a safe Nix-compatible double-quoted literal."""
        return json.dumps(value)
