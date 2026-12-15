"""Tests for idempotent desired-state reconciliation."""

from hanix.reconcile import DesiredApplication, ObservedAssignment, Reconciler


class TestReconciler:
    """Verify stable healthy placement and one decision per instance."""

    def test_healthy_owner_is_retained_across_repeated_events(self) -> None:
        """Avoid duplicate assignment work for repeated equivalent snapshots."""
        desired = (DesiredApplication("app", "digest", ("node-a", "node-b")),)
        observed = (ObservedAssignment("app", "node-a", "digest", True),)
        reconciler = Reconciler()
        first = reconciler.reconcile(desired, observed)
        second = reconciler.reconcile(desired, observed)
        assert first == second
        assert first[0].action == "noop"

    def test_unowned_instance_assigns_or_blocks(self) -> None:
        """Create one assignment decision or an explicit blocked result."""
        reconciler = Reconciler()
        assert (
            reconciler.reconcile(
                (DesiredApplication("app", "digest", ("node-a",)),), ()
            )[0].action
            == "assign"
        )
        assert (
            reconciler.reconcile((DesiredApplication("app", "digest", ()),), ())[
                0
            ].action
            == "block"
        )
