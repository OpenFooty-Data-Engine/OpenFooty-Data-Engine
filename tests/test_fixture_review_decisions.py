from __future__ import annotations

import csv
import io
from copy import deepcopy

import pytest

from openfooty.fixture_review_export import COLUMNS, build_fixture_review_csv
from openfooty.fixture_review_decisions import FixtureReviewDecisionError, validate_fixture_review_decisions


def packet():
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
                "kickoff_timezone": "Europe/London", "raw_status": "unknown",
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


def worksheet(value=None):
    return build_fixture_review_csv(value or packet())[0]


def mutate(csv_text, changes):
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    rows[0].update(changes)
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def approval():
    return {"reviewer": "human-reviewer", "reviewed_at_utc": "2026-11-30T00:00:00Z",
        "review_decision": "approve_for_next_stage", "reviewed_canonical_fixture_id": "canonical-fixture-1",
        "reviewed_canonical_home_team_id": "canonical-home-1",
        "reviewed_canonical_away_team_id": "canonical-away-1", "reviewed_lifecycle_status": "scheduled",
        "reviewed_confirmation_status": "confirmed",
        "reviewed_current_schedule_source_ref": "official-source:current-schedule",
        "review_notes": "Reviewed against current official schedule."}


def test_blank_worksheet_is_valid_but_remains_pending():
    report, summary = validate_fixture_review_decisions(packet(), worksheet())
    assert summary["validation_status"] == "valid_with_pending_rows"
    assert summary["rows_awaiting_human_review"] == 1
    assert report["guardrails"]["decisions_applied"] is False
    assert report["guardrails"]["fixtures_made_selectable"] == 0


def test_valid_decision_is_recorded_but_never_applied():
    report, summary = validate_fixture_review_decisions(packet(), mutate(worksheet(), approval()))
    assert summary["validation_status"] == "valid"
    assert summary["review_decisions_validated"] == 1
    assert report["decisions"][0]["review_decision"] == "approve_for_next_stage"
    assert report["guardrails"]["canonical_mappings_created"] == 0
    assert report["guardrails"]["fixtures_made_selectable"] == 0


def test_modified_source_evidence_is_rejected():
    text = mutate(worksheet(), {"source_home_team_id": "different-team"})
    with pytest.raises(FixtureReviewDecisionError, match="evidence field source_home_team_id was changed"):
        validate_fixture_review_decisions(packet(), text)


def test_partial_reviewer_metadata_is_rejected():
    with pytest.raises(FixtureReviewDecisionError, match="incomplete reviewer metadata"):
        validate_fixture_review_decisions(packet(), mutate(worksheet(), {"reviewer": "reviewer"}))


def test_unknown_decision_is_rejected():
    text = mutate(worksheet(), {"reviewer": "reviewer", "reviewed_at_utc": "2026-11-30T00:00:00Z",
        "review_decision": "approved"})
    with pytest.raises(FixtureReviewDecisionError, match="unsupported review_decision"):
        validate_fixture_review_decisions(packet(), text)


def test_approval_without_identity_and_schedule_evidence_is_rejected():
    text = mutate(worksheet(), {"reviewer": "reviewer", "reviewed_at_utc": "2026-11-30T00:00:00Z",
        "review_decision": "approve_for_next_stage"})
    with pytest.raises(FixtureReviewDecisionError, match="next-stage approval is missing"):
        validate_fixture_review_decisions(packet(), text)


def test_hold_requires_reason():
    text = mutate(worksheet(), {"reviewer": "reviewer", "reviewed_at_utc": "2026-11-30T00:00:00Z",
        "review_decision": "hold"})
    with pytest.raises(FixtureReviewDecisionError, match="require review_notes"):
        validate_fixture_review_decisions(packet(), text)


def test_input_packet_is_not_mutated():
    value = packet()
    before = deepcopy(value)
    validate_fixture_review_decisions(value, worksheet(value))
    assert value == before
