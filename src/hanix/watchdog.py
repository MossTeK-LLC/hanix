"""Fail-closed local ownership renewal and watchdog behavior."""

import time
from collections.abc import Callable

from hanix.systemd import SystemdAdapter


class OwnershipWatchdog:
    """Renew ownership only before a deadline and stop units on loss."""

    def __init__(
        self,
        systemd: SystemdAdapter,
        units: tuple[str, ...],
        *,
        clock: Callable[[], float] = time.monotonic,
        safety_margin: float = 2.0,
    ) -> None:
        """Store the local stop boundary and authorized unit graph."""
        if safety_margin <= 0:
            raise ValueError("safety margin must be positive")
        self._systemd = systemd
        self._units = units
        self._clock = clock
        self._safety_margin = safety_margin
        self._deadline = 0.0
        self._stopped = False

    def renew(self, lease_expires_at: float) -> None:
        """Accept a lease renewal only when local safety time remains."""
        deadline = lease_expires_at - self._safety_margin
        if deadline <= self._clock():
            raise RuntimeError("lease renewal arrived after local safety deadline")
        self._deadline = deadline
        self._stopped = False

    async def enforce(self, permission_valid: bool) -> bool:
        """Stop every owned unit when permission or the local deadline is lost."""
        if permission_valid and self._clock() < self._deadline:
            return False
        if self._stopped:
            return True
        for unit in reversed(self._units):
            await self._systemd.stop(unit)
        self._stopped = True
        return True
