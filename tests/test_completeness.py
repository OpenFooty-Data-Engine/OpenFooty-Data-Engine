from __future__ import annotations

from openfooty.completeness import build_field_completeness
from openfooty.csv_store import CsvStore


def _prov():
    return {
        "source_id": "openfootball",
        "source_url": "https://example.invalid/data",
        "retrieved_at_utc": "2026-11-20T10:00:00Z",
        "parser_version": "1",
        "record_hash": "a" * 64,
    }


def test_field_completeness_measures_present_and_missing_fields(tmp_path):
    store = CsvStore(tmp_path)
    store.write("seasons", [{
        **_prov(), "season_id": "eng-pl:2026-27", "competition_id": "eng-pl",
        "season_name": "2026-27", "is_current": "true",
    }])
    store.write("fixtures", [{
        **_prov(), "fixture_id": "f1", "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27", "home_team_id": "h", "away_team_id": "a",
        "kickoff_date": "2026-12-20", "kickoff_time_local": "15:00",
        "kickoff_timezone": "", "status": "scheduled", "venue": "", "round": "1",
    }])
    store.write("results", [{
        **_prov(), "fixture_id": "f1", "home_score": "", "away_score": "",
        "half_time_home_score": "", "half_time_away_score": "", "result_status": "",
    }])
    store.write("source_observations", [{
        **_prov(), "observation_id": "o1", "dataset": "fixtures",
        "entity_key": "eng-pl|2026-12-20|h|a", "field_name": "venue",
        "observed_value": "Stadium", "observed_at_utc": "2026-11-20T10:00:00Z",
    }])

    report = build_field_completeness(
        store, generated_at_utc="2026-11-21T00:00:00Z", freshness_days=21
    )
    cells = {
        (cell["competition_id"], cell["dataset"], cell["field_name"]): cell
        for cell in report["competition_field_matrix"]
    }
    assert cells[("eng-pl", "fixtures", "status")]["status"] == "COMPLETE"
    assert cells[("eng-pl", "fixtures", "venue")]["status"] == "MISSING"
    assert cells[("eng-pl", "results", "home_score")]["status"] == "MISSING"
    assert report["summary"]["current_season_fixtures"] == 1
    assert report["summary"]["provider_observation_cells"] == 1
    assert report["summary"]["overall_completeness"] < 1


def test_field_completeness_uses_no_denominator_for_absent_datasets(tmp_path):
    store = CsvStore(tmp_path)
    store.write("seasons", [{
        **_prov(), "season_id": "eng-pl:2026-27", "competition_id": "eng-pl",
        "season_name": "2026-27", "is_current": "true",
    }])
    store.write("fixtures", [{
        **_prov(), "fixture_id": "f1", "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27", "home_team_id": "h", "away_team_id": "a",
        "kickoff_date": "2026-12-20", "kickoff_time_local": "15:00",
        "kickoff_timezone": "Europe/London", "status": "scheduled",
        "venue": "Stadium", "round": "1",
    }])
    report = build_field_completeness(store, generated_at_utc="2026-11-21T00:00:00Z")
    cells = {
        (cell["competition_id"], cell["dataset"], cell["field_name"]): cell
        for cell in report["competition_field_matrix"]
    }
    assert cells[("eng-pl", "standings", "points")]["status"] == "NO_DENOMINATOR"


def test_target_competition_without_fixtures_still_appears_in_matrix(tmp_path):
    store = CsvStore(tmp_path)
    store.write("seasons", [{
        **_prov(), "season_id": "eng-pl:2026-27", "competition_id": "eng-pl",
        "season_name": "2026-27", "is_current": "true",
    }])
    store.write("fixtures", [{
        **_prov(), "fixture_id": "f1", "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27", "home_team_id": "h", "away_team_id": "a",
        "kickoff_date": "2026-12-20", "kickoff_time_local": "15:00",
        "kickoff_timezone": "Europe/London", "status": "scheduled",
        "venue": "Stadium", "round": "1",
    }])

    report = build_field_completeness(
        store,
        generated_at_utc="2026-11-21T00:00:00Z",
        target_competitions=["eng-pl", "de-bundesliga"],
    )

    competitions = {cell["competition_id"] for cell in report["competition_field_matrix"]}
    assert competitions == {"eng-pl", "de-bundesliga"}
    assert report["summary"]["competitions_without_fixtures"] == 1
    assert report["summary"]["target_competitions"] == 2


