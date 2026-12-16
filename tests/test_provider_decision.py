from __future__ import annotations

import json
from pathlib import Path

import pytest

from openfooty.provider_policy import (
    ProviderPolicyBlocked,
    provider_decision,
    require_provider_operation,
)

ROOT = Path(__file__).resolve().parents[1]


def test_committed_datasportsapi_policy_blocks_all_collection():
    decision = provider_decision("datasportsapi")

    assert decision["state"] == "ENTITLEMENT_BLOCKED"
    assert decision["collection_allowed"] is False
    assert decision["quarantine_allowed"] is False
    assert decision["canonical_use_allowed"] is False
    assert decision["source_enabled"] is True


def test_api_ninjas_quarantine_is_blocked_for_collection_when_static_policy_is_reenabled(tmp_path):
    policy = tmp_path / "provider_policy.json"
    policy.write_text(json.dumps({
        "schema_version": "provider-policy-v1",
        "providers": {
            "api_ninjas": {"collection_enabled": True, "state": "READY"},
        },
    }), encoding="utf-8")

    decision = provider_decision("api_ninjas", path=policy)

    assert decision["collection_allowed"] is False
    assert decision["quarantine_allowed"] is True
    assert decision["state"] == "SOURCE_POLICY_BLOCKED"
    assert decision["source_registered"] is True


def test_goal_api_is_quarantine_only_not_canonical():
    decision = provider_decision("goal_api")

    assert decision["collection_allowed"] is False
    assert decision["quarantine_allowed"] is True
    assert decision["canonical_use_allowed"] is False
    assert decision["prediction_allowed"] is False


def test_require_provider_operation_blocks_api_ninjas_collection_but_allows_quarantine():
    with pytest.raises(ProviderPolicyBlocked) as error:
        require_provider_operation("api_ninjas", "collection")

    assert error.value.status == "SOURCE_POLICY_BLOCKED"

    decision = require_provider_operation("api_ninjas", "quarantine_collection")
    assert decision["quarantine_allowed"] is True


def test_require_provider_operation_allows_goal_api_quarantine_only():
    decision = require_provider_operation("goal_api", "quarantine_collection")

    assert decision["quarantine_allowed"] is True
