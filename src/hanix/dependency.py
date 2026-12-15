"""Application provider dependencies and readiness graph validation."""

from dataclasses import dataclass


class DependencyError(ValueError):
    """Identify a missing provider or dependency cycle."""


@dataclass(frozen=True)
class Dependency:
    """Declare one required or optional provider capability."""

    provider: str
    capability: str
    required: bool = True


@dataclass(frozen=True)
class Provider:
    """Describe a named provider and its current readiness."""

    name: str
    capabilities: frozenset[str]
    ready: bool


class DependencyGraph:
    """Validate provider availability and application dependency cycles."""

    def __init__(self, providers: tuple[Provider, ...]) -> None:
        """Index providers by stable name and reject duplicate names."""
        if len({provider.name for provider in providers}) != len(providers):
            raise DependencyError("provider names must be unique")
        self._providers = {provider.name: provider for provider in providers}

    def validate(self, dependencies: dict[str, tuple[Dependency, ...]]) -> None:
        """Reject missing capabilities and cycles in application dependencies."""
        for app, requirements in dependencies.items():
            for requirement in requirements:
                provider = self._providers.get(requirement.provider)
                if (
                    provider is None
                    or requirement.capability not in provider.capabilities
                ):
                    if requirement.required:
                        raise DependencyError(f"{app} requires unavailable provider")
        visiting: set[str] = set()
        visited: set[str] = set()
        for app in dependencies:
            self._visit(app, dependencies, visiting, visited)

    def ready(self, dependency: Dependency) -> bool:
        """Return readiness only for a provider with the requested capability."""
        provider = self._providers.get(dependency.provider)
        return (
            provider is not None
            and dependency.capability in provider.capabilities
            and provider.ready
        )

    def _visit(
        self,
        app: str,
        dependencies: dict[str, tuple[Dependency, ...]],
        visiting: set[str],
        visited: set[str],
    ) -> None:
        """Depth-first visit application dependency edges and detect cycles."""
        if app in visiting:
            raise DependencyError("application dependency cycle")
        if app in visited:
            return
        visiting.add(app)
        for dependency in dependencies.get(app, ()):
            if dependency.provider in dependencies:
                self._visit(dependency.provider, dependencies, visiting, visited)
        visiting.remove(app)
        visited.add(app)
