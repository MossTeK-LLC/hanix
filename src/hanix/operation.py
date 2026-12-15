"""Deployment operation state and crash reconciliation."""

import json
from dataclasses import asdict, dataclass, replace
from typing import Literal, Protocol

DeploymentState = Literal[
    "queued",
    "validating",
    "building",
    "staged",
    "activating",
    "verifying",
    "succeeded",
    "failed",
    "cancelled",
    "interrupted",
]


class OperationError(RuntimeError):
    """Identify an invalid or conflicting deployment operation."""


class OperationStore(Protocol):
    """Persist deployment records at the operation boundary."""

    def get(self, operation_id: str) -> "DeploymentOperation | None":
        """Return one operation by ID."""

    def save(self, operation: "DeploymentOperation") -> None:
        """Persist one operation record."""


@dataclass(frozen=True)
class DeploymentOperation:
    """Record durable deployment state and recovery facts."""

    operation_id: str
    node: str
    target_revision: str
    closure: str | None
    previous_generation: str | None
    created_at: str
    updated_at: str
    state: DeploymentState
    error: str | None = None


class DeploymentStateMachine:
    """Create idempotent operations and enforce safe state transitions."""

    _transitions: dict[DeploymentState, frozenset[DeploymentState]] = {
        "queued": frozenset({"validating", "cancelled", "interrupted"}),
        "validating": frozenset({"building", "failed", "cancelled", "interrupted"}),
        "building": frozenset({"staged", "failed", "cancelled", "interrupted"}),
        "staged": frozenset({"activating", "cancelled", "interrupted"}),
        "activating": frozenset({"verifying", "failed", "interrupted"}),
        "verifying": frozenset({"succeeded", "failed", "interrupted"}),
        "succeeded": frozenset(),
        "failed": frozenset(),
        "cancelled": frozenset(),
        "interrupted": frozenset(),
    }

    def __init__(self, store: OperationStore) -> None:
        """Store the injected durable operation store."""
        self._store = store

    def create(self, operation: DeploymentOperation) -> DeploymentOperation:
        """Create an operation or return the identical existing operation."""
        existing = self._store.get(operation.operation_id)
        if existing is not None:
            if existing != operation:
                raise OperationError(
                    "operation ID already names different deployment data"
                )
            return existing
        self._store.save(operation)
        return operation

    def transition(
        self,
        operation_id: str,
        state: DeploymentState,
        timestamp: str,
        error: str | None = None,
    ) -> DeploymentOperation:
        """Persist one allowed transition with its timestamp and error."""
        operation = self._require(operation_id)
        if state not in self._transitions[operation.state]:
            raise OperationError(f"invalid transition {operation.state} -> {state}")
        updated = replace(operation, state=state, updated_at=timestamp, error=error)
        self._store.save(updated)
        return updated

    def cancel(self, operation_id: str, timestamp: str) -> DeploymentOperation:
        """Cancel only an operation that has not begun activation."""
        operation = self._require(operation_id)
        if "cancelled" not in self._transitions[operation.state]:
            raise OperationError("active deployment cannot be cancelled safely")
        return self.transition(operation_id, "cancelled", timestamp)

    def reconcile(
        self, operation_id: str, actual_generation: str | None, timestamp: str
    ) -> DeploymentOperation:
        """Resolve activation ambiguity from the observed active generation."""
        operation = self._require(operation_id)
        if operation.state not in {"activating", "verifying", "interrupted"}:
            return operation
        if actual_generation == operation.closure:
            if operation.state == "activating":
                self.transition(operation_id, "verifying", timestamp)
            return self.transition(operation_id, "succeeded", timestamp)
        if actual_generation == operation.previous_generation:
            return self.transition(
                operation_id,
                "failed",
                timestamp,
                "activation did not change generation",
            )
        return self.transition(
            operation_id, "interrupted", timestamp, "actual generation is ambiguous"
        )

    def _require(self, operation_id: str) -> DeploymentOperation:
        """Load an operation or reject an unknown ID."""
        operation = self._store.get(operation_id)
        if operation is None:
            raise OperationError("unknown deployment operation")
        return operation


class EtcdOperationStore:
    """Persist deployment operations under the versioned etcd job prefix."""

    def __init__(self, client: "OperationClient") -> None:
        """Store the injected etcd client boundary."""
        self._client = client

    def get(self, operation_id: str) -> DeploymentOperation | None:
        """Load one durable operation from etcd."""
        raw = self._client.get(f"/hanix/v1/deploy-jobs/{operation_id}")
        if raw is None:
            return None
        value = json.loads(raw)
        return DeploymentOperation(**value)

    def save(self, operation: DeploymentOperation) -> None:
        """Persist one complete operation record before returning to callers."""
        self._client.put(
            f"/hanix/v1/deploy-jobs/{operation.operation_id}",
            json.dumps(asdict(operation), sort_keys=True),
        )


class OperationClient(Protocol):
    """Define the small etcd surface needed by operation persistence."""

    def get(self, key: str) -> bytes | None:
        """Read a durable operation record."""

    def put(self, key: str, value: str, lease: object = None) -> None:
        """Write a durable operation record."""
