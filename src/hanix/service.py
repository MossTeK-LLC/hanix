"""Standalone deployment orchestration at the CLI boundary."""

from dataclasses import dataclass

from hanix.deployment import (
    ActivationManager,
    ActivationRequest,
    BuildRunner,
    RemoteSourceRequest,
    RemoteSourceResolver,
    StageBuilder,
    StageRequest,
)
from hanix.operation import DeploymentOperation, DeploymentStateMachine, OperationStore


@dataclass(frozen=True)
class DeploymentInputs:
    """Collect immutable source and target inputs for one deployment."""

    operation_id: str
    remote: str
    revision: str
    node: str
    previous_generation: str
    gc_root: str
    timeout_seconds: int = 300


class DeploymentService:
    """Coordinate source resolution, staging, activation, and state updates."""

    def __init__(self, runner: BuildRunner, store: OperationStore) -> None:
        """Compose command boundaries with the durable operation state machine."""
        self._runner = runner
        self._store = store
        self._operations = DeploymentStateMachine(store)

    def apply(
        self, inputs: DeploymentInputs, approved: bool, timestamp: str
    ) -> DeploymentOperation:
        """Deploy one exact revision only after explicit operator approval."""
        if not approved:
            raise ValueError("deployment requires explicit approval")
        operation = self._operations.create(
            DeploymentOperation(
                inputs.operation_id,
                inputs.node,
                inputs.revision,
                None,
                inputs.previous_generation,
                timestamp,
                timestamp,
                "queued",
            )
        )
        try:
            self._operations.transition(inputs.operation_id, "validating", timestamp)
            RemoteSourceResolver(self._runner).resolve(
                RemoteSourceRequest(inputs.remote, inputs.revision, inputs.node)
            )
            self._operations.transition(inputs.operation_id, "building", timestamp)
            staged = StageBuilder(self._runner).stage(
                StageRequest(
                    f"{inputs.remote}?rev={inputs.revision}#nixosConfigurations.{inputs.node}",
                    inputs.gc_root,
                    inputs.timeout_seconds,
                )
            )
            operation = self._operations.transition(
                inputs.operation_id, "staged", timestamp
            )
            staged_operation = self._store.get(operation.operation_id)
            assert staged_operation is not None
            operation = DeploymentOperation(
                staged_operation.operation_id,
                staged_operation.node,
                staged_operation.target_revision,
                staged.system_path,
                staged_operation.previous_generation,
                staged_operation.created_at,
                timestamp,
                staged_operation.state,
                staged_operation.error,
            )
            self._store.save(operation)
            self._operations.transition(inputs.operation_id, "activating", timestamp)
            ActivationManager(self._runner).activate(
                ActivationRequest(staged.system_path, inputs.previous_generation, True)
            )
            return self._operations.transition(
                inputs.operation_id, "verifying", timestamp
            )
        except Exception as error:
            failed = self._store.get(inputs.operation_id)
            if failed is not None and failed.state in {
                "validating",
                "building",
                "staged",
                "activating",
            }:
                self._operations.transition(
                    inputs.operation_id, "failed", timestamp, str(error)
                )
            raise
