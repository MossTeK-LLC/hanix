"""Tests for application effective specs and eligibility."""

import pytest

from hanix.effective import EffectiveSpecError, EligibilityResolver


class TestEligibilityResolver:
    """Verify deterministic merging, conflicts, and node filtering."""

    def test_digest_and_eligible_groups_are_deterministic(self) -> None:
        """Compute one digest and select only enabled matching nodes."""
        resolver = EligibilityResolver()
        spec = resolver.effective("example", ({"groups": ["heavy"], "port": 80},))
        assert len(spec.digest) == 64
        assert resolver.eligible(
            spec,
            (
                {"id": "a", "enabled": True, "groups": ["heavy", "web"]},
                {"id": "b", "enabled": True, "groups": ["web"]},
                {"id": "c", "enabled": False, "groups": ["heavy"]},
            ),
        ) == ("a",)

    def test_conflicting_or_secret_declarations_rejected(self) -> None:
        """Reject mismatched shared settings and secret material."""
        resolver = EligibilityResolver()
        with pytest.raises(EffectiveSpecError, match="conflict"):
            resolver.effective("example", ({"port": 80}, {"port": 81}))
        with pytest.raises(EffectiveSpecError, match="secrets"):
            resolver.effective("example", ({"token": "never"},))
