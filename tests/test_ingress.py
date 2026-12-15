"""Tests for generation-safe ingress route projection."""

from hanix.endpoint import EndpointDeclaration, EndpointPublisher
from hanix.ingress import IngressRouteTable


class TestIngressRouteTable:
    """Verify route movement and stale route withdrawal."""

    def test_route_moves_and_stale_revoke_is_ignored(self) -> None:
        """Move a healthy route and remove only its current generation."""
        endpoint = EndpointDeclaration("http", 8080, "127.0.0.1", "app.test")
        publisher = EndpointPublisher()
        table = IngressRouteTable()
        publisher.publish(
            endpoint, True, True, instance="app", node_id="node-a", generation=1
        )
        first = publisher.resolve("app", 1)
        assert first is not None and table.publish(first)
        publisher.publish(
            endpoint, True, True, instance="app", node_id="node-b", generation=2
        )
        second = publisher.resolve("app", 2)
        assert second is not None and table.publish(second)
        assert table.resolve("app").node_id == "node-b"
        assert not table.publish(first)
        assert not table.revoke("app", 1)
        assert table.revoke("app", 2)
        assert table.resolve("app") is None
