"""Safe application storage declarations and ownership validation."""

from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Literal, Protocol

StorageMode = Literal["local", "shared", "ephemeral", "external"]


class StorageError(ValueError):
    """Identify an unsafe path or conflicting volume declaration."""


class StorageProvider(Protocol):
    """Define provider facts core requires without storage internals."""

    @property
    def name(self) -> str:
        """Return the stable provider name."""

    def available(self, volume_id: str) -> bool:
        """Return whether a declared volume is currently available."""

    def ownership_verified(self, volume_id: str, owner: str) -> bool:
        """Return whether ownership safety is verified for one volume."""


@dataclass(frozen=True)
class ProviderStatus:
    """Describe provider availability and ownership facts for core decisions."""

    name: str
    shared: bool
    available: bool
    ownership_verified: bool


class StorageBoundary:
    """Evaluate storage requirements without requiring a storage daemon."""

    def can_start(
        self, volume: "VolumeDeclaration", status: ProviderStatus | None
    ) -> bool:
        """Allow local declarations or healthy matching provider status."""
        volume.validate()
        if volume.mode in {"ephemeral", "local"}:
            return status is None or status.available
        return (
            status is not None
            and status.name == volume.provider
            and status.available
            and (volume.owner is None or status.ownership_verified)
        )


@dataclass(frozen=True)
class ZfsDatasetDeclaration:
    """Describe one application dataset and its non-destructive safeguards."""

    pool: str
    dataset: str
    mount_path: str
    compression: str = "lz4"
    dedup: str = "off"
    quota_bytes: int | None = None
    uid: int = 0
    gid: int = 0
    existing: bool = False
    discovered: bool = False

    def validate(self) -> None:
        """Reject unsafe names, settings, ownership, and undiscovered data."""
        path = PurePosixPath(self.mount_path)
        if not self.pool or not self.dataset or "/" in self.pool:
            raise StorageError("ZFS pool and dataset names are required")
        if not path.is_absolute() or ".." in path.parts:
            raise StorageError("ZFS mount path must be absolute and traversal-free")
        if self.compression not in {"lz4", "zstd", "off"} or self.dedup != "off":
            raise StorageError("ZFS compression or deduplication policy is unsafe")
        if self.quota_bytes is not None and self.quota_bytes < 1:
            raise StorageError("ZFS quota must be positive")
        if self.uid < 0 or self.gid < 0:
            raise StorageError("ZFS ownership IDs must be non-negative")
        if self.existing and not self.discovered:
            raise StorageError("existing ZFS data must be discovered before use")


class ZfsLayout:
    """Validate independent per-application ZFS datasets."""

    def validate(self, datasets: tuple[ZfsDatasetDeclaration, ...]) -> None:
        """Reject duplicate datasets and every unsafe dataset declaration."""
        seen: set[tuple[str, str]] = set()
        for dataset in datasets:
            dataset.validate()
            identity = (dataset.pool, dataset.dataset)
            if identity in seen:
                raise StorageError("ZFS dataset declarations must be unique")
            seen.add(identity)


@dataclass(frozen=True)
class MountObservation:
    """Capture authoritative facts needed to verify a local volume."""

    mount_path: str
    source: str
    filesystem: str
    writable: bool
    dataset_exists: bool


class LocalVolumeVerifier:
    """Require an expected ZFS dataset mount before local app startup."""

    def verify(
        self,
        volume: "VolumeDeclaration",
        expected_dataset: str,
        observation: MountObservation | None,
    ) -> bool:
        """Reject missing, wrong, read-only, or non-ZFS mounts."""
        volume.validate()
        if volume.mode != "local" or observation is None:
            return False
        return (
            observation.mount_path == volume.mount_path
            and observation.source == expected_dataset
            and observation.filesystem == "zfs"
            and observation.writable
            and observation.dataset_exists
        )


@dataclass(frozen=True)
class SharedMountObservation:
    """Capture the mount facts and provider marker for a shared volume."""

    mount_path: str
    source: str
    filesystem: str
    writable: bool
    marker: str | None


class SharedMountVerifier:
    """Require an expected NFSv4 mount and marker before service startup."""

    def verify(
        self,
        volume: "VolumeDeclaration",
        expected_source: str,
        marker: str,
        observation: SharedMountObservation | None,
    ) -> bool:
        """Reject absent, wrong, read-only, soft, or unmarked shared mounts."""
        volume.validate()
        if volume.mode != "shared" or observation is None:
            return False
        return (
            observation.mount_path == volume.mount_path
            and observation.source == expected_source
            and observation.filesystem in {"nfs", "nfs4"}
            and observation.writable
            and observation.marker == marker
        )


@dataclass(frozen=True)
class VolumeDeclaration:
    """Describe one volume without deriving paths from runtime data."""

    volume_id: str
    mount_path: str
    mode: StorageMode
    provider: str | None = None
    owner: str | None = None

    def validate(self) -> None:
        """Reject relative, traversal, and incomplete external volume metadata."""
        path = PurePosixPath(self.mount_path)
        if not self.volume_id or not path.is_absolute() or ".." in path.parts:
            raise StorageError("volume ID and safe absolute mount path are required")
        if self.mode == "external" and not self.provider:
            raise StorageError("external volumes require a provider")


class StorageValidator:
    """Validate ownership uniqueness across application volume declarations."""

    def validate(self, volumes: tuple[VolumeDeclaration, ...]) -> None:
        """Reject invalid declarations and duplicate volume ownership."""
        owners: dict[str, str] = {}
        for volume in volumes:
            volume.validate()
            if volume.owner is None:
                continue
            prior = owners.get(volume.volume_id)
            if prior is not None and prior != volume.owner:
                raise StorageError("volume ownership conflicts")
            owners[volume.volume_id] = volume.owner
