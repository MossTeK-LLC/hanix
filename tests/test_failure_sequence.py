"""Integration test for service failure, ownership release, and route movement."""

import asyncio

from hanix.endpoint import EndpointDeclaration, EndpointPublisher
from hanix.execution import AssignmentExecutor, AssignmentRequest
from hanix.orchestrator import HaCoordinator, OrchestratorNode
from hanix.relinquish import Relinquisher
from hanix.systemd import SystemdAdapter, UnitState
from hanix.unitgraph import UnitGraph


class MemoryUnits:
    """Provide a deterministic systemd boundary for the failover scenario."""

    def __init__(self) -> None:
        """Start with the application stopped."""
        self.active = False

    async def state(self, unit: str) -> UnitState:
        """Return the current synthetic unit state."""
        return UnitState(
            unit, "active" if self.active else "inactive", "running", "success"
        )

    async def start(self, unit: str) -> None:
        """Start the synthetic application unit."""
        self.active = True

    async def stop(self, unit: str) -> None:
        """Stop the synthetic application unit."""
        self.active = False


def test_failed_service_moves_to_ready_node_and_updates_endpoint() -> None:
    """Verify stop proof, reassignment, readiness, and generation-safe routing."""
    graph = UnitGraph("web.service")
    endpoint = EndpointDeclaration("http", 8080, "127.0.0.1", "app.test")
    units_a = MemoryUnits()
    adapter_a = SystemdAdapter({"web.service"}, units_a)
    executor_a = AssignmentExecutor("node-a", "session-a", adapter_a)
    request = AssignmentRequest(
        "app", "node-a", "session-a", 1, "digest", "digest", True, graph
    )
    assert asyncio.run(executor_a.execute(request)).state == "starting"

    publisher = EndpointPublisher()
    assert publisher.publish(
        endpoint, True, True, instance="app", node_id="node-a", generation=1
    )
    coordinator = HaCoordinator("app")
    coordinator.assign((OrchestratorNode("node-a", "session-a"),))
    proof = asyncio.run(
        Relinquisher("node-a", "session-a", adapter_a).release(
            "app", 1, "session-a", ("web.service",)
        )
    )
    assert proof is not None
    assert coordinator.failover(release=proof).state == "released"

    units_b = MemoryUnits()
    executor_b = AssignmentExecutor(
        "node-b", "session-b", SystemdAdapter({"web.service"}, units_b)
    )
    moved = AssignmentRequest(
        "app", "node-b", "session-b", 2, "digest", "digest", True, graph
    )
    assert asyncio.run(executor_b.execute(moved)).state == "starting"
    assert publisher.publish(
        endpoint, True, True, instance="app", node_id="node-b", generation=2
    )
    assert publisher.resolve("app", 2).node_id == "node-b"
    assert publisher.resolve("app", 1) is None
