"""Tests for safe application storage declarations."""

import pytest

from hanix.storage import (
    LocalVolumeVerifier,
    MountObservation,
    ProviderStatus,
    SharedMountObservation,
    SharedMountVerifier,
    StorageBoundary,
    StorageError,
    StorageValidator,
    VolumeDeclaration,
    ZfsDatasetDeclaration,
    ZfsLayout,
)


class TestStorageValidator:
    """Verify safe paths, external providers, and ownership conflicts."""

    def test_valid_shared_volume(self) -> None:
        """Accept a shared volume with explicit provider and owner."""
        StorageValidator().validate(
            (VolumeDeclaration("data", "/srv/app/data", "shared", "nfs", "app"),)
        )

    def test_invalid_path_and_conflict_rejected(self) -> None:
        """Reject traversal paths and two owners for one volume."""
        with pytest.raises(StorageError, match="absolute"):
            VolumeDeclaration("data", "relative", "local").validate()
        with pytest.raises(StorageError, match="conflicts"):
            StorageValidator().validate(
                (
                    VolumeDeclaration("data", "/srv/data", "local", owner="a"),
                    VolumeDeclaration("data", "/srv/data", "local", owner="b"),
                )
            )

    def test_core_storage_boundary_has_no_mandatory_provider(self) -> None:
        """Permit local storage and block unavailable shared storage."""
        boundary = StorageBoundary()
        local = VolumeDeclaration("cache", "/var/lib/cache", "local")
        shared = VolumeDeclaration("data", "/srv/data", "shared", "nfs", "web")
        assert boundary.can_start(local, None)
        assert not boundary.can_start(shared, None)
        assert boundary.can_start(shared, ProviderStatus("nfs", True, True, True))
        assert not boundary.can_start(shared, ProviderStatus("nfs", True, False, True))

    def test_zfs_layout_requires_safe_settings_and_discovery(self) -> None:
        """Accept independent datasets and reject destructive defaults."""
        valid = ZfsDatasetDeclaration(
            "tank", "apps/web", "/srv/web", uid=1000, gid=1000
        )
        ZfsLayout().validate((valid,))
        with pytest.raises(StorageError, match="deduplication"):
            ZfsLayout().validate(
                (ZfsDatasetDeclaration("tank", "apps/db", "/srv/db", dedup="on"),)
            )
        with pytest.raises(StorageError, match="discovered"):
            ZfsLayout().validate(
                (ZfsDatasetDeclaration("tank", "apps/old", "/srv/old", existing=True),)
            )

    def test_local_volume_requires_matching_mounted_dataset(self) -> None:
        """Reject absent or wrong mounts instead of a fallback directory."""
        volume = VolumeDeclaration("data", "/srv/web", "local")
        verifier = LocalVolumeVerifier()
        assert not verifier.verify(volume, "tank/apps/web", None)
        assert not verifier.verify(
            volume,
            "tank/apps/web",
            MountObservation("/srv/web", "tank/other", "zfs", True, True),
        )
        assert verifier.verify(
            volume,
            "tank/apps/web",
            MountObservation("/srv/web", "tank/apps/web", "zfs", True, True),
        )

    def test_shared_mount_requires_nfs_identity_and_marker(self) -> None:
        """Block service startup when the provider mount is absent or wrong."""
        volume = VolumeDeclaration("data", "/srv/web", "shared", "nfs", "web")
        verifier = SharedMountVerifier()
        assert not verifier.verify(volume, "server:/", "hanix:web", None)
        assert not verifier.verify(
            volume,
            "server:/",
            "hanix:web",
            SharedMountObservation(
                "/srv/web", "local:/srv/web", "ext4", True, "hanix:web"
            ),
        )
        assert verifier.verify(
            volume,
            "server:/",
            "hanix:web",
            SharedMountObservation("/srv/web", "server:/", "nfs4", True, "hanix:web"),
        )
