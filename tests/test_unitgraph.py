"""Tests for application unit graph validation."""

import pytest

from hanix.unitgraph import UnitGraph, UnitGraphError


class TestUnitGraph:
    """Verify graph membership and singleton activation safety."""

    def test_activation_contains_required_and_support_units(self) -> None:
        """Return all declared units in a stable order."""
        graph = UnitGraph("app.service", ("helper.service",), ("metrics.service",))
        assert graph.activation_units() == (
            "app.service",
            "helper.service",
            "metrics.service",
        )

    def test_singleton_boot_activation_is_rejected(self) -> None:
        """Reject a singleton graph that starts through multi-user."""
        with pytest.raises(UnitGraphError, match="boot target"):
            UnitGraph("app.service", boot_target=True).validate()
