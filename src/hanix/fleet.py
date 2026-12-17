"""Pure source-tree discovery for fleet node descriptors."""

import hashlib
import json
import re
import shutil
from pathlib import Path
from typing import Any


class FleetDiscoveryError(ValueError):
    """Describe an invalid or ambiguous fleet node source tree."""


class NodeDiscovery:
    """Discovers safe, deterministic Nix node descriptor names."""

    _name_pattern = re.compile(r"^[a-z][a-z0-9-]*[a-z0-9]$|^[a-z]$")

    def discover(self, directory: Path) -> tuple[str, ...]:
        """Return sorted node identifiers from a local `nodes` directory."""
        if not directory.is_dir():
            raise FleetDiscoveryError(f"node directory is missing: {directory}")
        names: list[str] = []
        for path in sorted(directory.iterdir(), key=lambda item: item.name):
            if path.is_symlink():
                raise FleetDiscoveryError(f"symlink is not a node descriptor: {path}")
            if path.suffix != ".nix":
                continue
            name = path.stem
            if not self._name_pattern.fullmatch(name):
                raise FleetDiscoveryError(f"invalid node identifier: {name}")
            names.append(name)
        return tuple(names)


class TemplateInitializer:
    """Exports the private fleet template into an administrator destination."""

    def __init__(self, source: Path) -> None:
        """Store the read-only template source directory."""
        self._source = source

    def initialize(self, destination: Path, dry_run: bool = False) -> tuple[Path, ...]:
        """Copy the template into an empty destination or report planned files."""
        if destination.exists() and not destination.is_dir():
            raise FleetDiscoveryError(f"destination is not a directory: {destination}")
        if destination.is_dir() and any(
            path.name != ".git" for path in destination.iterdir()
        ):
            raise FleetDiscoveryError(
                f"refusing to overwrite non-empty directory: {destination}"
            )
        files = tuple(
            sorted(
                path.relative_to(self._source)
                for path in self._source.rglob("*")
                if path.is_file() and ".git" not in path.relative_to(self._source).parts
            )
        )
        if not dry_run:
            destination.mkdir(parents=True, exist_ok=True)
            for relative in files:
                target = destination / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(self._source / relative, target)
        return files


class FleetHydrator:
    """Write one reviewed node declaration from transient enrollment facts."""

    def hydrate(self, destination: Path, facts_file: Path) -> Path:
        """Create or idempotently replace a hostname-selected native declaration."""
        facts = self._read_facts(facts_file)
        hostname = self._required(facts, "hostname")
        role = self._required(facts, "role")
        if role not in {"master", "slave"}:
            raise FleetDiscoveryError("role must be master or slave")
        if not re.fullmatch(r"[a-z][a-z0-9-]*[a-z0-9]$|[a-z]", hostname):
            raise FleetDiscoveryError("hostname is not a safe node identifier")
        groups = facts.get("groups", [])
        if not isinstance(groups, list) or any(
            not isinstance(item, str) for item in groups
        ):
            raise FleetDiscoveryError("groups must be a list of names")
        address = self._required(facts, "address")
        interface = self._required(facts, "interface")
        for field in ("gateway", "vip", "disk", "admin_key"):
            self._required(facts, field)
        host_id = (
            facts.get("host_id")
            or hashlib.sha256(
                f"{hostname}|{address}|{facts['disk']}".encode(), usedforsecurity=False
            ).hexdigest()[:8]
        )
        if not re.fullmatch(r"[0-9a-fA-F]{8}", host_id):
            raise FleetDiscoveryError("host_id must be eight hexadecimal characters")
        if not isinstance(facts.get("dns"), list) or not facts["dns"]:
            raise FleetDiscoveryError("dns must be a non-empty list")
        declaration = destination / "nodes" / hostname / "configuration.nix"
        declaration.parent.mkdir(parents=True, exist_ok=True)
        if declaration.exists():
            existing = declaration.read_text(encoding="utf-8")
            if f'networking.hostName = "{hostname}"' not in existing:
                raise FleetDiscoveryError(
                    f"existing declaration conflicts with {hostname}"
                )
        role_group = "masters" if role == "master" else "slaves"
        custom_imports = "\n".join(
            f"    ../../groups/{group}/configuration.nix" for group in groups
        )
        imports = (
            "    ../../groups/common/configuration.nix\n"
            f"    ../../groups/{role_group}/configuration.nix"
        )
        if custom_imports:
            imports += f"\n{custom_imports}"
        public_facts = {
            key: value
            for key, value in facts.items()
            if key not in {"admin_key", "credential"}
        }
        public_facts["host_id"] = host_id
        admin_key = self._required(facts, "admin_key")
        serialized_facts = json.dumps(json.dumps(public_facts, sort_keys=True))
        text = (
            "{ ... }:\n\n{\n"
            f"  imports = [\n{imports}\n  ];\n\n"
            f'  networking.hostName = "{hostname}";\n'
            f'  networking.hostId = "{host_id}";\n'
            '  fileSystems."/" = { device = "zroot/root"; fsType = "zfs"; };\n'
            f'  boot.loader.grub.devices = [ "{facts["disk"]}" ];\n'
            '  users.users.moss = { isNormalUser = true; extraGroups = [ "wheel" ]; '
            f'openssh.authorizedKeys.keys = [ "{admin_key}" ]; }};\n'
            '  security.sudo.wheelNeedsPassword = false;\n'
            f'  networking.interfaces."{interface}".ipv4.addresses = [\n'
            f'    {{ address = "{address}"; prefixLength = {self._prefix(facts)}; }}\n'
            "  ];\n"
            f'  environment.etc."hanix/node-facts.json".text = {serialized_facts};\n'
            "}\n"
        )
        declaration.write_text(text, encoding="utf-8")
        node_recipient = self._required(facts, "node_age_recipient")
        recovery_recipient = self._required(facts, "recovery_age_recipient")
        self._update_sops_policy(destination, node_recipient, recovery_recipient)
        return declaration

    def _update_sops_policy(self, destination: Path, node: str, recovery: str) -> None:
        """Maintain a deduplicated node-plus-recovery recipient policy."""
        policy = destination / ".sops.yaml"
        recipients: list[str] = []
        if policy.exists():
            for line in policy.read_text(encoding="utf-8").splitlines():
                if line.strip().startswith("age:"):
                    recipients.extend(
                        item.strip() for item in line.split(":", 1)[1].split(",")
                    )
        for recipient in (node, recovery):
            if recipient not in recipients:
                recipients.append(recipient)
        policy.write_text(
            "creation_rules:\n"
            "  - path_regex: secrets/.*\\.yaml$\n"
            f"    age: {','.join(recipients)}\n",
            encoding="utf-8",
        )

    def _read_facts(self, source: Path) -> dict[str, Any]:
        """Read transient JSON facts without creating a second inventory."""
        try:
            value = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise FleetDiscoveryError("facts file is not valid JSON") from error
        if not isinstance(value, dict):
            raise FleetDiscoveryError("facts must be a JSON object")
        return value

    def _required(self, facts: dict[str, Any], name: str) -> str:
        """Return a required string fact and reject empty values."""
        value = facts.get(name)
        if not isinstance(value, str) or not value:
            raise FleetDiscoveryError(f"missing string fact: {name}")
        return value

    def _prefix(self, facts: dict[str, Any]) -> int:
        """Return the validated CIDR prefix from transient facts."""
        value = facts.get("prefix_length")
        if not isinstance(value, int) or not 1 <= value <= 32:
            raise FleetDiscoveryError("prefix_length must be between 1 and 32")
        return value
