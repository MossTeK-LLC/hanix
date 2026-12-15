"""Read-only structured hardware and host-fact discovery."""

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, cast


class HardwareDiscoveryError(RuntimeError):
    """Identify missing or malformed facts needed for enrollment planning."""


class CommandRunner(Protocol):
    """Define the bounded command boundary used by hardware discovery."""

    def run(self, arguments: tuple[str, ...]) -> str:
        """Run a fixed command and return its standard output."""


class SystemCommandRunner:
    """Execute read-only system commands with a bounded timeout."""

    def __init__(self, timeout: float = 5.0) -> None:
        """Store the maximum duration allowed for each discovery command."""
        self._timeout = timeout

    def run(self, arguments: tuple[str, ...]) -> str:
        """Run one argument-array command without invoking a shell."""
        try:
            result = subprocess.run(
                arguments,
                check=True,
                capture_output=True,
                text=True,
                timeout=self._timeout,
            )
        except (OSError, subprocess.SubprocessError) as error:
            raise HardwareDiscoveryError(
                f"hardware command failed: {arguments[0]}"
            ) from error
        return result.stdout


@dataclass(frozen=True)
class DiskFact:
    """Describe a discovered disk without selecting it for installation."""

    path: str
    serial: str | None
    size_bytes: int
    kind: str
    mounts: tuple[str, ...]


@dataclass(frozen=True)
class HardwareFacts:
    """Hold normalized read-only facts used by enrollment planning."""

    architecture: str
    uefi: bool
    disks: tuple[DiskFact, ...]
    mounts: tuple[str, ...]
    interfaces: tuple[str, ...]
    initrd_drivers: tuple[str, ...]


class HardwareDiscovery:
    """Collect and normalize hardware facts without changing host state."""

    def __init__(
        self,
        runner: CommandRunner,
        efi_path: Path = Path("/sys/firmware/efi"),
    ) -> None:
        """Store command and filesystem dependencies for discovery."""
        self._runner = runner
        self._efi_path = efi_path

    def collect(self) -> HardwareFacts:
        """Collect required facts and reject an incomplete inventory."""
        architecture = self._runner.run(("uname", "-m")).strip()
        disks = self._disks(
            self._runner.run(
                (
                    "lsblk",
                    "--json",
                    "--bytes",
                    "--output",
                    "PATH,SERIAL,SIZE,TYPE,MOUNTPOINTS",
                )
            )
        )
        mounts = self._mounts(
            self._runner.run(("findmnt", "--json", "--output", "TARGET,SOURCE,FSTYPE"))
        )
        interfaces = self._interfaces(
            self._runner.run(("ip", "--json", "link", "show"))
        )
        initrd_drivers = self._initrd_drivers()
        if not architecture or not disks or not interfaces:
            raise HardwareDiscoveryError(
                "architecture, disks, and network interfaces are required"
            )
        return HardwareFacts(
            architecture=architecture,
            uefi=self._efi_path.exists(),
            disks=disks,
            mounts=mounts,
            interfaces=interfaces,
            initrd_drivers=initrd_drivers,
        )

    def _disks(self, output: str) -> tuple[DiskFact, ...]:
        """Normalize lsblk JSON into stable disk facts."""
        payload = cast(dict[str, object], json.loads(output))
        blockdevices = cast(list[dict[str, object]], payload.get("blockdevices", []))
        facts: list[DiskFact] = []
        for device in blockdevices:
            path = device.get("path")
            size = device.get("size")
            kind = device.get("type")
            if (
                not isinstance(path, str)
                or not isinstance(size, int)
                or not isinstance(kind, str)
            ):
                continue
            raw_mounts = device.get("mountpoints", [])
            mounts = tuple(
                item for item in cast(list[object], raw_mounts) if isinstance(item, str)
            )
            serial = device.get("serial")
            facts.append(
                DiskFact(
                    path,
                    serial if isinstance(serial, str) else None,
                    size,
                    kind,
                    mounts,
                )
            )
        return tuple(sorted(facts, key=lambda fact: fact.path))

    def _mounts(self, output: str) -> tuple[str, ...]:
        """Normalize findmnt JSON into sorted mount targets."""
        payload = cast(dict[str, object], json.loads(output))
        filesystems = cast(list[dict[str, object]], payload.get("filesystems", []))
        targets = [
            item["target"]
            for item in filesystems
            if isinstance(item.get("target"), str)
        ]
        return tuple(sorted(cast(list[str], targets)))

    def _interfaces(self, output: str) -> tuple[str, ...]:
        """Normalize ip JSON into non-loopback interface names."""
        devices = cast(list[dict[str, object]], json.loads(output))
        names = [
            item["ifname"] for item in devices if item.get("ifname") not in {"lo", None}
        ]
        return tuple(
            sorted(cast(list[str], [name for name in names if isinstance(name, str)]))
        )

    def _initrd_drivers(self) -> tuple[str, ...]:
        """Read loaded kernel modules as conservative initrd hints."""
        output = self._runner.run(("lsmod",))
        names = [line.split()[0] for line in output.splitlines()[1:] if line.split()]
        return tuple(sorted(set(names)))
