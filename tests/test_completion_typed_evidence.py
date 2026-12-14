"""Tests for typed completion evidence validation."""
from __future__ import annotations

import pytest

from openfooty.completion_typed_evidence import TypedEvidenceError, validate_typed_envelope


def envelope(**overrides):
    record = {
        "dataset": "match_statistics",
        "entity_key": "fixture-1",
        "field_name": "shots",
        "proposed_value": "12",
        "source_url": "https://www.premierleague.com/match/1",
        "retrieved_at_utc": "2026-12-01T00:00:00Z",
        "quoted_evidence": "Shots: 12",
        "confidence": 0.9,
        "model_id": "test-model",
        "prompt_sha256": "a" * 64,
        "response_sha256": "b" * 64,
    }
    record.update(overrides)
    return record


def test_valid_statistics_envelope_is_normalized():
    result = validate_typed_envelope(envelope())
    assert result["validator_outcome"] == "ACCEPT"
    assert result["typed_value"] == 12
    assert result["unit"] == "count"
    assert result["evidence_sha256"]


def test_out_of_range_percentage_is_rejected():
    with pytest.raises(TypedEvidenceError, match="between zero and 100"):
        validate_typed_envelope(envelope(field_name="possession", proposed_value="150"))


def test_unknown_metric_is_rejected_instead_of_proxied():
    with pytest.raises(TypedEvidenceError, match="unsupported field"):
        validate_typed_envelope(envelope(field_name="xg", proposed_value="1.2"))


def test_availability_requires_known_status_and_fresh_evidence():
    with pytest.raises(TypedEvidenceError, match="unsupported availability status"):
        validate_typed_envelope(envelope(
            dataset="player_availability", field_name="status", proposed_value="injured"
        ))
    with pytest.raises(TypedEvidenceError, match="older than 72 hours"):
        validate_typed_envelope(envelope(
            dataset="player_availability",
            field_name="status",
            proposed_value="out",
            freshness_hours=73,
        ))


def test_tactical_assessment_requires_formula_and_rules_versions():
    with pytest.raises(TypedEvidenceError, match="formula_version"):
        validate_typed_envelope(envelope(
            dataset="tactical_assessments", field_name="score", proposed_value="70"
        ))
    result = validate_typed_envelope(envelope(
        dataset="tactical_assessments",
        field_name="score",
        proposed_value="70",
        formula_version="rule-v1",
        rules_version="rules-v1",
    ))
    assert result["typed_value"] == 70


def test_aggregator_and_non_allowlisted_hosts_are_rejected():
    with pytest.raises(TypedEvidenceError, match="aggregator"):
        validate_typed_envelope(envelope(source_url="https://sofascore.com/match/1"))
    with pytest.raises(TypedEvidenceError, match="not allowlisted"):
        validate_typed_envelope(envelope(source_url="https://example.com/match/1"))


def test_missing_quote_and_naive_timestamp_are_rejected():
    with pytest.raises(TypedEvidenceError, match="quoted_evidence"):
        validate_typed_envelope(envelope(quoted_evidence=""))
    with pytest.raises(TypedEvidenceError, match="timezone-aware"):
        validate_typed_envelope(envelope(retrieved_at_utc="2026-12-01T00:00:00"))


def test_position_must_be_positive():
    with pytest.raises(TypedEvidenceError, match="at least one"):
        validate_typed_envelope(envelope(
            dataset="standings", field_name="position", proposed_value="0"
        ))
