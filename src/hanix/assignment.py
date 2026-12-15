"""Atomic assignment and durable ownership records."""

import json
from dataclasses import dataclass
from typing import Any, Protocol


class AssignmentClient(Protocol):
    """Define the atomic etcd operation required by ownership storage."""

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
        """Create assignment and durable owner data in one transaction."""


@dataclass(frozen=True)
class Assignment:
    """Describe one generation-bound application ownership decision."""

    instance: str
    node_id: str
    session_id: str
    generation: int
    spec_digest: str
    desired_state: str

    def serialize(self) -> str:
        """Encode the assignment without credentials or ephemeral state."""
        return json.dumps(self.__dict__, sort_keys=True, separators=(",", ":"))


class AssignmentStore:
    """Persist lease-bound assignments and non-expiring last-owner evidence."""

    def __init__(self, client: AssignmentClient) -> None:
        """Store the atomic etcd boundary."""
        self._client = client

    def claim(
        self,
        assignment: Assignment,
        leadership_session: str,
        lease: Any,
    ) -> bool:
        """Claim an unassigned instance only while holding current leadership."""
        if assignment.generation < 1 or not leadership_session:
            raise ValueError("valid generation and leadership session are required")
        assignment_key = f"/hanix/v1/assignment/{assignment.instance}"
        owner_key = f"/hanix/v1/owner/{assignment.instance}"
        leadership_key = "/hanix/v1/leadership/controller"
        return self._client.assign_if_leader(
            assignment_key,
            assignment.serialize(),
            owner_key,
            assignment.serialize(),
            leadership_key,
            leadership_session,
            lease,
        )
