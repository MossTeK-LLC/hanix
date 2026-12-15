"""Tests for application lifecycle mode semantics."""

from hanix.lifecycle import LifecyclePolicy


class TestLifecyclePolicy:
    """Verify singleton ownership and explicit non-singleton behavior."""

    def test_singleton_never_starts_without_assignment(self) -> None:
        """Keep an unassigned singleton stopped at boot."""
        policy = LifecyclePolicy("singleton")
        assert not policy.should_start()
        assert policy.owns_assignment()

    def test_global_and_native_do_not_use_singleton_assignment(self) -> None:
        """Allow explicit global/native lifecycle owners without assignments."""
        assert LifecyclePolicy("global").should_start()
        assert LifecyclePolicy("native").should_start()
        assert not LifecyclePolicy("global").owns_assignment()
