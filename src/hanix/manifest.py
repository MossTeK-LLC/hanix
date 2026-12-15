"""Desired and installed application manifest boundaries."""

from dataclasses import dataclass


class ManifestError(ValueError):
    """Identify invalid manifest versions or secret-bearing metadata."""


@dataclass(frozen=True)
class ApplicationManifest:
    """Describe one non-secret desired or installed application instance."""

    instance_id: str
    app_id: str
    version: str
    spec_digest: str
    required_units: tuple[str, ...]
    eligible_nodes: tuple[str, ...]

    def validate(self) -> None:
        """Reject incomplete identity or empty effective specification metadata."""
        if not all((self.instance_id, self.app_id, self.version, self.spec_digest)):
            raise ManifestError("application manifest identity and digest are required")
        if any(
            "secret" in unit.lower() or "token" in unit.lower()
            for unit in self.required_units
        ):
            raise ManifestError("application manifest must not contain secrets")


@dataclass(frozen=True)
class FleetManifest:
    """Expose desired applications and their node eligibility."""

    revision: str
    applications: tuple[ApplicationManifest, ...]

    def validate(self) -> None:
        """Validate each desired application manifest."""
        if not self.revision:
            raise ManifestError("fleet revision is required")
        for application in self.applications:
            application.validate()


class InstalledManifest:
    """Compare locally installed application specs with desired state."""

    def __init__(self, applications: tuple[ApplicationManifest, ...]) -> None:
        """Index validated locally installed applications by instance ID."""
        for application in applications:
            application.validate()
        self._applications = {
            application.instance_id: application for application in applications
        }

    def compatible(self, desired: ApplicationManifest) -> bool:
        """Return true only when installed digest and version match desired state."""
        installed = self._applications.get(desired.instance_id)
        return installed is not None and (
            installed.version == desired.version
            and installed.spec_digest == desired.spec_digest
        )
