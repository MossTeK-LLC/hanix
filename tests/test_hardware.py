"""Tests for normalized read-only hardware discovery."""

from pathlib import Path

import pytest

from hanix.hardware import HardwareDiscovery, HardwareDiscoveryError


class FakeRunner:
    """Return fixture command output without touching host hardware."""

    def __init__(self, responses: dict[tuple[str, ...], str]) -> None:
        """Store deterministic command responses."""
        self._responses = responses

    def run(self, arguments: tuple[str, ...]) -> str:
        """Return the response for one fixed command."""
        return self._responses[arguments]


class TestHardwareDiscovery:
    """Check normalized facts and incomplete-inventory rejection."""

    def test_collects_structured_facts(self, tmp_path: Path) -> None:
        """Normalize fixture output without disk writes or unstable paths."""
        responses = {
            ("uname", "-m"): "x86_64\n",
            (
                "lsblk",
                "--json",
                "--bytes",
                "--output",
                "PATH,SERIAL,SIZE,TYPE,MOUNTPOINTS",
            ): (
                '{"blockdevices":[{"path":"/dev/disk/by-id/wwn-1",'
                '"serial":"s1","size":100,"type":"disk",'
                '"mountpoints":[null]}]}'
            ),
            (
                "findmnt",
                "--json",
                "--output",
                "TARGET,SOURCE,FSTYPE",
            ): '{"filesystems":[{"target":"/","source":"zroot","fstype":"zfs"}]}',
            ("ip", "--json", "link", "show"): '[{"ifname":"lo"},{"ifname":"enp1s0"}]',
            ("lsmod",): "Module Size Used by\nzfs 1 0\n",
        }
        facts = HardwareDiscovery(FakeRunner(responses), tmp_path).collect()
        assert facts.architecture == "x86_64"
        assert facts.disks[0].path == "/dev/disk/by-id/wwn-1"
        assert facts.interfaces == ("enp1s0",)
        assert facts.initrd_drivers == ("zfs",)

    def test_missing_facts_block_collection(self, tmp_path: Path) -> None:
        """Reject an inventory with no stable disk candidates."""
        responses = {
            ("uname", "-m"): "x86_64\n",
            (
                "lsblk",
                "--json",
                "--bytes",
                "--output",
                "PATH,SERIAL,SIZE,TYPE,MOUNTPOINTS",
            ): '{"blockdevices":[]}',
            (
                "findmnt",
                "--json",
                "--output",
                "TARGET,SOURCE,FSTYPE",
            ): '{"filesystems":[]}',
            ("ip", "--json", "link", "show"): '[{"ifname":"lo"}]',
            ("lsmod",): "Module Size Used by\n",
        }
        with pytest.raises(HardwareDiscoveryError):
            HardwareDiscovery(FakeRunner(responses), tmp_path).collect()
