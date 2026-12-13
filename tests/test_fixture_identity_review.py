from __future__ import annotations

import pytest

from openfooty.fixture_identity_review import build_fixture_identity_review_queue


def _entity(entity_type, native_id, canonical_id, *, country="GB", status="evidence_supported"):
    return {
        "entity_type": entity_type,
        "source_id": "sportsapipro",
        "source_native_id": str(native_id),
        "country_scope": country,
        "canonical_id": canonical_id,
        "canonical_name": f"Canonical {native_id}",
        "resolution_status": status,
        "reason": "Retained evidence supports this mapping.",
    }


def _observation(event_id="100", weight=2.5):
    return {
        "event_id": event_id,
        "home_team_id": 1,
        "home_team_name": "Home FC",
        "away_team_id": 2,
        "away_team_name": "Away FC",
        "unique_tournament_id": 10,
        "unique_tournament_name": "Premier League",
        "country_alpha2": "GB",
        "kickoff_utc": "2026-11-21T12:00:00Z",
        "design_weight": weight,
    }


def _fixture(event_id="100", *, status="evidence_supported", canonical_id="fixture:abc"):
    observation = _observation(event_id)
    return {
        "entity_type": "fixture",
        "source_id": "sportsapipro",
        "source_native_id": event_id,
        "canonical_id": canonical_id,
        "resolution_status": status,
        "reason": "Fixture identity outcome.",
        "status_verification_outcome": "match",
        "kickoff_verification_outcome": "match",
        "identity_field_outcomes": {
            "home_team": "match",
            "away_team": "match",
            "competition": "match",
            "country": "match",
        },
        "evidence_refs": [{"url": "https://example.org/fixture"}],
        "original_observation_sha256": "a" * 64,
        "original_observation": observation,
    }


def _base():
    register = {
        "schema_version": "1.0",
        "source_id": "sportsapipro",
        "generated_at_utc": "2026-11-21T12:00:00Z",
        "frame_sha256": "b" * 64,
        "sample_size": 1,
        "entities": [
            _entity("team", 1, "team:home"),
            _entity("team", 2, "team:away"),
            _entity("competition", 10, "competition:pl"),
            _entity("country", "GB", "country:GB", country="GB"),
            _fixture(),
        ],
    }
    queue = {
        "schema_version": "1.0",
        "source_id": "sportsapipro",
        "generated_at_utc": "2026-11-21T12:00:00Z",
        "frame_sha256": "b" * 64,
        "sample_size": 1,
        "items": [],
    }
    return register, queue


def test_builds_fixture_focused_queue_with_entity_gate_and_status_separation():
    register, queue = _base()
    # Fixture identity can be resolved while its separate status remains uncertain.
    register["entities"][-1]["status_verification_outcome"] = "uncertain"
    queue["items"].append({
        "entity_type": "fixture_status",
        "source_id": "sportsapipro",
        "source_native_id": "100",
        "resolution_status": "held_uncertain",
        "status_verification_outcome": "uncertain",
        "reason": "Status evidence is insufficient.",
    })

    output, summary = build_fixture_identity_review_queue(register, queue)

    assert len(output["items"]) == 1
    item = output["items"][0]
    assert item["identity_gate_ready"] is True
    assert item["review_required"] is False
    assert item["fixture_status"]["review_required"] is True
    assert item["fixture_status"]["outcome"] == "uncertain"
    assert item["design_weight"] == 2.5
    assert summary["fixture_count"] == 1
    assert summary["identity_gate_ready_count"] == 1
    assert summary["fixture_status_review_required_count"] == 1
    assert output["guardrails"]["fixture_identity_decisions_performed"] is False


def test_unresolved_team_identity_blocks_fixture_identity_gate():
    register, queue = _base()
    register["entities"] = [
        item for item in register["entities"]
        if not (item["entity_type"] == "team" and item["source_native_id"] == "2")
    ]
    queue["items"].append({
        **_entity("team", 2, None, status="held_conflict"),
        "priority": "high",
        "queue_status": "open",
    })

    output, summary = build_fixture_identity_review_queue(register, queue)
    item = output["items"][0]

    assert item["identity_gate_ready"] is False
    assert item["review_required"] is True
    assert item["review_priority"] == "high"
    assert item["identity_gate"]["away_team"]["resolution_status"] == "held_conflict"
    assert summary["identity_gate_ready_count"] == 0


def test_fixture_in_unresolved_queue_is_included_without_promoting_it():
    register, queue = _base()
    register["entities"] = [
        item for item in register["entities"]
        if item["entity_type"] != "fixture"
    ]
    queue["items"].append(_fixture(status="held_uncertain", canonical_id=None))

    output, _ = build_fixture_identity_review_queue(register, queue)

    item = output["items"][0]
    assert item["source_state"] == "unresolved"
    assert item["canonical_fixture_id"] is None
    assert item["review_required"] is True
    assert item["fixture_resolution_status"] == "held_uncertain"


def test_register_and_queue_lineage_must_match():
    register, queue = _base()
    queue["frame_sha256"] = "c" * 64

    with pytest.raises(ValueError, match="frame_sha256 values do not match"):
        build_fixture_identity_review_queue(register, queue)


def test_duplicate_fixture_status_rows_fail_closed():
    register, queue = _base()
    status = {
        "entity_type": "fixture_status",
        "source_id": "sportsapipro",
        "source_native_id": "100",
        "resolution_status": "held_uncertain",
        "status_verification_outcome": "uncertain",
    }
    queue["items"] = [status, dict(status)]

    with pytest.raises(ValueError, match="duplicate fixture-status event ID"):
        build_fixture_identity_review_queue(register, queue)


def test_missing_design_weight_is_null_not_imputed():
    register, queue = _base()
    register["entities"][-1]["original_observation"].pop("design_weight")

    output, summary = build_fixture_identity_review_queue(register, queue)

    assert output["items"][0]["design_weight"] is None
    assert summary["design_weight_missing_count"] == 1


def test_ambiguous_multi_country_team_scope_is_not_downgraded_to_unverified():
    register, queue = _base()
    register["entities"] = [
        item for item in register["entities"]
        if not (item["entity_type"] == "team" and item["source_native_id"] == "1")
    ]
    queue["items"].append({
        **_entity("team", 1, None, country=["GB", "IE"], status="ambiguous"),
        "priority": "high",
        "queue_status": "open",
    })

    output, _ = build_fixture_identity_review_queue(register, queue)

    home = output["items"][0]["identity_gate"]["home_team"]
    assert home["resolution_status"] == "ambiguous"
    assert home["canonical_id"] is None
    assert output["items"][0]["review_priority"] == "high"
