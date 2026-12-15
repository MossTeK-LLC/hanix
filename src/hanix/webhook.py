"""Authenticated, notification-only Git webhook validation."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from typing import Callable


class WebhookError(ValueError):
    """Identify a webhook that must not create a deployment request."""


@dataclass(frozen=True)
class RevisionNotification:
    """Describe an accepted immutable revision notification."""

    repository: str
    ref: str
    revision: str
    event_id: str


@dataclass(frozen=True)
class WebhookPolicy:
    """Define the repository, ref, size and replay policy for one receiver."""

    repository: str
    ref: str
    secret: bytes
    max_payload_bytes: int = 64 * 1024
    replay_window_seconds: int = 300


class WebhookValidator:
    """Validate provider-normalized Git events without authorizing deployment."""

    def __init__(
        self,
        policy: WebhookPolicy,
        clock: Callable[[], float] = time.time,
    ) -> None:
        """Initialize policy and an injectable clock for replay testing."""
        self._policy = policy
        self._clock = clock
        self._seen: dict[str, float] = {}

    def validate(
        self,
        payload: bytes,
        signature: str,
        event_id: str,
        timestamp: int,
    ) -> RevisionNotification:
        """Validate and normalize one signed push event."""
        if len(payload) > self._policy.max_payload_bytes:
            raise WebhookError("webhook payload is too large")
        if abs(self._clock() - timestamp) > self._policy.replay_window_seconds:
            raise WebhookError("webhook timestamp is outside replay window")
        if event_id in self._seen:
            raise WebhookError("webhook event was already accepted")
        expected = (
            "sha256="
            + hmac.new(
                self._policy.secret,
                str(timestamp).encode() + b"." + payload,
                hashlib.sha256,
            ).hexdigest()
        )
        if not hmac.compare_digest(signature, expected):
            raise WebhookError("webhook signature is invalid")
        try:
            event = json.loads(payload)
            repository = event["repository"]
            ref = event["ref"]
            revision = event["revision"]
        except (KeyError, TypeError, ValueError) as error:
            raise WebhookError("webhook payload is invalid") from error
        if repository != self._policy.repository or ref != self._policy.ref:
            raise WebhookError("webhook repository or ref is not allowed")
        if (
            not isinstance(repository, str)
            or not isinstance(ref, str)
            or not isinstance(revision, str)
            or len(revision) != 40
            or any(character not in "0123456789abcdef" for character in revision)
        ):
            raise WebhookError("webhook revision is invalid")
        self._seen[event_id] = self._clock()
        self._expire_seen()
        return RevisionNotification(repository, ref, revision, event_id)

    def _expire_seen(self) -> None:
        """Bound replay memory by removing entries outside the replay window."""
        cutoff = self._clock() - self._policy.replay_window_seconds
        self._seen = {
            event: seen for event, seen in self._seen.items() if seen >= cutoff
        }
