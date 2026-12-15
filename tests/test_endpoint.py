"""Tests for endpoint and SSO publication rules."""

import pytest

from hanix.endpoint import EndpointDeclaration, EndpointError, EndpointPublisher


class TestEndpointPublisher:
    """Verify safe endpoint declarations and fail-closed publication."""

    def test_ready_assigned_endpoint_publishes(self) -> None:
        """Publish only an assigned endpoint that passed readiness."""
        endpoint = EndpointDeclaration("http", 8080, "127.0.0.1", "app.test", True)
        publisher = EndpointPublisher()
        assert publisher.publish(
            endpoint, True, True, instance="app", node_id="node", generation=1
        )
        assert not publisher.publish(
            endpoint, False, True, instance="app", node_id="node", generation=2
        )
        assert not publisher.publish(
            endpoint, True, False, instance="app", node_id="node", generation=2
        )

    def test_unsupported_sso_and_non_web_vip_rejected(self) -> None:
        """Reject unsupported SSO and VIP publication for non-web protocols."""
        with pytest.raises(EndpointError, match="SSO"):
            EndpointDeclaration("https", 443, "127.0.0.1", sso_mode="oidc").validate()
        with pytest.raises(EndpointError, match="HTTP"):
            EndpointDeclaration("tcp", 80, "127.0.0.1", "app.test", True).validate()

    def test_generation_move_and_stale_revoke(self) -> None:
        """Replace an endpoint and reject stale publication removal."""
        publisher = EndpointPublisher()
        endpoint = EndpointDeclaration("http", 8080, "127.0.0.1", "app.test")
        assert publisher.publish(
            endpoint, True, True, instance="web", node_id="node-a", generation=1
        )
        assert publisher.publish(
            endpoint, True, True, instance="web", node_id="node-b", generation=2
        )
        assert publisher.resolve("web", 1) is None
        assert not publisher.revoke("web", 1)
        assert publisher.revoke("web", 2)
        assert publisher.resolve("web", 2) is None
