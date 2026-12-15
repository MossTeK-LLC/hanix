"""Application endpoint and SSO capability publication rules."""

from dataclasses import dataclass
from typing import Literal

EndpointProtocol = Literal["tcp", "http", "https"]
SsoMode = Literal["none", "oidc", "saml", "proxy"]


class EndpointError(ValueError):
    """Identify an invalid or unsupported endpoint declaration."""


@dataclass(frozen=True)
class EndpointDeclaration:
    """Describe a non-secret application endpoint and its auth capability."""

    protocol: EndpointProtocol
    port: int
    bind: str
    domain: str | None = None
    serve_vip: bool = False
    sso_mode: SsoMode = "none"
    supports_sso: bool = False

    def validate(self) -> None:
        """Reject unsafe ports, missing web domains, and unsupported SSO."""
        if not 1 <= self.port <= 65535 or not self.bind:
            raise EndpointError("endpoint port and bind address are invalid")
        if self.serve_vip and (
            self.domain is None or self.protocol not in {"http", "https"}
        ):
            raise EndpointError("VIP publication requires an HTTP domain")
        if self.sso_mode != "none" and not self.supports_sso:
            raise EndpointError("endpoint does not support requested SSO")


@dataclass(frozen=True)
class PublishedEndpoint:
    """Record one endpoint published for a healthy assignment generation."""

    instance: str
    node_id: str
    generation: int
    endpoint: EndpointDeclaration


class EndpointPublisher:
    """Publish endpoints only after assignment and readiness are proven."""

    def __init__(self) -> None:
        """Initialize the local publication snapshot."""
        self._published: dict[str, PublishedEndpoint] = {}

    def publish(
        self,
        endpoint: EndpointDeclaration,
        assigned: bool,
        ready: bool,
        *,
        instance: str = "",
        node_id: str = "",
        generation: int = 1,
        liveness_valid: bool = True,
    ) -> bool:
        """Publish only a current healthy assignment with valid liveness."""
        endpoint.validate()
        if not assigned or not ready or not liveness_valid:
            return False
        if not instance or not node_id or generation < 1:
            raise EndpointError("publication identity and generation are required")
        self._published[instance] = PublishedEndpoint(
            instance, node_id, generation, endpoint
        )
        return True

    def revoke(self, instance: str, generation: int) -> bool:
        """Remove publication only when the revocation matches its generation."""
        current = self._published.get(instance)
        if current is None or current.generation != generation:
            return False
        del self._published[instance]
        return True

    def resolve(self, instance: str, generation: int) -> PublishedEndpoint | None:
        """Return a publication only when the consumer requests its generation."""
        current = self._published.get(instance)
        if current is None or current.generation != generation:
            return None
        return current
