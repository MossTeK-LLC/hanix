"""Versioned identity contract for independently authored HaNix applications."""

from dataclasses import dataclass


class ApplicationContractError(ValueError):
    """Identify an incompatible or incomplete application contract."""


@dataclass(frozen=True)
class ApplicationContract:
    """Describe one application export without app-specific core behavior."""

    schema_version: int
    app_id: str
    instance_id: str
    version: str
    systems: tuple[str, ...]
    capabilities: frozenset[str]

    def validate(self, supported_schema: int = 1) -> None:
        """Reject unsupported schemas, unstable identities, and empty exports."""
        if self.schema_version != supported_schema:
            raise ApplicationContractError("unsupported application schema version")
        if not self.app_id or not self.instance_id or not self.version:
            raise ApplicationContractError(
                "application identities and version are required"
            )
        if not self.systems or any("/" in system for system in self.systems):
            raise ApplicationContractError("application must declare supported systems")
