"""Application lifecycle mode semantics."""

from dataclasses import dataclass
from typing import Literal

LifecycleMode = Literal["singleton", "global", "native"]


@dataclass(frozen=True)
class LifecyclePolicy:
    """Describe whether HaNix owns activation for one application mode."""

    mode: LifecycleMode
    assigned: bool = False

    def should_start(self) -> bool:
        """Return whether this node may start the application now."""
        if self.mode == "singleton":
            return self.assigned
        return self.mode in {"global", "native"}

    def owns_assignment(self) -> bool:
        """Return whether the controller must assign an owner."""
        return self.mode == "singleton"
