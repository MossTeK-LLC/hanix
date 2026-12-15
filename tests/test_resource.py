"""Tests for resource observation and freshness behavior."""

import pytest

from hanix.resource import ResourceObserver, ResourceSnapshot


class TestResourceObserver:
    """Verify normalized snapshots and unknown metric handling."""

    def test_missing_disk_metric_is_unknown(self) -> None:
        """Keep other metrics while representing a failed disk read as unknown."""
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(
                "hanix.resource.psutil.virtual_memory",
                lambda: type("M", (), {"available": 10})(),
            )
            patch.setattr(
                "hanix.resource.psutil.cpu_percent", lambda interval=None: 2.5
            )
            observer = ResourceObserver(
                lambda: (_ for _ in ()).throw(OSError("missing"))
            )
            snapshot = observer.observe()
        assert snapshot.memory_bytes == 10
        assert snapshot.cpu_percent == 2.5
        assert snapshot.disk_bytes is None

    def test_stale_snapshot_becomes_unknown(self) -> None:
        """Invalidate every capacity metric after the freshness bound."""

        def current_time() -> float:
            """Return a time beyond the snapshot freshness bound."""
            return 50.0

        clock = current_time
        observer = ResourceObserver(lambda: 100, clock=clock, stale_after=30)
        snapshot = ResourceSnapshot(1, 2.0, 3, 10.0)
        assert observer.fresh(snapshot).memory_bytes is None
