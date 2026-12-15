"""Stable resource-aware ordering for eligible placement candidates."""

from dataclasses import dataclass

from hanix.candidate import NodeCandidate


@dataclass(frozen=True)
class NodeCapacity:
    """Describe schedulable capacity and already reserved resources."""

    memory_bytes: int
    cpu_percent: float
    reserved_memory_bytes: int = 0
    reserved_cpu_percent: float = 0.0

    def available(self, memory_required: int, cpu_required: float) -> bool:
        """Return whether pending reservations leave enough capacity."""
        return (
            memory_required >= 0
            and cpu_required >= 0
            and self.memory_bytes - self.reserved_memory_bytes >= memory_required
            and self.cpu_percent - self.reserved_cpu_percent >= cpu_required
        )

    def score(self) -> tuple[int, float]:
        """Return remaining memory and CPU for descending ordering."""
        return (
            self.memory_bytes - self.reserved_memory_bytes,
            self.cpu_percent - self.reserved_cpu_percent,
        )


class CandidateRanker:
    """Filter minimum resource constraints and rank deterministically."""

    def rank(
        self,
        candidates: tuple[NodeCandidate, ...],
        capacities: dict[str, NodeCapacity],
        memory_required: int,
        cpu_required: float,
    ) -> tuple[NodeCandidate, ...]:
        """Return candidates with greatest remaining capacity first."""
        eligible = (
            candidate
            for candidate in candidates
            if candidate.node_id in capacities
            and capacities[candidate.node_id].available(memory_required, cpu_required)
        )
        return tuple(
            sorted(
                eligible,
                key=lambda candidate: (
                    -capacities[candidate.node_id].score()[0],
                    -capacities[candidate.node_id].score()[1],
                    candidate.node_id,
                ),
            )
        )
