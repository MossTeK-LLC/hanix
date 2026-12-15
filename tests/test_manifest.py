"""Tests for desired and installed application manifests."""

import pytest

from hanix.manifest import (
    ApplicationManifest,
    FleetManifest,
    InstalledManifest,
    ManifestError,
)


class TestManifest:
    """Verify revision metadata, installed compatibility, and secret rejection."""

    def _app(self, digest: str = "digest") -> ApplicationManifest:
        """Build a deterministic application manifest fixture."""
        return ApplicationManifest(
            "example", "example.app", "1.0.0", digest, ("example.service",), ("node-a",)
        )

    def test_revision_and_digest_control_compatibility(self) -> None:
        """Prevent scheduling when the installed effective spec differs."""
        desired = self._app()
        FleetManifest("revision-a", (desired,)).validate()
        assert InstalledManifest((desired,)).compatible(desired)
        assert not InstalledManifest((self._app("other"),)).compatible(desired)

    def test_secret_metadata_is_rejected(self) -> None:
        """Reject secret-like unit metadata at the Python boundary."""
        with pytest.raises(ManifestError, match="secrets"):
            ApplicationManifest("x", "x", "1", "d", ("token.service",), ()).validate()
