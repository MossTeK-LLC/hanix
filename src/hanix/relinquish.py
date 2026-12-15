"""Authenticated, generation-bound ownership release proofs."""

from dataclasses import dataclass

from hanix.systemd import SystemdAdapter


@dataclass(frozen=True)
class ReleaseProof:
    """Prove that one session stopped every assigned unit."""

    instance: str
    node_id: str
    session_id: str
    generation: int


class Relinquisher:
    """Stop and verify an assignment before allowing controlled migration."""

    def __init__(self, node_id: str, session_id: str, systemd: SystemdAdapter) -> None:
        """Store the authenticated agent identity and unit boundary."""
        self._node_id = node_id
        self._session_id = session_id
        self._systemd = systemd

    async def release(
        self, instance: str, generation: int, session_id: str, units: tuple[str, ...]
    ) -> ReleaseProof | None:
        """Return proof only after a matching session verifies every unit stopped."""
        if generation < 1 or session_id != self._session_id:
            return None
        for unit in units:
            await self._systemd.stop(unit)
        states = [await self._systemd.state(unit) for unit in units]
        if any(state.active not in {"inactive", "failed"} for state in states):
            return None
        return ReleaseProof(instance, self._node_id, session_id, generation)
