"""Exclusive shared-data writer admission with conservative takeover."""

from dataclasses import dataclass


@dataclass(frozen=True)
class WriterLease:
    """Identify the one writer admitted for a shared instance."""

    instance: str
    node_id: str
    session_id: str
    generation: int


class SharedWriteExclusion:
    """Prevent two writers when old ownership cannot be independently stopped."""

    def __init__(self) -> None:
        """Initialize without an admitted writer."""
        self._writer: WriterLease | None = None

    def grant(
        self,
        requested: WriterLease,
        *,
        mount_verified: bool,
        previous_released: bool = False,
        previous_fenced: bool = False,
    ) -> bool:
        """Grant one writer only with a valid mount and safe transition proof."""
        if not mount_verified or requested.generation < 1:
            return False
        if self._writer == requested:
            return True
        if self._writer is not None and not (previous_released or previous_fenced):
            return False
        self._writer = requested
        return True

    def release(self, lease: WriterLease) -> bool:
        """Release only the currently admitted generation-bound writer."""
        if self._writer != lease:
            return False
        self._writer = None
        return True

    def current(self) -> WriterLease | None:
        """Return the current writer for observation and audit."""
        return self._writer
