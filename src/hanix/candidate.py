"""Resource and safety filtering for singleton placement candidates."""

from dataclasses import dataclass


@dataclass(frozen=True)
class NodeCandidate:
    """Describe observed node eligibility facts for one application."""

    node_id: str
    groups: frozenset[str]
    session_fresh: bool
    installed_digest: str
    maintenance: bool
    resources_available: bool
    storage_ready: bool
    dependencies_ready: bool
    cooldown_active: bool


class CandidateFilter:
    """Return only nodes that satisfy every placement safety condition."""

    def eligible(
        self,
        candidates: tuple[NodeCandidate, ...],
        required_group: str,
        required_digest: str,
    ) -> tuple[NodeCandidate, ...]:
        """Filter stale, incompatible, unsafe, and cooling-down nodes."""
        return tuple(
            sorted(
                (
                    candidate
                    for candidate in candidates
                    if required_group in candidate.groups
                    and candidate.session_fresh
                    and candidate.installed_digest == required_digest
                    and not candidate.maintenance
                    and candidate.resources_available
                    and candidate.storage_ready
                    and candidate.dependencies_ready
                    and not candidate.cooldown_active
                ),
                key=lambda candidate: candidate.node_id,
            )
        )
