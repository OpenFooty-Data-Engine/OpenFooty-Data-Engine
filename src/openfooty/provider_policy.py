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


class ProviderPolicyBlocked(RuntimeError):
    """The provider is disabled by project policy and must not be called."""

    def __init__(self, provider: str, record: Mapping[str, Any]):
        self.provider = provider
        self.record = dict(record)
        self.status = str(record.get("state") or "DISABLED_BY_POLICY")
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
