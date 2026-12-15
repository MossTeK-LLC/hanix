"""Tests for the versioned application identity contract."""

import pytest

from hanix.application import ApplicationContract, ApplicationContractError


class TestApplicationContract:
    """Verify compatible exports and schema rejection."""

    def test_valid_contract(self) -> None:
        """Accept a complete stable application identity."""
        contract = ApplicationContract(
            1, "example.app", "example", "1.0.0", ("x86_64-linux",), frozenset()
        )
        contract.validate()

    def test_incompatible_schema_is_rejected(self) -> None:
        """Reject an application contract newer than the core supports."""
        contract = ApplicationContract(
            2, "example.app", "example", "1.0.0", ("x86_64-linux",), frozenset()
        )
        with pytest.raises(ApplicationContractError, match="schema"):
            contract.validate()
