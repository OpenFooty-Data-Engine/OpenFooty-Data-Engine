from __future__ import annotations
import csv
import io
from copy import deepcopy
import pytest
from openfooty.fixture_review_export import FixtureReviewExportError, build_fixture_review_csv

def make_packet():
    return {
        "contract_version": "openfooty-fixture-candidate-review-packet-v1",
        "guardrails": {"offline_only": True, "canonical_fixture_mappings_created": 0,
            "canonical_team_mappings_created": 0, "schedule_lifecycle_approvals": 0,
            "provider_requests_attempted": 0, "production_writes_performed": 0},
        "items": [{
            "review_key": "source:fixture-1",
            "source_identity": {"source_id": "source", "source_fixture_id": "fixture-1",
                "source_record_hash": "a"*64, "source_url": "https://example.test",
                "retrieved_at_utc": "2026-11-29T00:00:00Z", "parser_version": "1"},
            "source_fixture": {"competition_id": "league-1", "season_id": "season-1",
                "kickoff_date": "2026-12-01", "kickoff_time_local": "19:30",
                "kickoff_timezone": None, "raw_status": "unknown",
                "home_team": {"source_team_id": "home-1", "source_name": "Home FC", "source_team_record_hash": "b"*64},
                "away_team": {"source_team_id": "away-1", "source_name": "Away FC", "source_team_record_hash": "c"*64}},
            "official_crosscheck": {"official_home_name": "Home FC", "official_away_name": "Away FC",
                "official_source_id": "official-1", "football_data_event_id": "event-1",
                "football_data_utc": "19:30", "official_local_time": "19:30",
                "official_timezone": "GMT", "official_time_status": "official_time_recorded",
                "broadcaster_time_source_id": None, "football_charts_clock": "19:30",
                "openfootball_clock_result": "match", "openfootball_difference_minutes": 0},
            "identity_review": {"review_status": "pending_manual_review", "canonical_fixture_id": None,
                "canonical_home_team_id": None, "canonical_away_team_id": None},
            "schedule_review": {"review_status": "not_reviewed", "lifecycle_status": "unknown",
                "confirmation_status": "unconfirmed", "current_schedule_reconfirmation_required": True},
            "selection_ready": False, "blockers": ["canonical_fixture_identity_not_reviewed"],
            "evidence_refs": ["official-source:official-1"]}]}

def test_export_preserves_evidence_and_leaves_decisions_blank():
    value = make_packet()
    csv_text, summary = build_fixture_review_csv(value)
    row = next(csv.DictReader(io.StringIO(csv_text)))
    assert row["source_fixture_id"] == "fixture-1"
    assert row["source_home_team_id"] == "home-1"
    assert row["official_source_id"] == "official-1"
    assert row["selection_ready"] == "False"
    assert row["review_decision"] == ""
    assert row["reviewed_canonical_fixture_id"] == ""
    assert row["reviewed_lifecycle_status"] == ""
    assert summary["fixture_rows_exported"] == 1
    assert summary["canonical_mappings_created"] == 0

def test_requires_offline_guardrail():
    value = make_packet()
    value["guardrails"]["offline_only"] = False
    with pytest.raises(FixtureReviewExportError, match="offline_only"):
        build_fixture_review_csv(value)

def test_rejects_nonzero_write_guardrail():
    value = make_packet()
    value["guardrails"]["canonical_team_mappings_created"] = 1
    with pytest.raises(FixtureReviewExportError, match="must be zero"):
        build_fixture_review_csv(value)

def test_rejects_missing_evidence_section():
    value = make_packet()
    del value["items"][0]["official_crosscheck"]
    with pytest.raises(FixtureReviewExportError, match="required evidence"):
        build_fixture_review_csv(value)

def test_rejects_non_list_blockers():
    value = make_packet()
    value["items"][0]["blockers"] = "none"
    with pytest.raises(FixtureReviewExportError, match="arrays"):
        build_fixture_review_csv(value)

def test_does_not_mutate_packet():
    value = make_packet()
    before = deepcopy(value)
    build_fixture_review_csv(value)
    assert value == before
