import json
from datetime import date, datetime, timezone

import pytest

from openfooty.adapters.espn import collect_window, normalize_event


def _controls(path):
    permissions = {
        "discovery": True,
        "technical_evaluation": True,
        "quarantine_retention": True,
        "collection_retention": False,
        "canonical_ingestion": False,
        "analytics": False,
        "training": False,
        "evaluation": False,
        "prediction": False,
        "redistribution": False,
        "commercial_use": False,
    }
    path.write_text(json.dumps({
        "schema_version": 2,
        "global": {"enabled": True},
        "sources": {
            "espn": {
                "enabled": True,
                "status": "QUARANTINE_ONLY",
                "rights_status": "SYNTHETIC_TEST_SCOPE",
                "approved_use_scope": "Synthetic unit test quarantine scope only.",
                "activity_permissions": permissions,
                "model_readiness": {"training": False, "prediction": False},
            }
        },
    }), encoding="utf-8")
    return path


def _event(status="STATUS_SCHEDULED", state="pre", completed=False, home_score=None, away_score=None):
    return {
        "id": "401879227",
        "date": "2026-11-28T15:00Z",
        "season": {"year": 2026},
        "competitions": [{
            "venue": {"fullName": "Elland Road"},
            "timeValid": True,
            "status": {"type": {
                "name": status, "state": state, "completed": completed,
                "detail": "Sat, November 28th at 10:00 AM EST",
                "description": "Scheduled" if not completed else "Full Time",
            }},
            "competitors": [
                {"homeAway": "home", "score": home_score, "team": {"id": "357", "displayName": "Leeds United"}},
                {"homeAway": "away", "score": away_score, "team": {"id": "371", "displayName": "Coventry City"}},
            ],
        }],
    }


def test_normalize_preserves_source_identity_utc_venue_and_scheduled_state():
    row = normalize_event(
        _event(), league_slug="eng.1", retrieved_at_utc="2026-11-23T20:00:00Z"
    )
    assert row["source_event_id"] == "401879227"
    assert row["home_team"] == "Leeds United"
    assert row["away_team"] == "Coventry City"
    assert row["kickoff_utc"] == "2026-11-28T15:00:00Z"
    assert row["venue"] == "Elland Road"
    assert row["time_valid"] is True
    assert row["status"] == "scheduled"
    assert row["status_type"] == "STATUS_SCHEDULED"
    assert row["home_score"] is None
    assert row["away_score"] is None


def test_status_mapping_preserves_full_time_and_unknown_values():
    completed = normalize_event(
        _event("STATUS_FULL_TIME", "post", True, home_score="2", away_score="1"),
        league_slug="eng.1",
        retrieved_at_utc="2026-11-23T20:00:00Z",
    )
    second_half = normalize_event(
        _event("STATUS_SECOND_HALF", "in", False),
        league_slug="eng.1",
        retrieved_at_utc="2026-11-23T20:00:00Z",
    )
    state_fallback = normalize_event(
        _event("STATUS_UNRECOGNIZED", "in", False),
        league_slug="eng.1",
        retrieved_at_utc="2026-11-23T20:00:00Z",
    )
    unknown = normalize_event(
        _event("STATUS_UNRECOGNIZED", "post", True),
        league_slug="eng.1",
        retrieved_at_utc="2026-11-23T20:00:00Z",
    )
    assert completed["status"] == "completed"
    assert completed["status_completed"] is True
    assert completed["home_score"] == "2"
    assert completed["away_score"] == "1"
    assert second_half["status"] == "live"
    assert second_half["status_classification_basis"] == "provider_state"
    assert state_fallback["status"] == "live"
    assert state_fallback["status_classification_basis"] == "provider_state"
    assert unknown["status"] == "unknown"
    assert unknown["status_type"] == "STATUS_UNRECOGNIZED"
    assert unknown["status_classification_basis"] == "unmapped_status_type"


def test_normalize_rejects_missing_timezone_and_unqualified_league():
    event = _event()
    event["date"] = "2026-11-28T15:00:00"
    with pytest.raises(ValueError, match="explicit timezone"):
        normalize_event(event, league_slug="eng.1", retrieved_at_utc="2026-11-23T20:00:00Z")
    with pytest.raises(ValueError, match="Unqualified"):
        normalize_event(_event(), league_slug="fra.2", retrieved_at_utc="2026-11-23T20:00:00Z")


