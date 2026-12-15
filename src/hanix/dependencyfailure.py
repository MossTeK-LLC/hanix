"""Safe application responses to shared provider outages."""

from dataclasses import dataclass

from hanix.dependency import Dependency, DependencyGraph


@dataclass(frozen=True)
class DependencyDecision:
    """Describe whether an application may remain published."""

    state: str
    withdraw_endpoint: bool
    retry_failover: bool


class DependencyFailureHandler:
    """Block dependent applications without rotating healthy candidates."""

    def __init__(self, graph: DependencyGraph) -> None:
        """Store the provider readiness graph."""
        self._graph = graph

    def decide(self, dependencies: tuple[Dependency, ...]) -> DependencyDecision:
        """Withdraw service exposure when any required provider is unready."""
        if any(
            dependency.required and not self._graph.ready(dependency)
            for dependency in dependencies
        ):
            return DependencyDecision("blocked", True, False)
        return DependencyDecision("ready", False, False)
