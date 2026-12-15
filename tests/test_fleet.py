"""Tests for safe deterministic fleet source discovery."""

from pathlib import Path

import pytest

from hanix.fleet import FleetDiscoveryError, NodeDiscovery, TemplateInitializer


class TestNodeDiscovery:
    """Checks accepted and rejected node descriptor paths."""

    def test_discovers_sorted_nix_nodes(self, tmp_path: Path) -> None:
        """Return only valid Nix descriptors in stable order."""
        (tmp_path / "zeta.nix").touch()
        (tmp_path / "alpha.nix").touch()
        (tmp_path / "README.md").touch()
        assert NodeDiscovery().discover(tmp_path) == ("alpha", "zeta")

    def test_rejects_invalid_names(self, tmp_path: Path) -> None:
        """Reject names that cannot safely become configuration identifiers."""
        (tmp_path / "bad_name.nix").touch()
        with pytest.raises(FleetDiscoveryError):
            NodeDiscovery().discover(tmp_path)


class TestTemplateInitializer:
    """Checks safe template export behavior."""

    def test_exports_to_empty_directory(self, tmp_path: Path) -> None:
        """Copy the template into a new destination."""
        source = tmp_path / "source"
        source.mkdir()
        (source / "flake.nix").write_text("template")
        destination = tmp_path / "fleet"
        files = TemplateInitializer(source).initialize(destination)
        assert files == (Path("flake.nix"),)
        assert (destination / "flake.nix").read_text() == "template"

    def test_refuses_non_empty_directory(self, tmp_path: Path) -> None:
        """Refuse to overwrite administrator files."""
        source = tmp_path / "source"
        source.mkdir()
        (source / "flake.nix").touch()
        destination = tmp_path / "fleet"
        destination.mkdir()
        (destination / "keep").touch()
        with pytest.raises(FleetDiscoveryError):
            TemplateInitializer(source).initialize(destination)

    def test_dry_run_does_not_write(self, tmp_path: Path) -> None:
        """Report planned files without creating the destination."""
        source = tmp_path / "source"
        source.mkdir()
        (source / "flake.nix").touch()
        destination = tmp_path / "fleet"
        assert TemplateInitializer(source).initialize(destination, dry_run=True)
        assert not destination.exists()