def test_collect_window_deduplicates_and_writes_quarantine_report(tmp_path):
    def fake_fetcher(slug, match_date):
        events = [_event()] if slug == "eng.1" and match_date == date(2026, 11, 28) else []
        return {
            "url": f"https://example.invalid/{slug}/{match_date:%Y%m%d}",
            "payload": {"leagues": [{"name": "Test"}], "events": events},
        }

    controls = _controls(tmp_path / "controls.json")
    result = collect_window(
        tmp_path,
        start_date=date(2026, 11, 28),
        days=1,
        fetcher=fake_fetcher,
        retrieved_at=datetime(2026, 11, 23, 20, 0, tzinfo=timezone.utc),
        control_path=controls,
    )
    assert result["fixture_count"] == 1
    assert result["request_count"] == 7
    report = json.loads((tmp_path / "espn_fixtures.json").read_text())
    assert report["request_budget"] == {
        "rolling_window_days": 7,
        "hard_cap": 50,
        "planned_max_per_collection": 49,
        "requests_used": 7,
        "policy": "durable rolling ledger; one weekly scheduled run; manual dispatch and reruns blocked",
    }
    assert report["storage_boundary"] == "quarantine_only"
    assert report["competition_count"] == 7
    assert report["competition_slugs"] == ["eng.1", "fra.1", "por.1", "esp.2", "ita.2", "ger.1", "uefa.champions"]
    assert report["duplicate_source_event_id_count"] == 0
    assert report["duplicate_natural_key_count"] == 0
    assert report["unique_natural_key_count"] == 1
    assert report["raw_payloads_retained"] is False
    assert report["canonical_ingestion"] is False
    assert report["prediction_use"] is False
    assert report["source_permissions"]["activity_permissions"]["quarantine_retention"] is True
    assert report["source_permissions"]["activity_permissions"]["prediction"] is False
    assert report["fixtures"][0]["source_event_id"] == "401879227"


def test_collect_window_rejects_duplicate_event_ids(tmp_path):
    def fake_fetcher(slug, match_date):
        events = [_event(), _event()] if slug == "eng.1" else []
        return {"url": "https://example.invalid", "payload": {"events": events}}

    controls = _controls(tmp_path / "controls.json")
    with pytest.raises(ValueError, match="duplicate fixtures"):
        collect_window(
            tmp_path,
            start_date=date(2026, 11, 28),
            days=1,
            fetcher=fake_fetcher,
            retrieved_at=datetime(2026, 11, 23, 20, 0, tzinfo=timezone.utc),
            control_path=controls,
        )


def test_collect_window_rejects_duplicate_natural_keys(tmp_path):
    def fake_fetcher(slug, match_date):
        if slug != "eng.1":
            return {"url": "https://example.invalid", "payload": {"events": []}}
        first = _event()
        second = _event()
        second["id"] = "different-provider-id"
        return {"url": "https://example.invalid", "payload": {"events": [first, second]}}

    controls = _controls(tmp_path / "controls.json")
    with pytest.raises(ValueError, match="duplicate fixtures"):
        collect_window(
            tmp_path,
            start_date=date(2026, 11, 28),
            days=1,
            fetcher=fake_fetcher,
            retrieved_at=datetime(2026, 11, 23, 20, 0, tzinfo=timezone.utc),
            control_path=controls,
        )


