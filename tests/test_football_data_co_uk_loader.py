from __future__ import annotations

from datetime import date, datetime, timezone

import pytest

from loader import football_data_co_uk_loader as loader


def fixture_row(**overrides):
    row = {
        "fixture_id": "00000000-0000-0000-0000-000000000001",
        "fixture_key": "es-segunda-division:2025-26:home-away",
        "home_team_id": "home-id",
        "away_team_id": "away-id",
        "fixture_date": date(2025, 8, 16),
        "kickoff_utc": datetime(2025, 8, 16, 14, 0, tzinfo=timezone.utc),
        "local_kickoff": None,
        "timezone_name": None,
        "accepted_result_count": 0,
        "accepted_home_score": None,
        "accepted_away_score": None,
    }
    row.update(overrides)
    return row


def team_map():
    return {
        "home fc": {"team_id": "home-id", "team_key": "home-fc"},
        "away fc": {"team_id": "away-id", "team_key": "away-fc"},
    }


def build(rows, fixture=None, perimeters=None, authorized_metrics=None, existing_stats=None):
    return loader.build_items(
        rows,
        team_map(),
        [fixture or fixture_row()],
        league="SP2",
        season_code="2526",
        season_key="es-segunda-division:2025-26",
        competition_key="es-segunda-division",
        source_url="https://www.football-data.co.uk/mmz4281/2526/SP2.csv",
        file_sha256="a" * 64,
        retrieved_at="2026-12-24T10:00:00Z",
        perimeters=perimeters or {"result"},
        authorized_metrics=authorized_metrics or set(),
        existing_stats=existing_stats or {},
    )


def source_row(**overrides):
    row = {
        "Date": "16/08/25",
        "Time": "15:00",
        "HomeTeam": "Home FC",
        "AwayTeam": "Away FC",
        "FTHG": "2",
        "FTAG": "1",
        "HS": "12",
        "AS": "8",
        "HST": "5",
        "AST": "3",
        "HC": "6",
        "AC": "4",
        "HF": "9",
        "AF": "11",
        "HY": "1",
        "AY": "2",
        "HR": "0",
        "AR": "0",
    }
    row.update(overrides)
    return row


def test_season_code_and_csv_values_parse():
    assert loader.season_suffix_to_label("2526") == "2025-26"
    assert loader.parse_date("16/08/25") == "2025-08-16"
    assert loader.parse_int("2") == 2
    assert loader.parse_int("") is None
    assert loader.parse_int("2.5") is None


def test_missing_result_builds_evidence_bound_item():
    items, unmatched, differences, skipped, blocked = build([source_row()])
    assert len(items) == 1
    assert items[0]["perimeter"] == "result"
    assert items[0]["natural_key"]["result_basis"] == "regulation"
    assert items[0]["payload"] == {"home_score": 2, "away_score": 1}
    assert items[0]["evidence"]["source_key"] == "football-data-co-uk"
    assert items[0]["evidence"]["content_sha256"] == "a" * 64
    assert items[0]["evidence"]["claim"]["hash_scope"] == "whole_file"
    assert unmatched == []
    assert differences == []
    assert skipped == []
    assert blocked == []


def test_existing_accepted_result_is_not_overwritten():
    items, _, differences, skipped, _ = build(
        [source_row()],
        fixture_row(accepted_result_count=1, accepted_home_score=2, accepted_away_score=1),
    )
    assert items == []
    assert differences == []
    assert skipped[0]["reason"] == "accepted_result_already_matches"


def test_conflicting_accepted_result_is_reported():
    items, _, differences, _, _ = build(
        [source_row()],
        fixture_row(accepted_result_count=1, accepted_home_score=1, accepted_away_score=1),
    )
    assert items == []
    assert differences[0]["reason"] == "accepted_result_conflict_no_overwrite"
    assert differences[0]["database_value"] == "1-1"
    assert differences[0]["source_value"] == "2-1"


def test_unmapped_team_is_not_guessed():
    items, unmatched, _, _, _ = loader.build_items(
        [source_row()],
        {"home fc": team_map()["home fc"]},
        [fixture_row()],
        league="SP2",
        season_code="2526",
        season_key="es-segunda-division:2025-26",
        competition_key="es-segunda-division",
        source_url="https://www.football-data.co.uk/mmz4281/2526/SP2.csv",
        file_sha256="a" * 64,
        retrieved_at="2026-12-24T10:00:00Z",
        perimeters={"result"},
        authorized_metrics=set(),
        existing_stats={},
    )
    assert items == []
    assert unmatched[0]["reason"] == "team_name_not_in_verified_map"


def test_statistics_are_blocked_when_no_active_canonical_definition():
    items, _, _, _, blocked = build(
        [source_row()],
        perimeters={"team_statistic"},
        authorized_metrics=set(),
    )
    assert items == []
    assert {row["metric_key"] for row in blocked} == set(loader.METRIC_COLUMNS)
    assert all("active canonical team-scope statistic definition" in row["reason"] for row in blocked)


