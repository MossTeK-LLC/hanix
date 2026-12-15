"""Tests for snapshot-consistent watch recovery."""

from collections.abc import Iterator

from hanix.watch import WatchCompacted, WatchPolicy, WatchReconnector


class FakeSource:
    """Produce one compacted stream followed by a recovered stream."""

    def __init__(self) -> None:
        """Initialize snapshot and watch history."""
        self.snapshots = 0
        self.revisions: list[int] = []

    def snapshot(self, prefix: str) -> tuple[int, object]:
        """Return a revisioned current snapshot."""
        self.snapshots += 1
        return self.snapshots, f"snapshot-{self.snapshots}"

    def events(self, prefix: str, revision: int) -> Iterator[object]:
        """Fail once as if compacted, then yield the recovered event."""
        self.revisions.append(revision)
        if len(self.revisions) == 1:
            raise WatchCompacted("compacted")
        yield "event-current"


class TestWatchReconnector:
    """Verify resnapshot and bounded retry behavior."""

    def test_compaction_resnapshots_before_resuming(self) -> None:
        """Recover current state without continuing from a stale revision."""
        source = FakeSource()
        delays: list[float] = []
        watcher = WatchReconnector(
            source,
            sleep=delays.append,
            policy=WatchPolicy(retries=2, backoff_seconds=0.1),
        )
        assert list(watcher.run("/hanix/v1/assignments/")) == [
            "snapshot-1",
            "snapshot-2",
            "event-current",
        ]
        assert source.revisions == [2, 3]
        assert delays == [0.1]
