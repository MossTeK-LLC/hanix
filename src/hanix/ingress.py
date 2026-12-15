"""Ingress route projection from verified endpoint publications."""

from dataclasses import dataclass

from hanix.endpoint import PublishedEndpoint


@dataclass(frozen=True)
class IngressRoute:
    """Describe one current domain-to-endpoint route."""

    domain: str
    node_id: str
    generation: int
    target: str


class IngressRouteTable:
    """Keep only current generation routes and remove stale publications."""

    def __init__(self) -> None:
        """Initialize an empty route projection."""
        self._routes: dict[str, IngressRoute] = {}

    def publish(self, publication: PublishedEndpoint) -> bool:
        """Project a valid web endpoint into the route table."""
        domain = publication.endpoint.domain
        if domain is None or publication.endpoint.protocol not in {"http", "https"}:
            return False
        current = self._routes.get(publication.instance)
        if current is not None and publication.generation <= current.generation:
            return False
        self._routes[publication.instance] = IngressRoute(
            domain,
            publication.node_id,
            publication.generation,
            f"{publication.endpoint.protocol}://{publication.node_id}:{publication.endpoint.port}",
        )
        return True

    def revoke(self, instance: str, generation: int) -> bool:
        """Remove only the route matching the published generation."""
        route = self._routes.get(instance)
        if route is None or route.generation != generation:
            return False
        del self._routes[instance]
        return True

    def resolve(self, instance: str) -> IngressRoute | None:
        """Return the current route or no route for an unhealthy endpoint."""
        return self._routes.get(instance)
