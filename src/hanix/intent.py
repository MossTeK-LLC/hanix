"""Authenticated, auditable operator runtime intents."""

from dataclasses import dataclass


@dataclass(frozen=True)
class OperatorIntent:
    """Describe one bounded operator request."""

    intent_id: str
    actor: str
    action: str
    instance: str
    reason: str


class IntentStore:
    """Validate and retain idempotent runtime intent audit records."""

    _actions = frozenset({"start", "stop", "retry", "migrate", "drain", "cancel"})

    def __init__(self) -> None:
        """Initialize the runtime intent boundary."""
        self._intents: dict[str, OperatorIntent] = {}

    def submit(self, intent: OperatorIntent) -> OperatorIntent:
        """Reject malformed requests and deduplicate IDs."""
        if not all((intent.intent_id, intent.actor, intent.instance, intent.reason)):
            raise ValueError(
                "intent identity, actor, instance, and reason are required"
            )
        if intent.action not in self._actions:
            raise ValueError("unsupported operator action")
        previous = self._intents.get(intent.intent_id)
        if previous is not None and previous != intent:
            raise ValueError("intent ID was reused with different content")
        self._intents[intent.intent_id] = intent
        return intent
