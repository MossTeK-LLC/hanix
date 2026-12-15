"""Tests for deterministic resource-aware candidate ranking."""

from hanix.candidate import NodeCandidate
from hanix.ranking import CandidateRanker, NodeCapacity


def candidate(node_id: str) -> NodeCandidate:
    """Create an eligible candidate for ranking tests."""
    return NodeCandidate(
        node_id, frozenset({"workers"}), True, "d", False, True, True, True, False
    )


class TestCandidateRanker:
    """Verify constraints, reservations, scores, and tie-breaking."""

    def test_minimum_constraints_reservations_and_stable_order(self) -> None:
        """Prefer remaining capacity and break exact ties by node ID."""
        candidates = (
            candidate("z"),
            candidate("a"),
            candidate("low"),
            candidate("reserved"),
        )
        capacities = {
            "z": NodeCapacity(8, 20),
            "a": NodeCapacity(8, 20),
            "low": NodeCapacity(3, 20),
            "reserved": NodeCapacity(20, 20, 16, 15),
        }
        ranked = CandidateRanker().rank(candidates, capacities, 4, 5)
        assert tuple(item.node_id for item in ranked) == ("a", "z", "reserved")
