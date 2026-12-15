"""Tests for singleton candidate exclusion rules."""

from hanix.candidate import CandidateFilter, NodeCandidate


class TestCandidateFilter:
    """Verify every safety exclusion and deterministic output."""

    def test_only_fully_eligible_node_remains(self) -> None:
        """Exclude stale, mismatched, maintained, resource-poor, and failed nodes."""
        valid = NodeCandidate(
            "valid", frozenset({"workers"}), True, "d", False, True, True, True, False
        )
        candidates = (
            valid,
            NodeCandidate(
                "stale",
                frozenset({"workers"}),
                False,
                "d",
                False,
                True,
                True,
                True,
                False,
            ),
            NodeCandidate(
                "digest",
                frozenset({"workers"}),
                True,
                "other",
                False,
                True,
                True,
                True,
                False,
            ),
            NodeCandidate(
                "maint",
                frozenset({"workers"}),
                True,
                "d",
                True,
                True,
                True,
                True,
                False,
            ),
            NodeCandidate(
                "resources",
                frozenset({"workers"}),
                True,
                "d",
                False,
                False,
                True,
                True,
                False,
            ),
            NodeCandidate(
                "storage",
                frozenset({"workers"}),
                True,
                "d",
                False,
                True,
                False,
                True,
                False,
            ),
            NodeCandidate(
                "deps",
                frozenset({"workers"}),
                True,
                "d",
                False,
                True,
                True,
                False,
                False,
            ),
            NodeCandidate(
                "cooldown",
                frozenset({"workers"}),
                True,
                "d",
                False,
                True,
                True,
                True,
                True,
            ),
            NodeCandidate(
                "group", frozenset({"other"}), True, "d", False, True, True, True, False
            ),
        )
        assert CandidateFilter().eligible(candidates, "workers", "d") == (valid,)
