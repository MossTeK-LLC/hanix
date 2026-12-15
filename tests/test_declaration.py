"""Tests for complete safe node declaration rendering."""

import pytest

from hanix.declaration import (
    DeclarationError,
    NodeDeclarationInput,
    NodeDeclarationRenderer,
)


class TestNodeDeclarationRenderer:
    """Check pure descriptor output and input rejection."""

    def test_renders_complete_descriptor(self) -> None:
        """Render profile, host, storage, drivers, and state version fields."""
        node = NodeDeclarationInput(
            hostname="node-one",
            role="slave",
            groups=("slaves", "workload"),
            system="x86_64-linux",
            hardware_profile="uefi-zfs",
            host_id="DEADBEEF",
            root_dataset="zroot/root/node-one",
            boot_partition="/dev/disk/by-id/wwn-boot",
            initrd_drivers=("ahci", "zfs"),
            state_version="24.11",
        )
        output = NodeDeclarationRenderer().render(node)
        assert 'hardwareProfile = "uefi-zfs";' in output
        assert 'networking.hostId = "deadbeef";' in output
        assert 'fileSystems."/".device = "zroot/root/node-one";' in output
        assert "hardware-configuration.nix" not in output

    def test_escapes_special_values(self) -> None:
        """Escape quotes and backslashes instead of producing executable syntax."""
        node = NodeDeclarationInput(
            hostname="node-one",
            role="master",
            groups=("masters", "workload\\quoted"),
            system="x86_64-linux",
            hardware_profile="uefi-zfs",
            host_id="deadbeef",
            root_dataset='zroot/root/quoted"name',
            boot_partition="/dev/disk/by-id/wwn-boot",
            initrd_drivers=(),
            state_version="24.11",
        )
        output = NodeDeclarationRenderer().render(node)
        assert "workload\\\\quoted" in output
        assert 'quoted\\"name' in output

    def test_rejects_missing_stable_boot_path(self) -> None:
        """Reject a declaration that would depend on an unstable disk path."""
        node = NodeDeclarationInput(
            hostname="node-one",
            role="slave",
            groups=("slaves",),
            system="x86_64-linux",
            hardware_profile="uefi-zfs",
            host_id="deadbeef",
            root_dataset="zroot/root/node-one",
            boot_partition="/dev/sda1",
            initrd_drivers=(),
            state_version="24.11",
        )
        with pytest.raises(DeclarationError):
            NodeDeclarationRenderer().render(node)
