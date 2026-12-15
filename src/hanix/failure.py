"""Bounded node failure tracking and cooldown decisions."""

import time
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class FailureRecord:
    """Describe one failed application generation on one node."""

    instance: str
    node_id: str
    generation: int
    reason: str
    failed_at: float
    attempts: int


class FailureTracker:
    """Bound retries without permanently blacklisting healthy candidates."""

    def __init__(
        self,
        *,
        max_node_attempts: int = 2,
        max_failover_attempts: int = 3,
        cooldown_seconds: float = 30.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """Store retry limits and the monotonic cooldown policy."""
        if max_node_attempts < 1 or max_failover_attempts < 1 or cooldown_seconds < 0:
            raise ValueError(
                "failure limits must be positive and cooldown non-negative"
            )
        self._node_limit = max_node_attempts
        self._app_limit = max_failover_attempts
        self._cooldown = cooldown_seconds
        self._clock = clock
        self._records: list[FailureRecord] = []

    def record(
        self, instance: str, node_id: str, generation: int, reason: str
    ) -> FailureRecord:
        """Record a failure and return its durable evidence."""
        attempts = (
            sum(
                record.instance == instance
                and record.node_id == node_id
                and record.generation == generation
                for record in self._records
            )
            + 1
        )
        record = FailureRecord(
            instance, node_id, generation, reason, self._clock(), attempts
        )
        self._records.append(record)
        return record

    def eligible(self, instance: str, node_id: str, generation: int) -> bool:
        """Return whether this node is outside cooldown and retry limits."""
        records = [
            record
            for record in self._records
            if record.instance == instance
            and record.node_id == node_id
            and record.generation == generation
        ]
        return not records or (
            records[-1].attempts < self._node_limit
            and self._clock() - records[-1].failed_at >= self._cooldown
        )

    def exhausted(self, instance: str, generation: int) -> bool:
        """Return whether bounded failover attempts are exhausted."""
        return (
            sum(
                record.instance == instance and record.generation == generation
                for record in self._records
            )
            >= self._app_limit
        )
