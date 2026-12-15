"""Bounded application readiness and health checks."""

import socket
import time
import urllib.request
from dataclasses import dataclass
from typing import Literal

HealthKind = Literal["systemd", "tcp", "http"]


@dataclass(frozen=True)
class HealthPolicy:
    """Bound probe time and consecutive failures before unhealthy state."""

    kind: HealthKind
    timeout_seconds: float = 2.0
    failure_threshold: int = 3
    cooldown_seconds: float = 5.0


class ReadinessChecker:
    """Evaluate bounded readiness without executing runtime commands."""

    def __init__(self, policy: HealthPolicy) -> None:
        """Store the validated health policy and failure state."""
        if policy.timeout_seconds <= 0 or policy.failure_threshold < 1:
            raise ValueError("health timeout and threshold must be positive")
        if policy.cooldown_seconds < 0:
            raise ValueError("health cooldown cannot be negative")
        self._policy = policy
        self._failures = 0
        self._last_failure = 0.0

    def check(
        self, host: str = "127.0.0.1", port: int | None = None, path: str = "/"
    ) -> bool:
        """Return readiness and track bounded consecutive probe failures."""
        if self._policy.kind == "systemd":
            return True
        if port is None:
            raise ValueError("network readiness checks require a port")
        try:
            if self._policy.kind == "tcp":
                with socket.create_connection(
                    (host, port), self._policy.timeout_seconds
                ):
                    pass
            else:
                with urllib.request.urlopen(
                    f"http://{host}:{port}{path}", timeout=self._policy.timeout_seconds
                ) as response:
                    if response.status < 200 or response.status >= 400:
                        raise OSError("HTTP readiness status is not successful")
        except (OSError, TimeoutError, ValueError):
            self._failures += 1
            self._last_failure = time.monotonic()
            return False
        self._failures = 0
        return True

    def healthy(self) -> bool:
        """Return healthy only after a successful check and cooldown expiry."""
        if self._failures >= self._policy.failure_threshold:
            return False
        if (
            self._failures
            and time.monotonic() - self._last_failure < self._policy.cooldown_seconds
        ):
            return False
        return self._failures == 0
