from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

from openfooty.fixture_readiness_evidence import (
    SCHEDULE_EVIDENCE_REGISTRY_VERSION,
    FixtureReadinessError,
    build_fixture_readiness_assessment,
    validate_schedule_evidence_registry,
)

NOW = "2026-11-29T18:00:00Z"
HASH = "a" * 64
CANONICAL_ID = "20000000-0000-4000-8000-000000000001"


def fixture(**changes):
    row = {
        "source_id": "source-a", "fixture_id": "fixture-a", "record_hash": HASH,
        "competition_id": "league-a", "season_id": "league-a:2026-27",
        "home_team_id": "home", "away_team_id": "away",
        "kickoff_date": "2026-11-30", "kickoff_time_local": "19:00",
        "kickoff_timezone": "Europe/London", "status": "scheduled",
        "source_url": "https://example.org/fixture-a", "retrieved_at_utc": "2026-11-29T17:30:00Z",
        "parser_version": "1",
    }
    return {**row, **changes}


def projection():
    return {
        "projection_version": "openfooty-canonical-fixture-projection-v1",
        "records": [{
            "source_id": "source-a", "source_fixture_id": "fixture-a",
            "source_record_hash": HASH, "canonical_fixture_id": CANONICAL_ID,
            "identity_status": "evidence_reviewed",
        }],
    }


def schedule_registry(**changes):
    row = {
        "source_id": "source-a", "source_fixture_id": "fixture-a",
        "source_record_hash": HASH, "competition_id": "league-a",
        "season_id": "league-a:2026-27", "lifecycle_status": "scheduled",
        "confirmation_status": "confirmed", "evidence_refs": ["official:fixture-page"],
        "source_publisher": "Competition organiser",
        "source_url": "https://official.example/fixture-a",
        "retrieved_at_utc": "2026-11-29T17:30:00Z",
        "payload_sha256": "b" * 64,
        "retained_artifact_ref": "artifact:official-schedule:123",
        "kickoff_date": "2026-11-30", "kickoff_time_local": "19:00",
        "kickoff_timezone": "Europe/London", "kickoff_at_utc": None,
        "reviewer_id": "reviewer-1", "reviewed_at_utc": NOW,
    }
    return {
        "registry_version": SCHEDULE_EVIDENCE_REGISTRY_VERSION,
        "generated_at_utc": NOW, "schedule_evidence": [{**row, **changes}],
    }


def assess(row=None, evidence=None, freshness_limit_hours=24):
    return build_fixture_readiness_assessment(
        [row or fixture()], canonical_fixture_projection=projection(),
        schedule_evidence_registry=evidence or schedule_registry(),
        generated_at_utc=NOW, freshness_limit_hours=freshness_limit_hours,
    )


def test_only_all_separate_evidence_axes_allow_readiness():
    row = assess()["records"][0]
    assert row["prediction_ready"] is True
    assert row["lifecycle_status"] == "scheduled"
    assert row["schedule_confirmation_status"] == "confirmed"
    assert row["kickoff_evidence_status"] == "exact"
    assert row["freshness_status"] == "fresh"
    assert row["canonical_fixture_id"] == CANONICAL_ID


def test_source_status_label_alone_does_not_confirm_schedule():
    result = assess(evidence={"registry_version": SCHEDULE_EVIDENCE_REGISTRY_VERSION, "generated_at_utc": NOW, "schedule_evidence": []})
    row = result["records"][0]
    assert row["source_reported_status"] == "scheduled"
    assert row["lifecycle_status"] == "unknown"
    assert row["schedule_confirmation_status"] == "unconfirmed"
    assert row["freshness_status"] == "unknown"
    assert row["schedule_evidence"] is None
    assert row["prediction_ready"] is False


def test_future_date_without_confirmed_schedule_is_not_ready():
    row = assess(evidence={"registry_version": SCHEDULE_EVIDENCE_REGISTRY_VERSION, "generated_at_utc": NOW, "schedule_evidence": []})["records"][0]
    assert row["prediction_ready"] is False
    assert "reviewed_schedule_confirmation_missing" in row["blockers"]


def test_stale_source_snapshot_blocks_readiness():
    row = assess(row=fixture(retrieved_at_utc="2026-11-27T00:00:00Z"))["records"][0]
    assert row["freshness_status"] == "stale"
    assert row["prediction_ready"] is False


def test_stale_schedule_evidence_blocks_readiness_even_when_fixture_snapshot_is_fresh():
    row = assess(evidence=schedule_registry(
        retrieved_at_utc="2026-11-28T17:00:00Z"
    ))["records"][0]
    assert row["schedule_evidence_freshness_status"] == "stale"
    assert row["freshness_status"] == "stale"
    assert "schedule_evidence_stale" in row["blockers"]
    assert row["prediction_ready"] is False


