from datetime import datetime, timezone

from openfooty.fixture_status_reconciliation import (
    normalize_lifecycle_status,
    reconcile_lifecycle_statuses,
    validate_status_transition,
)
from openfooty.kickoff_clock_recovery import (
    DATE_KNOWN,
    TIME_PUBLISHED,
    VERIFIED_KICKOFF_UTC,
    WAITING_FOR_OFFICIAL_TIME,
    classify_clock_state,
)
from openfooty.past_fixture_reconciliation import (
    COMPLETED,
    STALE_SCHEDULE,
    reconcile_past_fixtures,
)
from openfooty.prediction_readiness_diagnostics import diagnose_prediction_readiness

NOW = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)


def _fixture(**overrides):
    row = {
        "fixture_id": "f1",
        "competition_id": "eng-championship",
        "home_team_id": "home",
        "away_team_id": "away",
        "kickoff_date": "2026-12-20",
        "kickoff_time_local": "15:00",
        "kickoff_timezone": "Europe/London",
        "status": "scheduled",
        "venue": "",
        "source_id": "openfootball",
        "source_url": "https://example.test/source",
    }
    row.update(overrides)
    return row


def test_clock_states_distinguish_date_from_published_time():
    assert classify_clock_state(_fixture(), now_utc=NOW)["clock_state"] == VERIFIED_KICKOFF_UTC
    assert classify_clock_state(
        _fixture(kickoff_timezone=""), now_utc=NOW
    )["clock_state"] == TIME_PUBLISHED
    assert classify_clock_state(
        _fixture(kickoff_time_local=""), now_utc=NOW
    )["clock_state"] == DATE_KNOWN
    assert classify_clock_state(
        _fixture(kickoff_time_local=""),
        publication_state="OFFICIAL_DATE_ONLY",
        now_utc=NOW,
    )["clock_state"] == WAITING_FOR_OFFICIAL_TIME


def test_past_fixture_classification_never_deletes_and_blocks_future_queue():
    report = reconcile_past_fixtures(
        [
            _fixture(fixture_id="past", kickoff_date="2026-12-01", status="unknown", home_team_id="h1", away_team_id="a1"),
            _fixture(fixture_id="done", kickoff_date="2026-12-01", status="completed", home_team_id="h2", away_team_id="a2"),
            _fixture(fixture_id="future", kickoff_date="2026-12-20", home_team_id="h3", away_team_id="a3"),
        ],
        [],
        now_utc=NOW,
    )
    by_id = {row["fixture_id"]: row for row in report["fixtures"]}
    assert by_id["past"]["classification"] == STALE_SCHEDULE
    assert by_id["past"]["prediction_eligible"] is False
    assert by_id["done"]["classification"] == COMPLETED
    assert by_id["done"]["prediction_eligible"] is False
    assert by_id["future"]["prediction_eligible"] is True


def test_lifecycle_transition_validation_rejects_exceptional_changes():
    assert normalize_lifecycle_status("FullTime") == "COMPLETED"
    assert validate_status_transition("SCHEDULED", "LIVE")["valid"] is True
    assert validate_status_transition("COMPLETED", "SCHEDULED") == {
        "valid": False,
        "exceptional": True,
        "reason": "AUTHORITATIVE_CORRECTION_REQUIRED",
    }
    assert validate_status_transition("POSTPONED", "SCHEDULED")["valid"] is False


def test_lifecycle_reconciliation_uses_grounded_observations_only():
    report = reconcile_lifecycle_statuses(
        [_fixture(status="unknown")],
        [
            {
                "fixture_id": "f1",
                "observed_value": "Postponed",
                "source_url": "https://example.test/match",
                "retrieved_at_utc": "2026-12-16T09:00:00Z",
            }
        ],
    )
    assert report["changes"][0]["new_status"] == "POSTPONED"
    assert report["fixtures"][0]["status"] == "POSTPONED"

    ungrounded = reconcile_lifecycle_statuses(
        [_fixture(status="unknown")],
        [{"fixture_id": "f1", "observed_value": "Postponed"}],
    )
    assert ungrounded["changes"] == []
    assert ungrounded["fixtures"][0]["status"] == "unknown"


def test_readiness_reports_dimensions_and_recovery_owner():
    report = diagnose_prediction_readiness(
        [
            _fixture(fixture_id="ready"),
            _fixture(fixture_id="no-clock", kickoff_time_local=""),
            _fixture(fixture_id="past", kickoff_date="2026-12-01"),
        ],
        now_utc=NOW,
    )
    by_id = {row["fixture_id"]: row for row in report["fixtures"]}
    assert by_id["ready"]["prediction_ready"] is True
    assert by_id["no-clock"]["primary_blocker"] == "MISSING_KICKOFF_CLOCK"
    assert by_id["no-clock"]["recovery_owner"] == "OFFICIAL_SCHEDULE_WORKER"
    assert by_id["past"]["primary_blocker"] == "KICKOFF_DATE_IN_PAST"
    assert by_id["past"]["recovery_owner"] == "PAST_FIXTURE_RECONCILIATION_WORKER"
    assert report["by_competition"]["eng-championship"]["fixtures"] == 3


def test_readiness_requires_measured_history_when_requested():
    report = diagnose_prediction_readiness(
        [_fixture(fixture_id="ready")],
        now_utc=NOW,
        require_history=True,
    )
    assert report["fixtures"][0]["prediction_ready"] is False
    assert (
        report["fixtures"][0]["primary_blocker"]
        == "HISTORICAL_FEATURE_COVERAGE_UNMEASURED"
    )


def test_history_feature_counts_uses_prior_final_results_only():
    from openfooty.prediction_readiness_diagnostics import history_feature_counts

    fixtures = [
        _fixture(fixture_id="f1", kickoff_date="2026-12-01"),
        _fixture(fixture_id="f2", kickoff_date="2026-12-08"),
        _fixture(fixture_id="f3", kickoff_date="2026-12-15"),
    ]
    results = [
        {"fixture_id": "f1", "result_status": "final", "home_score": "1", "away_score": "0"},
        {"fixture_id": "f2", "result_status": "final", "home_score": "2", "away_score": "2"},
    ]
    counts = history_feature_counts(fixtures, results)
    assert counts["f2"] == 1
    assert counts["f3"] == 2


def test_completed_lifecycle_is_not_prediction_eligible():
    report = diagnose_prediction_readiness(
        [_fixture(fixture_id="completed", status="completed")],
        now_utc=NOW,
    )
    assert report["fixtures"][0]["prediction_ready"] is False
    assert report["fixtures"][0]["primary_blocker"] == "LIFECYCLE_NOT_ELIGIBLE"


def test_field_provenance_must_cover_required_fields():
    report = diagnose_prediction_readiness(
        [_fixture(fixture_id="f1")],
        now_utc=NOW,
        provenance_rows=[
            {
                "fixture_id": "f1",
                "field_name": "kickoff_time_local",
                "source_id": "official",
                "source_url": "https://example.test",
                "provenance_status": "VERIFIED",
            }
        ],
        required_provenance_fields=("status",),
    )
    assert report["fixtures"][0]["prediction_ready"] is False
    assert report["fixtures"][0]["primary_blocker"] == "MISSING_FIELD_PROVENANCE"
