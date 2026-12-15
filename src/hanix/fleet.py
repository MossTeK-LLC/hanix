"""Pure source-tree discovery for fleet node descriptors."""

import re
import shutil
from pathlib import Path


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
        if destination.is_dir() and any(destination.iterdir()):
            raise FleetDiscoveryError(
                f"refusing to overwrite non-empty directory: {destination}"
            )
        files = tuple(
            sorted(
                path.relative_to(self._source)
                for path in self._source.rglob("*")
                if path.is_file()
            )
        )
        if not dry_run:
            destination.mkdir(parents=True, exist_ok=True)
            for relative in files:
                target = destination / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(self._source / relative, target)
        return files
