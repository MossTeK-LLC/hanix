"""Tests for safe deterministic fleet source discovery."""

from pathlib import Path

import pytest

from hanix.fleet import (
    FleetDiscoveryError,
    FleetHydrator,
    NodeDiscovery,
    TemplateInitializer,
)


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


class TestFleetHydrator:
    """Check native node generation and secret redaction."""

    def test_writes_node_declaration_without_private_key(self, tmp_path: Path) -> None:
        """Write all public facts while excluding bootstrap credentials."""
        facts = tmp_path / "facts.json"
        facts.write_text(
            '{"hostname":"master-01","role":"master","groups":[],"address":"192.0.2.10",'
            '"prefix_length":24,"interface":"eth0","gateway":"192.0.2.1",'
            '"dns":["192.0.2.1"],"vip":"192.0.2.20","disk":"disk-a",'
            '"host_id":"deadbeef","admin_key":"ssh-ed25519 AAAA",'
            '"node_age_recipient":"age1node","recovery_age_recipient":"age1recovery"}'
        )
        declaration = FleetHydrator().hydrate(tmp_path / "fleet", facts)
        content = declaration.read_text()
        assert 'networking.hostName = "master-01"' in content
        assert "admin_key" not in content
        assert "ssh-ed25519 AAAA" in content
        assert "192.0.2.20" in content

    def test_requires_bootstrap_facts(self, tmp_path: Path) -> None:
        """Reject incomplete enrollment input before writing a node."""
        facts = tmp_path / "facts.json"
        facts.write_text('{"hostname":"slave-01","role":"slave"}')
        with pytest.raises(FleetDiscoveryError, match="missing string fact: address"):
            FleetHydrator().hydrate(tmp_path / "fleet", facts)

    def test_generates_host_id_and_rejects_conflicting_replacement(
        self, tmp_path: Path
    ) -> None:
        """Derive a stable identity and refuse a mismatched existing node."""
        facts = tmp_path / "facts.json"
        facts.write_text(
            '{"hostname":"slave-01","role":"slave","groups":[],"address":"192.0.2.11",'
            '"prefix_length":24,"interface":"eth0","gateway":"192.0.2.1",'
            '"dns":["192.0.2.1"],"vip":"192.0.2.20","disk":"disk-b",'
            '"admin_key":"ssh-ed25519 AAAA","node_age_recipient":"age1node",'
            '"recovery_age_recipient":"age1recovery"}'
        )
        destination = tmp_path / "fleet"
        declaration = FleetHydrator().hydrate(destination, facts)
        assert "host_id" in declaration.read_text()
        declaration.write_text('networking.hostName = "other";')
        with pytest.raises(FleetDiscoveryError, match="conflicts"):
            FleetHydrator().hydrate(destination, facts)
