"""Tests for atomic assignments and durable ownership evidence."""

from typing import Any

from hanix.assignment import Assignment, AssignmentStore


class MemoryAssignmentClient:
    """Model etcd's single transaction for competing controllers."""

    def __init__(self) -> None:
        """Initialize leadership and assignment state."""
        self.leader = "controller-session"
        self.assignments: dict[str, str] = {}
        self.owners: dict[str, str] = {}

    def assign_if_leader(
        self,
        assignment_key: str,
        assignment_value: str,
        owner_key: str,
        owner_value: str,
        leadership_key: str,
        leadership_value: str,
        lease: Any,
    ) -> bool:
        """Apply both writes only when leadership and vacancy compare true."""
        if leadership_value != self.leader or assignment_key in self.assignments:
            return False
        self.assignments[assignment_key] = assignment_value
        self.owners[owner_key] = owner_value
        return True


class TestAssignmentStore:
    """Verify exclusive claims and durable owner retention."""

    def test_competing_claims_and_expiry_safety(self) -> None:
        """Only one generation claims and owner evidence survives lease loss."""
        client = MemoryAssignmentClient()
        store = AssignmentStore(client)
        first = Assignment("web", "node-a", "session-a", 1, "digest", "running")
        second = Assignment("web", "node-b", "session-b", 2, "digest", "running")
        assert store.claim(first, "controller-session", object())
        assert not store.claim(second, "controller-session", object())
        assert "/hanix/v1/owner/web" in client.owners
        client.assignments.clear()
        assert not store.claim(second, "old-controller", object())
