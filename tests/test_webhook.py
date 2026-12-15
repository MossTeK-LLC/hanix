"""Tests for authenticated Git webhook normalization."""

import hashlib
import hmac
import json

import pytest

from hanix.webhook import WebhookError, WebhookPolicy, WebhookValidator


def test_accepts_signed_event_and_rejects_replay() -> None:
    """Normalize a valid event and reject its event identifier twice."""
    now = 1000.0
    payload = json.dumps(
        {
            "repository": "org/fleet",
            "ref": "refs/heads/main",
            "revision": "a" * 40,
        }
    ).encode()
    signature = (
        "sha256=" + hmac.new(b"secret", b"1000." + payload, hashlib.sha256).hexdigest()
    )
    validator = WebhookValidator(
        WebhookPolicy("org/fleet", "refs/heads/main", b"secret"), lambda: now
    )
    assert validator.validate(payload, signature, "event-1", 1000).revision == "a" * 40
    with pytest.raises(WebhookError):
        validator.validate(payload, signature, "event-1", 1000)


@pytest.mark.parametrize(
    "field,value", [("repository", "other/fleet"), ("ref", "refs/heads/dev")]
)
def test_rejects_wrong_scope(field: str, value: str) -> None:
    """Reject a correctly signed event outside the configured scope."""
    payload_data = {
        "repository": "org/fleet",
        "ref": "refs/heads/main",
        "revision": "b" * 40,
    }
    payload_data[field] = value
    payload = json.dumps(payload_data).encode()
    signature = (
        "sha256=" + hmac.new(b"secret", b"1000." + payload, hashlib.sha256).hexdigest()
    )
    validator = WebhookValidator(
        WebhookPolicy("org/fleet", "refs/heads/main", b"secret"), lambda: 1000.0
    )
    with pytest.raises(WebhookError):
        validator.validate(payload, signature, "event-2", 1000)