def test_future_schedule_evidence_retrieval_timestamp_blocks_readiness():
    row = assess(evidence=schedule_registry(
        retrieved_at_utc="2026-11-29T19:00:00Z",
        reviewed_at_utc="2026-11-29T19:30:00Z",
    ))["records"][0]
    assert row["schedule_evidence_freshness_status"] == "future_timestamp"
    assert row["schedule_evidence_age_hours"] == -1.0
    assert "schedule_evidence_retrieval_timestamp_in_future" in row["blockers"]
    assert row["prediction_ready"] is False


def test_schedule_evidence_requires_its_own_source_provenance():
    registry = schedule_registry()
    del registry["schedule_evidence"][0]["retrieved_at_utc"]
    with pytest.raises(FixtureReadinessError, match="retrieved_at_utc"):
        validate_schedule_evidence_registry(registry)


def test_missing_timezone_never_infers_utc():
    row = assess(evidence=schedule_registry(kickoff_timezone=None))["records"][0]
    assert row["kickoff_at_utc"] is None
    assert row["kickoff_evidence_status"] == "kickoff_timezone_missing"
    assert row["prediction_ready"] is False


def test_authoritative_schedule_timezone_can_complete_source_row_with_missing_timezone():
    row = assess(row=fixture(kickoff_timezone=""))["records"][0]
    assert row["kickoff_at_utc"] == "2026-11-30T19:00:00Z"
    assert row["kickoff_evidence_status"] == "exact"
    assert row["prediction_ready"] is True


def test_source_kickoff_disagreement_with_reviewed_schedule_blocks_readiness():
    row = assess(row=fixture(kickoff_time_local="20:00"))["records"][0]
    assert row["kickoff_evidence_status"] == "kickoff_source_schedule_conflict"
    assert row["schedule_confirmation_status"] == "conflicted"
    assert "source_fixture_kickoff_disagrees_with_reviewed_schedule" in row["blockers"]
    assert row["prediction_ready"] is False


def test_equivalent_utc_instants_with_different_local_zone_labels_do_not_conflict():
    row = assess(
        row=fixture(kickoff_timezone="UTC"),
        evidence=schedule_registry(kickoff_timezone="Europe/London"),
    )["records"][0]
    assert row["kickoff_at_utc"] == "2026-11-30T19:00:00Z"
    assert row["kickoff_evidence_status"] == "exact"
    assert row["schedule_confirmation_status"] == "confirmed"
    assert row["prediction_ready"] is True


def test_exact_schedule_utc_offset_is_normalized_and_can_resolve_local_time():
    row = assess(
        row=fixture(kickoff_date="2026-07-01", kickoff_time_local="20:00"),
        evidence=schedule_registry(
            kickoff_date="2026-07-01", kickoff_time_local="20:00",
            kickoff_timezone="Europe/London", kickoff_at_utc="2026-07-01T19:00:00+00:00",
        ),
    )["records"][0]
    assert row["kickoff_at_utc"] == "2026-07-01T19:00:00Z"
    assert row["kickoff_evidence_status"] == "exact"
    assert row["prediction_ready"] is True


def test_schedule_exact_utc_conflicting_with_its_local_fields_is_blocked():
    row = assess(evidence=schedule_registry(
        kickoff_at_utc="2026-11-30T20:00:00Z"
    ))["records"][0]
    assert row["kickoff_at_utc"] is None
    assert row["kickoff_evidence_status"] == "kickoff_schedule_utc_conflicts_with_local"
    assert row["prediction_ready"] is False


def test_source_and_reviewed_lifecycle_disagreement_is_conflicted():
    row = assess(row=fixture(status="postponed"))["records"][0]
    assert row["schedule_confirmation_status"] == "conflicted"
    assert row["prediction_ready"] is False


@pytest.mark.parametrize(
    ("source_status", "lifecycle_status"),
    [
        ("live", "live"),
        ("finished", "completed"),
        ("postponed", "postponed"),
        ("cancelled", "cancelled"),
        ("canceled", "cancelled"),
        ("abandoned", "abandoned"),
        ("TBD", "unknown"),
    ],
)
def test_non_scheduled_lifecycle_is_preserved_and_explicitly_blocked(source_status, lifecycle_status):
    row = assess(
        row=fixture(status=source_status),
        evidence=schedule_registry(lifecycle_status=lifecycle_status),
    )["records"][0]
    assert row["lifecycle_status"] == lifecycle_status
    assert row["schedule_confirmation_status"] == "confirmed"
    assert row["prediction_ready"] is False
    assert "fixture_lifecycle_not_scheduled" in row["blockers"]


