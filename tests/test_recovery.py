"""Tests for bootstrap and recovery access boundaries."""

import pytest

from hanix.recovery import RecoveryAccess, RecoveryError, RecoveryRequest


class FakeRecoveryRunner:
    """Capture recovery commands without provisioning credentials."""

    def __init__(self) -> None:
        """Initialize command capture."""
        self.calls: list[tuple[str, ...]] = []

    def run(self, arguments: tuple[str, ...]) -> str:
        """Record a recovery command."""
        self.calls.append(arguments)
        return "provisioned"


class TestRecoveryAccess:
    """Check identity, authorization, and secret-boundary enforcement."""

    def _request(self) -> RecoveryRequest:
        """Build a complete synthetic recovery request."""
        return RecoveryRequest(
            hostname="node-a",
            host_key_fingerprint="SHA256:AbCdEf0123456789+/=",
            expected_fingerprint="SHA256:AbCdEf0123456789+/=",
            credential_path="/run/secrets/bootstrap",
            console_recovery=True,
            authorized=True,
        )

    def test_provisions_without_returning_private_material(self) -> None:
        """Provision authorized recovery access with a runtime credential path."""
        runner = FakeRecoveryRunner()
        result = RecoveryAccess(runner).provision(self._request())
        assert result.credential_path == "/run/secrets/bootstrap"
        assert "private" not in repr(result).lower()
        assert runner.calls == [
            (
                "hanix-bootstrap",
                "--credential-file",
                "/run/secrets/bootstrap",
                "--recovery-console",
            )
        ]

    @pytest.mark.parametrize("field", ["authorized", "console_recovery"])
    def test_rejects_unsafe_recovery(self, field: str) -> None:
        """Reject unauthorized enrollment and loss of local recovery."""
        request = self._request()
        request = request.__class__(**{**request.__dict__, field: False})
        with pytest.raises(RecoveryError):
            RecoveryAccess(FakeRecoveryRunner()).provision(request)

    def test_rejects_host_key_mismatch(self) -> None:
        """Reject a host whose identity was not verified out of band."""
        request = self._request().__class__(
            **{**self._request().__dict__, "expected_fingerprint": "SHA256:Other"}
        )
        with pytest.raises(RecoveryError):
            RecoveryAccess(FakeRecoveryRunner()).provision(request)
