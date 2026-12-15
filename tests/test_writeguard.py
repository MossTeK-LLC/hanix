"""Tests for conservative shared-data writer admission."""

from hanix.writeguard import SharedWriteExclusion, WriterLease


class TestSharedWriteExclusion:
    """Verify mount and previous-owner proof requirements."""

    def test_partition_blocks_second_writer_until_fenced(self) -> None:
        """Reject a second writer while the first may still be writing."""
        guard = SharedWriteExclusion()
        first = WriterLease("data", "node-a", "session-a", 1)
        second = WriterLease("data", "node-b", "session-b", 2)
        assert guard.grant(first, mount_verified=True)
        assert not guard.grant(second, mount_verified=True)
        assert guard.grant(second, mount_verified=True, previous_fenced=True)
        assert guard.release(first) is False
        assert guard.current() == second
