"""Bootstrap and recovery access boundaries."""

import re
from dataclasses import dataclass
from typing import Protocol


class RecoveryError(RuntimeError):
    """Identify a recovery operation that cannot be safely performed."""


class RecoveryRunner(Protocol):
    """Define the external command boundary for recovery setup."""

    def run(self, arguments: tuple[str, ...]) -> str:
        """Run a recovery command and return its output."""


@dataclass(frozen=True)
class RecoveryRequest:
    """Describe authorized bootstrap and host-key verification inputs."""

    hostname: str
    host_key_fingerprint: str
    expected_fingerprint: str
    credential_path: str
    console_recovery: bool
    authorized: bool


@dataclass(frozen=True)
class RecoveryResult:
    """Report recovery setup without exposing credentials."""

    hostname: str
    credential_path: str
    host_key_fingerprint: str
    command: tuple[str, ...]


class RecoveryAccess:
    """Verify host identity and install minimal bootstrap access."""

    _fingerprint = re.compile(r"^SHA256:[A-Za-z0-9+/]+={0,2}$")

    def __init__(self, runner: RecoveryRunner) -> None:
        """Store the injected recovery command runner."""
        self._runner = runner

    def provision(self, request: RecoveryRequest) -> RecoveryResult:
        """Provision recovery access only after identity and authorization checks."""
        self._validate(request)
        command = (
            "hanix-bootstrap",
            "--credential-file",
            request.credential_path,
            "--recovery-console",
        )
        self._runner.run(command)
        return RecoveryResult(
            request.hostname,
            request.credential_path,
            request.host_key_fingerprint,
            command,
        )

    def _validate(self, request: RecoveryRequest) -> None:
        """Reject mismatched identity, missing console, or unsafe authorization."""
        if not request.authorized:
            raise RecoveryError("recovery provisioning requires explicit authorization")
        if not request.console_recovery:
            raise RecoveryError("local console recovery must remain available")
        if not request.credential_path.startswith("/run/"):
            raise RecoveryError("bootstrap credentials must remain outside the store")
        if not self._fingerprint.fullmatch(request.host_key_fingerprint):
            raise RecoveryError(
                "host key fingerprint is not a valid SHA256 fingerprint"
            )
        if request.host_key_fingerprint != request.expected_fingerprint:
            raise RecoveryError(
                "host key fingerprint does not match out-of-band identity"
            )