def test_ambiguous_daylight_saving_kickoff_is_not_guessed():
    row = assess(
        row=fixture(kickoff_date="2026-10-25", kickoff_time_local="01:30"),
        evidence=schedule_registry(kickoff_date="2026-10-25", kickoff_time_local="01:30"),
    )["records"][0]
    assert row["kickoff_at_utc"] is None
    assert row["kickoff_evidence_status"] == "kickoff_local_time_ambiguous"
    assert row["prediction_ready"] is False


def test_nonexistent_daylight_saving_kickoff_is_not_guessed():
    row = assess(
        row=fixture(kickoff_date="2026-03-29", kickoff_time_local="01:30"),
        evidence=schedule_registry(kickoff_date="2026-03-29", kickoff_time_local="01:30"),
    )["records"][0]
    assert row["kickoff_at_utc"] is None
    assert row["kickoff_evidence_status"] == "kickoff_local_time_nonexistent"
    assert row["prediction_ready"] is False


def test_schedule_evidence_hash_mismatch_is_conflicted():
    row = assess(evidence=schedule_registry(source_record_hash="b" * 64))["records"][0]
    assert row["schedule_confirmation_status"] == "conflicted"
    assert row["lifecycle_status"] == "unknown"


def test_incomplete_provenance_blocks_readiness():
    row = assess(row=fixture(parser_version=""))["records"][0]
    assert row["provenance_status"] == "incomplete"
    assert row["prediction_ready"] is False


def test_future_retrieval_timestamp_is_not_fresh():
    row = assess(row=fixture(retrieved_at_utc="2026-11-29T19:00:00Z"))["records"][0]
    assert row["freshness_status"] == "future_timestamp"
    assert row["source_age_hours"] == -1.0
    assert row["prediction_ready"] is False


def test_freshness_threshold_must_be_explicitly_positive():
    with pytest.raises(FixtureReadinessError, match="ADP-01 value"):
        assess(freshness_limit_hours=0)


def test_freshness_threshold_cannot_exceed_or_override_adp01():
    with pytest.raises(FixtureReadinessError, match="ADP-01 value"):
        assess(freshness_limit_hours=36)


def test_duplicate_schedule_evidence_is_rejected():
    registry = schedule_registry()
    registry["schedule_evidence"].append(dict(registry["schedule_evidence"][0]))
    with pytest.raises(FixtureReadinessError, match="duplicate schedule evidence"):
        validate_schedule_evidence_registry(registry)


def test_contract_schema_accepts_assessment_and_registry():
    root = Path(__file__).resolve().parents[1]
    assessment_schema = json.loads((root / "contracts" / "fixture-readiness-assessment.v2.schema.json").read_text())
    evidence_schema = json.loads((root / "contracts" / "fixture-schedule-evidence.v2.schema.json").read_text())
    Draft202012Validator(assessment_schema, format_checker=FormatChecker()).validate(assess())
    Draft202012Validator(evidence_schema, format_checker=FormatChecker()).validate(schedule_registry())


def test_single_valid_provider_schedule_is_sufficient_for_readiness():
    """Regression test for the policy that one valid provider is sufficient.

    Evidence: tests/test_fixture_readiness_evidence.py:START-END
    - Excerpt: `def test_only_all_separate_evidence_axes_allow_readiness(): ... assert row["prediction_ready"] is True`
    """
    row = assess()["records"][0]
    assert row["prediction_ready"] is True
    assert row["schedule_confirmation_status"] == "confirmed"
    assert row["lifecycle_status"] == "scheduled"
    assert row["kickoff_evidence_status"] == "exact"
    assert row["freshness_status"] == "fresh"
    assert row["canonical_fixture_id"] == CANONICAL_ID


def test_invalid_source_evidence_blocks_readiness():
    """Negative test for invalid source evidence (missing schedule confirmation).

    Evidence: tests/test_fixture_readiness_evidence.py:START-END
    - Excerpt: `def test_future_date_without_confirmed_schedule_is_not_ready(): ... assert row["prediction_ready"] is False`
    """
    row = assess(evidence={"registry_version": SCHEDULE_EVIDENCE_REGISTRY_VERSION, "generated_at_utc": NOW, "schedule_evidence": []})["records"][0]
    assert row["prediction_ready"] is False
    assert "reviewed_schedule_confirmation_missing" in row["blockers"]
    assert row["schedule_confirmation_status"] == "unconfirmed"
    assert row["schedule_evidence"] is None
