"""Snapshot-consistent etcd watch recovery boundary."""

import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Protocol


class WatchCompacted(RuntimeError):
    """Signal that an etcd watch revision is no longer retained."""


class WatchSource(Protocol):
    """Define snapshot and subsequent event operations."""

    def snapshot(self, prefix: str) -> tuple[int, object]:
        """Read a consistent prefix snapshot and its revision."""

    def events(self, prefix: str, revision: int) -> Iterator[object]:
        """Yield events after a snapshot revision."""


@dataclass(frozen=True)
class WatchPolicy:
    """Bound reconnect delay and retry count for one watch loop."""

    retries: int = 3
    backoff_seconds: float = 0.1


class WatchReconnector:
    """Maintain a prefix watch by resnapshotting after disconnect or compaction."""

    def __init__(
        self,
        source: WatchSource,
        *,
        sleep: Callable[[float], None] = time.sleep,
        policy: WatchPolicy = WatchPolicy(),
    ) -> None:
        """Store the source and bounded retry policy."""
        if policy.retries < 1 or policy.backoff_seconds < 0:
            raise ValueError("watch policy must allow at least one bounded retry")
        self._source = source
        self._sleep = sleep
        self._policy = policy

    def run(self, prefix: str) -> Iterator[object]:
        """Yield a fresh snapshot followed by events, recovering bounded failures."""
        attempts = 0
        while attempts < self._policy.retries:
            revision, snapshot = self._source.snapshot(prefix)
            yield snapshot
            try:
                yield from self._source.events(prefix, revision + 1)
                return
            except (ConnectionError, WatchCompacted):
                attempts += 1
                if attempts >= self._policy.retries:
                    raise
                self._sleep(self._policy.backoff_seconds * attempts)
