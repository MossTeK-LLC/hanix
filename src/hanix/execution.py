"""Generation-safe local execution of scheduler assignments."""

from dataclasses import dataclass

from hanix.systemd import SystemdAdapter
from hanix.unitgraph import UnitGraph


@dataclass(frozen=True)
class AssignmentRequest:
    """Describe the assignment facts an agent must verify locally."""

    instance: str
    node_id: str
    session_id: str
    generation: int
    spec_digest: str
    installed_digest: str
    dependencies_ready: bool
    graph: UnitGraph


@dataclass(frozen=True)
class ExecutionResult:
    """Report whether a matching assignment was started or ignored."""

    instance: str
    generation: int
    state: str
    reason: str


class AssignmentExecutor:
    """Start only the current locally authorized unit graph."""

    def __init__(self, node_id: str, session_id: str, systemd: SystemdAdapter) -> None:
        """Store the agent identity and systemd boundary."""
        self._node_id = node_id
        self._session_id = session_id
        self._systemd = systemd
        self._generation: dict[str, int] = {}

    async def execute(self, request: AssignmentRequest) -> ExecutionResult:
        """Validate identity and generation before idempotently starting units."""
        if request.node_id != self._node_id or request.session_id != self._session_id:
            return ExecutionResult(
                request.instance, request.generation, "ignored", "session mismatch"
            )
        if request.installed_digest != request.spec_digest:
            return ExecutionResult(
                request.instance, request.generation, "ignored", "digest mismatch"
            )
        if not request.dependencies_ready:
            return ExecutionResult(
                request.instance,
                request.generation,
                "blocked",
                "dependencies unavailable",
            )
        current = self._generation.get(request.instance, 0)
        if request.generation < current:
            return ExecutionResult(
                request.instance, request.generation, "ignored", "stale generation"
            )
        request.graph.validate()
        self._generation[request.instance] = request.generation
        states = [
            await self._systemd.state(unit) for unit in request.graph.activation_units()
        ]
        if all(state.active == "active" for state in states):
            return ExecutionResult(
                request.instance, request.generation, "started", "already active"
            )
        for unit, state in zip(request.graph.activation_units(), states):
            if state.active != "active":
                await self._systemd.start(unit)
        return ExecutionResult(
            request.instance, request.generation, "starting", "start requested"
        )
