"""Tests for operator intent validation and idempotency."""

import pytest

from hanix.intent import IntentStore, OperatorIntent


class TestIntentStore:
    """Verify bounded actions and audit identity."""

    def test_duplicate_is_idempotent_and_conflict_rejected(self) -> None:
        """Accept repeated identical requests but reject altered reuse."""
        store = IntentStore()
        intent = OperatorIntent("i1", "admin", "migrate", "web", "maintenance")
        assert store.submit(intent) == intent
        assert store.submit(intent) == intent
        with pytest.raises(ValueError):
            store.submit(OperatorIntent("i1", "admin", "stop", "web", "changed"))