def test_compare_snapshots_flags_added_missing_kickoff_status_and_identity_changes():
    from openfooty.adapters.espn import compare_snapshots

    previous = {
        "fixtures": [
            {
                "source_event_id": "same",
                "kickoff_utc": "2026-11-28T15:00:00Z",
                "status_type": "STATUS_SCHEDULED",
                "status": "scheduled",
                "home_team_id": "357",
                "away_team_id": "371",
                "time_valid": True,
            },
            {
                "source_event_id": "missing",
                "kickoff_utc": "2026-11-29T15:00:00Z",
                "status_type": "STATUS_SCHEDULED",
                "status": "scheduled",
                "home_team_id": "1",
                "away_team_id": "2",
            },
        ]
    }
    current = [
        {
            "source_event_id": "same",
            "kickoff_utc": "2026-11-28T16:00:00Z",
            "status_type": "STATUS_FULL_TIME",
            "status": "completed",
            "home_team_id": "357",
            "away_team_id": "999",
            "time_valid": False,
        },
        {
            "source_event_id": "added",
            "kickoff_utc": "2026-11-30T15:00:00Z",
            "status_type": "STATUS_SCHEDULED",
            "status": "scheduled",
            "home_team_id": "3",
            "away_team_id": "4",
        },
    ]

    diff = compare_snapshots(previous, current)
    assert diff["counts"] == {
        "added": 1,
        "missing_from_current_window": 1,
        "kickoff_changed": 1,
        "status_changed": 1,
        "score_changed": 0,
        "time_valid_changed": 1,
        "identity_changed": 1,
    }
    assert diff["missing_event_ids_not_cancellation"] == ["missing"]
    assert diff["missing_means_cancelled"] is False
    assert diff["automatic_corrections"] == 0


def test_compare_snapshots_detects_lifecycle_state_change_with_same_status_type():
    from openfooty.adapters.espn import compare_snapshots

    previous_row = {
        "source_event_id": "same",
        "status_type": "STATUS_UNRECOGNIZED",
        "status_state": "pre",
        "status_completed": False,
        "status": "unknown",
        "status_classification_basis": "unmapped_status_type",
    }
    current_row = {
        **previous_row,
        "status_state": "in",
        "status": "live",
        "status_classification_basis": "provider_state",
    }
    diff = compare_snapshots({"fixtures": [previous_row]}, [current_row])

    assert diff["counts"]["status_changed"] == 1
    change = diff["status_changed"][0]
    assert change["previous_status_type"] == change["current_status_type"]
    assert change["previous_status_state"] == "pre"
    assert change["current_status_state"] == "in"
    assert change["previous_status"] == "unknown"
    assert change["current_status"] == "live"


def test_compare_snapshots_detects_score_changes_without_status_change():
    from openfooty.adapters.espn import compare_snapshots

    previous_row = {
        "source_event_id": "same",
        "status_type": "STATUS_FIRST_HALF",
        "status_state": "in",
        "status_completed": False,
        "status": "live",
        "status_classification_basis": "status_type",
        "home_score": "0",
        "away_score": "0",
    }
    current_row = {**previous_row, "home_score": "1"}

    diff = compare_snapshots({"fixtures": [previous_row]}, [current_row])

    assert diff["counts"]["status_changed"] == 0
    assert diff["counts"]["score_changed"] == 1
    assert diff["score_changed"] == [{
        "source_event_id": "same",
        "previous_home_score": "0",
        "current_home_score": "1",
        "previous_away_score": "0",
        "current_away_score": "0",
    }]


def test_compare_snapshots_requires_previous_fixture_list():
    from openfooty.adapters.espn import compare_snapshots

    with pytest.raises(ValueError, match="fixtures list"):
        compare_snapshots({}, [])


def test_compare_snapshots_establishes_baseline_when_competition_scope_changes():
    from openfooty.adapters.espn import compare_snapshots

    previous = {
        "season": "2026/27",
        "window": {"days": 7},
        "competitions": [{"slug": slug} for slug in ("eng.1", "fra.1", "por.1", "esp.2", "ita.2")],
        "fixtures": [{"source_event_id": "old"}],
    }
    current = [{"source_event_id": "new"}]
    current_slugs = ["eng.1", "fra.1", "por.1", "esp.2", "ita.2", "ger.1", "uefa.champions"]

    diff = compare_snapshots(
        previous,
        current,
        current_season="2026/27",
        current_competition_slugs=current_slugs,
        current_window_days=7,
    )

    assert diff["baseline"] is True
    assert diff["scope_mismatches"] == ["competition_slugs"]
    assert diff["previous_scope"]["competition_slugs"] == ["eng.1", "fra.1", "por.1", "esp.2", "ita.2"]
    assert diff["current_scope"]["competition_slugs"] == current_slugs
    assert "establishes a new baseline" in diff["reason"]
    assert "counts" not in diff
    assert diff["missing_means_cancelled"] is False
    assert diff["automatic_corrections"] == 0