def test_statistics_freshness_and_provenance_are_measured_independently(tmp_path):
    store = CsvStore(tmp_path)
    store.write("seasons", [{
        **_prov(), "season_id": "eng-pl:2026-27", "competition_id": "eng-pl",
        "season_name": "2026-27", "is_current": "true",
    }])
    store.write("fixtures", [{
        **_prov(), "fixture_id": "f1", "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27", "home_team_id": "h", "away_team_id": "a",
        "kickoff_date": "2026-12-20", "kickoff_time_local": "15:00",
        "kickoff_timezone": "Europe/London", "status": "scheduled",
        "venue": "Stadium", "round": "1",
    }])
    store.write("match_statistics", [
        {
            **_prov(), "fixture_id": "f1", "team_id": "h", "statistic": "shots",
            "value": "10", "source_url": "", "retrieved_at_utc": "2026-11-01T00:00:00Z",
        },
        {
            **_prov(), "fixture_id": "f1", "team_id": "a", "statistic": "shots",
            "value": "8", "source_url": "https://example.test/stats",
            "retrieved_at_utc": "2026-11-20T10:00:00Z",
        },
    ])

    report = build_field_completeness(
        store,
        generated_at_utc="2026-11-21T00:00:00Z",
        freshness_days=7,
        target_competitions=["eng-pl"],
    )
    cells = {
        (cell["dataset"], cell["field_name"]): cell
        for cell in report["competition_field_matrix"]
        if cell["competition_id"] == "eng-pl"
    }
    coverage = cells[("match_statistics", "fixture_statistics_present")]
    assert coverage["present"] == 1
    assert coverage["with_source_url"] == 1
    assert coverage["fresh"] == 1
    shots = cells[("match_statistics", "shots")]
    assert shots["present"] == 1
    assert shots["with_source_url"] == 1
    assert shots["fresh"] == 1


def test_statistics_cells_report_priority_conflicts_and_scope(tmp_path):
    store = CsvStore(tmp_path)
    store.write("seasons", [{
        **_prov(), "season_id": "eng-pl:2026-27", "competition_id": "eng-pl",
        "season_name": "2026-27", "is_current": "true",
    }])
    store.write("fixtures", [{
        **_prov(), "fixture_id": "f1", "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27", "home_team_id": "h", "away_team_id": "a",
        "kickoff_date": "2026-12-20", "kickoff_time_local": "15:00",
        "kickoff_timezone": "Europe/London", "status": "scheduled",
        "venue": "Stadium", "round": "1",
    }])
    store.write("match_statistics", [
        {**_prov(), "fixture_id": "f1", "team_id": "h", "statistic": "shots",
         "value": "10", "unit": "count", "parser_version": "espn-match-statistics-v2"},
        {**_prov(), "fixture_id": "f1", "team_id": "h", "statistic": "shots",
         "value": "11", "unit": "count", "parser_version": "espn-match-statistics-v2"},
    ])
    report = build_field_completeness(
        store, generated_at_utc="2026-11-21T00:00:00Z", target_competitions=["eng-pl"],
    )
    cells = {
        (cell["dataset"], cell["field_name"]): cell
        for cell in report["competition_field_matrix"]
        if cell["competition_id"] == "eng-pl"
    }
    shots = cells[("match_statistics", "shots")]
    assert shots["priority"] == 1
    assert shots["unit"] == "count"
    assert shots["conflict_count"] == 0
    assert shots["full_match_confirmed"] == 1
    assert shots["qualification_status"] in {"NOT_APPROVED", "SCOPE_EMPTY"}
    assert report["summary"]["statistics_scope_status"] == "SCOPE_EMPTY"
    assert report["summary"]["statistics_conflict_count"] == 0


def test_espn_qualification_matrix_marks_bundesliga_and_unsupported_targets():
    from openfooty.completeness import load_espn_qualified_competitions

    qualified = {row["competition_id"] for row in load_espn_qualified_competitions()}
    assert "de-bundesliga" in qualified
    assert "eng-pl" in qualified
    assert "esp-la-liga" not in qualified