def test_authorized_statistics_use_existing_team_keys():
    items, _, _, _, blocked = build(
        [source_row()],
        perimeters={"team_statistic"},
        authorized_metrics={"shots"},
    )
    assert {row["metric_key"] for row in blocked} == set(loader.METRIC_COLUMNS) - {"shots"}
    assert len(items) == 2
    assert {item["natural_key"]["team_key"] for item in items} == {"home-fc", "away-fc"}
    assert {item["natural_key"]["team_id"] for item in items} == {"home-id", "away-id"}
    assert {item["natural_key"]["metric_key"] for item in items} == {"shots"}
    assert all(item["payload"]["semantics"] == "full_time_team_total" for item in items)
    assert all(item["payload"]["valid_at"] == "2025-08-16T14:00:00Z" for item in items)


def test_statistics_are_skipped_when_fixture_has_no_kickoff_valid_at():
    items, _, _, skipped, _ = build(
        [source_row()],
        fixture=fixture_row(kickoff_utc=None),
        perimeters={"team_statistic"},
        authorized_metrics={"shots"},
    )
    assert items == []
    assert skipped[0]["reason"] == "fixture_kickoff_missing_no_team_statistic_valid_at"


def test_batch_ids_are_deterministic_and_distinct_per_chunk():
    first = loader.batch_id_for("https://example.test/x.csv", "a" * 64, 0)
    replay = loader.batch_id_for("https://example.test/x.csv", "a" * 64, 0)
    second = loader.batch_id_for("https://example.test/x.csv", "a" * 64, 1)
    assert first == replay
    assert first != second

def test_duplicate_source_rows_for_same_fixture_are_not_submitted_twice():
    rows = [source_row(), source_row()]
    items, _, _, skipped, _ = build(rows)
    assert len(items) == 1
    assert any(row["reason"] == "duplicate_source_fixture_row" for row in skipped)


def test_duplicate_source_rows_with_conflicting_scores_are_reported():
    rows = [source_row(), source_row(FTHG="3", FTAG="0")]
    items, _, differences, _, _ = build(rows)
    assert len(items) == 1
    assert any(row["reason"] == "duplicate_source_fixture_rows_conflict" for row in differences)

def test_loader_source_scope_is_exactly_owner_approved():
    loader.check_approved_scope("SP2", "2526", "es-segunda-division")
    with pytest.raises(RuntimeError, match="not in the explicit"):
        loader.check_approved_scope("SP2", "2627", "es-segunda-division")

def test_github_cadence_guard_has_safe_local_fallback(monkeypatch):
    monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.delenv("GITHUB_RUN_ID", raising=False)
    assert loader.check_github_run_limit() == {
        "mode": "local_execution",
        "recent_runs": None,
        "run_times": [],
    }

def test_exact_database_alias_suggestions_are_safe_and_never_overwrite_reviewed_map():
    reviewed = {"home fc": {"team_id": "reviewed-id", "team_key": "reviewed-key"}}
    suggestions = [
        {
            "source_name": "Home FC",
            "country_code": "ES",
            "existing_team_id": "other-id",
            "existing_team_key": "other-key",
            "status": "matched",
        },
        {
            "source_name": "Away FC",
            "country_code": "ES",
            "existing_team_id": "away-id",
            "existing_team_key": "away-key",
            "status": "matched",
        },
        {
            "source_name": "Unknown FC",
            "country_code": "ES",
            "existing_team_id": "",
            "existing_team_key": "",
            "status": "unmatched",
        },
        {
            "source_name": "Needs Key FC",
            "country_code": "ES",
            "existing_team_id": "needs-id",
            "existing_team_key": "",
            "status": "needs_key",
        },
    ]
    merged = loader.merge_exact_team_suggestions(reviewed, suggestions)
    assert merged["home fc"] == {"team_id": "reviewed-id", "team_key": "reviewed-key"}
    assert merged["away fc"] == {"team_id": "away-id", "team_key": "away-key"}
    assert "unknown fc" not in merged
    assert "needs key fc" not in merged

def test_effective_session_count_deduplicates_committed_workflow_evidence():
    database_sessions = [
        "2026-12-21T15:56:00+00:00",
        "2026-12-24T13:40:00+00:00",
    ]
    workflow_runs = ["2026-12-24T13:35:00+00:00"]
    assert loader.effective_collection_session_count(database_sessions, workflow_runs) == 2


def test_effective_session_count_blocks_two_workflow_runs_plus_prior_source_session():
    database_sessions = ["2026-12-21T15:56:00+00:00"]
    workflow_runs = [
        "2026-12-24T13:35:00+00:00",
        "2026-12-25T13:35:00+00:00",
    ]
    assert loader.effective_collection_session_count(database_sessions, workflow_runs) == 3


def test_effective_session_count_counts_dry_run_without_database_evidence():
    assert loader.effective_collection_session_count(
        [],
        ["2026-12-24T13:35:00+00:00"],
    ) == 1

def test_workflow_rerun_attempt_is_blocked(monkeypatch):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "2")
    with pytest.raises(RuntimeError, match="reruns are disabled"):
        loader.ensure_first_attempt()


def test_first_workflow_attempt_is_allowed(monkeypatch):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "1")
    loader.ensure_first_attempt()

def test_weekly_collection_session_limit_is_configured_as_two():
    assert loader.read_config()["max_collection_sessions_per_rolling_7_days"] == 2
