"""Explicit fencing proofs and conservative unknown-owner takeover."""

from dataclasses import dataclass
from typing import Protocol


class FenceProvider(Protocol):
    """Define an independently verified fencing operation."""

    def fence(self, node_id: str, session_id: str) -> bool:
        """Return true only after the provider proves the owner is fenced."""


@dataclass(frozen=True)
class FenceProof:
    """Record an independently verified fence result."""

    node_id: str
    session_id: str
    verified: bool


class TakeoverGuard:
    """Block unknown-owner takeover unless release or fencing is proven."""

    def may_take_over(self, proof: FenceProof | None) -> bool:
        """Return true only for an explicit verified fence proof."""
        return proof is not None and proof.verified
