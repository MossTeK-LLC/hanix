"""Application systemd unit graph and ownership validation."""

from dataclasses import dataclass


class UnitGraphError(ValueError):
    """Identify an invalid or unsafe application unit graph."""


@dataclass(frozen=True)
class UnitGraph:
    """Describe main, required, and support units for one application."""

    main: str
    required: tuple[str, ...] = ()
    support: tuple[str, ...] = ()
    boot_target: bool = False

    def validate(self, singleton: bool = True) -> None:
        """Reject duplicates, missing main membership, and singleton boot starts."""
        units = (self.main,) + self.required + self.support
        if not self.main or any(not unit.endswith(".service") for unit in units):
            raise UnitGraphError("application units must be named systemd services")
        if len(set(units)) != len(units):
            raise UnitGraphError("application unit graph contains duplicates")
        if singleton and self.boot_target:
            raise UnitGraphError("singleton units cannot start from a boot target")

    def activation_units(self) -> tuple[str, ...]:
        """Return main, required, and support units in deterministic order."""
        self.validate(singleton=False)
        return (self.main,) + self.required + self.support