def test_compare_snapshots_compares_only_when_season_competitions_and_window_match():
    from openfooty.adapters.espn import compare_snapshots

    row = {
        "source_event_id": "same",
        "kickoff_utc": "2026-11-28T15:00:00Z",
        "status_type": "STATUS_SCHEDULED",
        "status": "scheduled",
        "home_team_id": "357",
        "away_team_id": "371",
        "time_valid": True,
    }
    slugs = ["eng.1", "fra.1", "por.1", "esp.2", "ita.2", "ger.1", "uefa.champions"]
    previous = {
        "season": "2026/27",
        "window": {"days": 7},
        "competition_slugs": slugs,
        "fixtures": [row],
    }

    diff = compare_snapshots(
        previous,
        [dict(row)],
        current_season="2026/27",
        current_competition_slugs=slugs,
        current_window_days=7,
    )

    assert diff["baseline"] is False
    assert diff["scope_mismatches"] == []
    assert diff["counts"] == {
        "added": 0,
        "missing_from_current_window": 0,
        "kickoff_changed": 0,
        "status_changed": 0,
        "score_changed": 0,
        "time_valid_changed": 0,
        "identity_changed": 0,
    }
    assert diff["missing_means_cancelled"] is False


@pytest.mark.parametrize(
    ("slug", "name"),
    [("esp.2", "Spanish Segunda División"), ("ita.2", "Italian Serie B"), ("ger.1", "Bundesliga"), ("uefa.champions", "UEFA Champions League")],
)
def test_second_tier_competitions_are_qualified_for_quarantine(slug, name):
    row = normalize_event(
        _event(), league_slug=slug, retrieved_at_utc="2026-11-24T00:00:00Z"
    )
    assert row["competition_name"] == name
    assert row["time_valid"] is True


def test_ligue_2_remains_unqualified_until_exact_schedule_reconciliation():
    with pytest.raises(ValueError, match="Unqualified"):
        normalize_event(
            _event(), league_slug="fra.2", retrieved_at_utc="2026-11-24T00:00:00Z"
        )



def test_seven_day_window_uses_49_requests_within_hard_cap(tmp_path):
    controls = _controls(tmp_path / "controls.json")
    result = collect_window(
        tmp_path,
        start_date=date(2026, 11, 28),
        days=7,
        fetcher=lambda slug, match_date: {
            "url": f"https://example.invalid/{slug}/{match_date:%Y%m%d}",
            "payload": {"events": []},
        },
        retrieved_at=datetime(2026, 11, 23, 20, 0, tzinfo=timezone.utc),
        control_path=controls,
    )
    assert result["request_count"] == 49


def test_collect_window_enforces_total_request_budget(tmp_path):
    controls = _controls(tmp_path / "controls.json")
    with pytest.raises(ValueError, match="days between 1 and 7"):
        collect_window(
            tmp_path,
            start_date=date(2026, 11, 28),
            days=8,
            fetcher=lambda slug, match_date: {"url": "https://example.invalid", "payload": {"events": []}},
            retrieved_at=datetime(2026, 11, 23, 20, 0, tzinfo=timezone.utc),
            control_path=controls,
        )

def test_espn_workflow_uses_bounded_blacksmith_runner_and_durable_natural_run_publication():
    from pathlib import Path

    workflow = (
        Path(__file__).resolve().parents[1]
        / ".github"
        / "workflows"
        / "layer4-espn-fixture-quarantine.yml"
    ).read_text(encoding="utf-8")
    assert 'cron: "30 20 * * 0"' in workflow
    assert "OPENFOOTY_RUNNER_LABELS" in workflow
    assert "workflow_dispatch" not in workflow
    assert "github.run_attempt == 1" in workflow
    assert "openfooty.adapters.espn_budget" in workflow
    assert "request_budget_ledger.json" in workflow
    assert "Reserve rolling ESPN request budget durably before provider calls" in workflow
    assert "git push origin HEAD:diagnostics-reports" in workflow
    assert "CHARGED_BEFORE_COLLECTION" not in workflow
    assert "concurrency:" in workflow
    assert "cancel-in-progress: false" in workflow
    assert "--days 7" in workflow
    assert "inputs.days" not in workflow
    assert "contents: write" in workflow
    assert "retention-days: 7" in workflow
    assert "github.event_name == 'schedule'" in workflow
    assert "diagnostics/espn/runs" in workflow
    assert "git push origin diagnostics-reports" in workflow

