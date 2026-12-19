from __future__ import annotations

import json
from pathlib import Path


from openfooty.provider_policy import provider_decision, require_provider_operation

ROOT = Path(__file__).resolve().parents[1]


def test_committed_datasportsapi_policy_blocks_all_collection():
    decision = provider_decision("datasportsapi")

    assert decision["state"] == "ENTITLEMENT_BLOCKED"
    assert decision["collection_allowed"] is False
    assert decision["quarantine_allowed"] is False
    assert decision["canonical_use_allowed"] is False
    assert decision["source_enabled"] is False
    assert decision["static_policy"]["replacement_status"] == "REPLACED_BY_ESPN"


def test_api_ninjas_collection_follows_the_static_policy_and_adp08_registry(tmp_path):
    policy = tmp_path / "provider_policy.json"
    policy.write_text(json.dumps({
        "schema_version": "provider-policy-v1",
        "providers": {
            "api_ninjas": {"collection_enabled": True, "state": "READY"},
        },
    }), encoding="utf-8")

    decision = provider_decision("api_ninjas", path=policy)

    assert decision["collection_allowed"] is True
    assert decision["quarantine_allowed"] is True
    assert decision["state"] == "READY"
    assert decision["source_registered"] is True


def test_goal_api_is_authorized_after_registration_under_adp08():
    decision = provider_decision("goal_api")

    assert decision["collection_allowed"] is True
    assert decision["quarantine_allowed"] is True
    assert decision["canonical_use_allowed"] is True
    assert decision["prediction_allowed"] is True


def test_require_provider_operation_allows_api_ninjas_collection_under_adp08():
    decision = require_provider_operation("api_ninjas", "collection")
    assert decision["collection_allowed"] is True

    decision = require_provider_operation("api_ninjas", "quarantine_collection")
    assert decision["quarantine_allowed"] is True


def test_require_provider_operation_allows_goal_api_quarantine_only():
    decision = require_provider_operation("goal_api", "quarantine_collection")

    assert decision["quarantine_allowed"] is True
