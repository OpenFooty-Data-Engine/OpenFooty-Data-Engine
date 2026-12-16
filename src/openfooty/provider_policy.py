"""Static provider collection policy separate from runtime provider state.

Runtime state records what a provider did. This policy records what the project
has decided to stop requesting, so an environment variable or a fresh cache
cannot silently re-enable a retired provider.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

SCHEMA_VERSION = "provider-policy-v1"
DEFAULT_PATH = Path(__file__).resolve().parents[2] / "config" / "provider_policy.json"

# Provider names used by collectors and agents do not always match the source
# registry identifiers. Resolve both to one source-control record.
SOURCE_ID_ALIASES = {
    "api_ninjas": "api-ninjas",
    "goal_api": "goal-api",
}


class ProviderPolicyBlocked(RuntimeError):
    """The provider is disabled by project policy and must not be called."""

    def __init__(self, provider: str, record: Mapping[str, Any]):
        self.provider = provider
        self.record = dict(record)
        self.status = str(
            record.get("collection_state") or record.get("state") or "DISABLED_BY_POLICY"
        )
        self.reason = str(record.get("reason") or "")
        super().__init__(
            f"{provider} is disabled by provider policy: {self.status} ({self.reason})"
        )


def _key(provider: str) -> str:
    return str(provider or "").strip().lower().replace("-", "_")


def load_provider_policy(path: str | Path | None = None) -> dict[str, Any]:
    policy_path = Path(path) if path is not None else DEFAULT_PATH
    payload = json.loads(policy_path.read_text(encoding="utf-8"))
    if payload.get("schema_version") != SCHEMA_VERSION or not isinstance(payload.get("providers"), dict):
        raise ValueError(f"Invalid provider policy file: {policy_path}")
    return payload


def collection_block(
    provider: str,
    *,
    path: str | Path | None = None,
) -> dict[str, Any] | None:
    record = load_provider_policy(path).get("providers", {}).get(_key(provider))
    if not isinstance(record, dict):
        return None
    if record.get("collection_enabled") is False:
        return dict(record)
    return None


def require_collection_allowed(
    provider: str,
    *,
    path: str | Path | None = None,
) -> None:
    blocked = collection_block(provider, path=path)
    if blocked is not None:
        raise ProviderPolicyBlocked(provider, blocked)


def provider_decision(
    provider: str,
    *,
    path: str | Path | None = None,
    source_controls_path: str | Path | None = None,
) -> dict[str, Any]:
    """Return one authoritative decision derived from static policy and source controls.

    The more restrictive source wins. A provider whose static policy disables
    collection cannot be re-enabled by a source switch, an environment variable
    or a present credential.
    """
    from . import source_control

    key = _key(provider)
    source_id = SOURCE_ID_ALIASES.get(key, key)
    record = load_provider_policy(path).get("providers", {}).get(key)
    record = dict(record) if isinstance(record, dict) else {}
    policy_collection_enabled = record.get("collection_enabled") is not False

    source_registered = True
    source_enabled = False
    source_status_value = "UNREGISTERED"
    try:
        source = source_control.source_status(source_id, path=source_controls_path)
    except KeyError:
        source_registered = False
    else:
        source_enabled = bool(source["enabled"])
        source_status_value = str(source["status"])

    def source_allows(operation: str, statuses: set[str]) -> bool:
        if not source_registered or source_status_value not in statuses:
            return False
        return source_control.operation_is_allowed(
            source_id, operation, path=source_controls_path
        )

    collection_allowed = policy_collection_enabled and source_allows(
        "collection", source_control.COLLECTION_STATUSES
    )
    quarantine_allowed = policy_collection_enabled and source_allows(
        "quarantine_collection", source_control.QUARANTINE_STATUSES
    )
    canonical_use_allowed = source_allows(
        "canonical_ingestion", source_control.DOWNSTREAM_STATUSES
    )
    training_allowed = source_allows("training", source_control.DOWNSTREAM_STATUSES)
    prediction_allowed = source_allows("prediction", source_control.DOWNSTREAM_STATUSES)

    if not policy_collection_enabled:
        collection_state = str(record.get("state") or "DISABLED_BY_POLICY")
        reason = str(record.get("reason") or "disabled_by_provider_policy")
    elif not source_registered:
        collection_state = "UNREGISTERED"
        reason = "provider_not_registered_in_source_controls"
    elif not source_enabled:
        collection_state = "SOURCE_SWITCH_OFF"
        reason = "source_switch_off"
    elif not collection_allowed:
        collection_state = "SOURCE_POLICY_BLOCKED"
        reason = f"source_status_{source_status_value.lower()}"
    else:
        collection_state = "READY"
        reason = ""

    return {
        "schema_version": "provider-decision-v1",
        "provider": key,
        "source_id": source_id,
        "source_registered": source_registered,
        "source_enabled": source_enabled,
        "source_status": source_status_value,
        "state": collection_state,
        "collection_state": collection_state,
        "collection_allowed": collection_allowed,
        "quarantine_allowed": quarantine_allowed,
        "canonical_use_allowed": canonical_use_allowed,
        "training_allowed": training_allowed,
        "prediction_allowed": prediction_allowed,
        "reason": reason,
        "next_action": str(record.get("next_action") or ""),
        "static_policy": record,
    }


def require_provider_operation(
    provider: str,
    operation: str,
    *,
    path: str | Path | None = None,
    source_controls_path: str | Path | None = None,
) -> dict[str, Any]:
    """Raise before network access when the provider is not allowed to act."""
    if operation not in {"collection", "quarantine_collection"}:
        raise ValueError(f"Unsupported provider operation: {operation}")
    decision = provider_decision(
        provider, path=path, source_controls_path=source_controls_path
    )
    allowed = (
        decision["collection_allowed"]
        if operation == "collection"
        else decision["quarantine_allowed"]
    )
    if not allowed:
        raise ProviderPolicyBlocked(provider, decision)
    return decision
