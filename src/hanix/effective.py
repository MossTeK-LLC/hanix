"""Deterministic application eligibility and effective specification."""

import hashlib
import json
import re
from dataclasses import dataclass
from typing import cast


class EffectiveSpecError(ValueError):
    """Identify conflicting or secret-bearing application behavior."""


@dataclass(frozen=True)
class EffectiveSpec:
    """Describe normalized behavior and its stable non-secret digest."""

    instance_id: str
    digest: str
    behavior: dict[str, object]


class EligibilityResolver:
    """Resolve enabled application declarations onto eligible installed nodes."""

    _secret = re.compile(r"(?:secret|token|password|private[_-]?key)", re.I)

    def effective(
        self, instance_id: str, declarations: tuple[dict[str, object], ...]
    ) -> EffectiveSpec:
        """Merge identical declarations and reject incompatible behavior."""
        if not declarations:
            raise EffectiveSpecError("application needs at least one declaration")
        normalized = [self._normalize(declaration) for declaration in declarations]
        if any(value != normalized[0] for value in normalized[1:]):
            raise EffectiveSpecError("shared application declarations conflict")
        encoded = json.dumps(
            normalized[0], sort_keys=True, separators=(",", ":")
        ).encode()
        digest = hashlib.sha256(encoded).hexdigest()
        return EffectiveSpec(instance_id, digest, normalized[0])

    def eligible(
        self, spec: EffectiveSpec, nodes: tuple[dict[str, object], ...]
    ) -> tuple[str, ...]:
        """Return enabled nodes matching the spec's declared group and node filters."""
        behavior = spec.behavior
        groups = self._strings(behavior.get("groups", []))
        requested_nodes = self._strings(behavior.get("nodes", []))
        eligible: list[str] = []
        for node in nodes:
            node_id = node.get("id")
            node_groups = self._strings(node.get("groups", []))
            if not isinstance(node_id, str) or node.get("enabled") is not True:
                continue
            if requested_nodes and node_id not in requested_nodes:
                continue
            if groups and not groups.issubset(node_groups):
                continue
            eligible.append(node_id)
        return tuple(sorted(eligible))

    def _normalize(self, declaration: dict[str, object]) -> dict[str, object]:
        """Normalize JSON behavior while rejecting secret-bearing fields."""
        if any(self._secret.search(str(key)) for key in declaration):
            raise EffectiveSpecError("secrets cannot be included in effective behavior")
        return cast(
            dict[str, object], json.loads(json.dumps(declaration, sort_keys=True))
        )

    def _strings(self, value: object) -> set[str]:
        """Return only string members from a declared list boundary."""
        if not isinstance(value, list) or not all(
            isinstance(item, str) for item in value
        ):
            return set()
        return set(value)
