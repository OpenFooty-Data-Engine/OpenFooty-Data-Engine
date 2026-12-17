from openfooty.audit import audit_collection
from openfooty.csv_store import CsvStore


def _provenance():
    return {
        "source_id": "test-source",
        "source_url": "https://example.invalid/source.json",
        "retrieved_at_utc": "2026-11-17T07:00:00Z",
        "parser_version": "1",
    }


def _base_store(tmp_path, *, kickoff_date="2026-11-17"):
    store = CsvStore(tmp_path)
    store.write("competitions", [{
        **_provenance(), "competition_id": "league", "name": "League",
    }])
    store.write("seasons", [{
        **_provenance(), "season_id": "league:2026", "competition_id": "league",
    }])
    store.write("teams", [
        {**_provenance(), "team_id": "home", "name": "Home"},
        {**_provenance(), "team_id": "away", "name": "Away"},
    ])
    store.write("fixtures", [{
        **_provenance(), "fixture_id": "fixture", "competition_id": "league",
        "season_id": "league:2026", "home_team_id": "home", "away_team_id": "away",
        "kickoff_date": kickoff_date, "kickoff_time_local": "20:00",
        "kickoff_timezone": "", "status": "finished",
    }])
    store.write("results", [{
        **_provenance(), "fixture_id": "fixture", "home_score": "2",
        "away_score": "1", "result_status": "final",
    }])
    return store


def _catalogue():
    return {
        "source_id": "test-source",
        "competitions": [{
            "competition_id": "league", "name": "League", "expected_match_count": 1,
        }],
    }


def test_audit_passes_for_consistent_fixture_and_result(tmp_path):
    store = _base_store(tmp_path)
    report = audit_collection(
        store, _catalogue(), retrieved_at_utc="2026-11-17T07:00:00Z"
    )
    assert report["summary"]["passed"] is True
    assert report["audit_version"] == "4"
    assert report["summary"]["fixtures"] == 1
    assert report["competitions_detail"][0]["completed_results"] == 1
    assert report["competitions_detail"][0]["fixture_catalogue_coverage_percent"] == 100.0
    assert report["competitions_detail"][0]["result_coverage_percent"] == 100.0
    assert report["competitions_detail"][0]["past_result_coverage_percent"] is None
    assert report["competitions_detail"][0]["latest_completed_result_date"] == "2026-11-17"
    assert report["summary"]["warnings"] == 0


def test_audit_warns_when_results_are_stale_and_past_fixtures_are_unreported(tmp_path):
    store = _base_store(tmp_path, kickoff_date="2026-09-20")
    store.write("fixtures", store.read("fixtures") + [{
        **_provenance(), "fixture_id": "unreported", "competition_id": "league",
        "season_id": "league:2026", "home_team_id": "home", "away_team_id": "away",
        "kickoff_date": "2026-10-01", "kickoff_time_local": "",
        "kickoff_timezone": "", "status": "result_not_reported",
    }])
    catalogue = _catalogue()
    catalogue["competitions"][0]["expected_match_count"] = 2

    report = audit_collection(
        store, catalogue, retrieved_at_utc="2026-11-17T07:00:00Z"
    )
    detail = report["competitions_detail"][0]
    assert report["summary"]["passed"] is True
    assert detail["latest_completed_result_date"] == "2026-09-20"
    assert detail["latest_result_age_days"] == 58
    assert detail["past_fixture_count"] == 2
    assert detail["past_fixtures_with_results"] == 1
    assert detail["past_fixtures_without_results"] == 1
    assert detail["past_result_coverage_percent"] == 50.0
    assert detail["fixture_catalogue_coverage_percent"] == 100.0
    assert detail["coverage_percent"] == 100.0  # legacy alias: fixture catalogue only
    assert detail["result_coverage_percent"] == 50.0
    assert detail["future_fixture_count"] == 0
    assert detail["future_fixtures_without_results"] == 0
    assert any("freshness threshold" in warning for warning in report["warnings"])
    assert any("past-dated fixtures without results" in warning for warning in report["warnings"])


def test_audit_rejects_fixture_count_and_missing_provenance(tmp_path):
    store = CsvStore(tmp_path)
    store.write("competitions", [{"competition_id": "league", "name": "League"}])
    catalogue = _catalogue()

    report = audit_collection(store, catalogue)
    assert report["summary"]["passed"] is False
    assert any("fixture count mismatch" in error for error in report["errors"])
    assert any("provenance field" in error for error in report["errors"])


def test_audit_checks_derived_standings_and_team_performance(tmp_path):
    from openfooty.derived import derive_standings_and_performance

    store = _base_store(tmp_path)
    derived = derive_standings_and_performance(
        store.read("fixtures"), store.read("results"), store.read("teams"),
        calculated_at_utc="2026-11-17T07:00:00Z",
    )
    for dataset, rows in derived.items():
        store.write(dataset, rows)

    report = audit_collection(
        store, _catalogue(), retrieved_at_utc="2026-11-17T07:00:00Z"
    )
    assert report["summary"]["passed"] is True, report["errors"]
    assert report["summary"]["standings"] == 2
    assert report["summary"]["team_performance"] == 2

    invalid = store.read("team_performance")
    invalid[0]["points"] = "99"
    store.write("team_performance", invalid)
    report = audit_collection(
        store, _catalogue(), retrieved_at_utc="2026-11-17T07:00:00Z"
    )
    assert report["summary"]["passed"] is False
    assert any("points do not match" in error for error in report["errors"])


def test_audit_allows_canonical_competitions_outside_the_catalogue(tmp_path):
    store = _base_store(tmp_path)
    store.write("competitions", store.read("competitions") + [{
        **_provenance(), "competition_id": "official-cup", "name": "Official Cup",
    }])

    report = audit_collection(
        store, _catalogue(), retrieved_at_utc="2026-11-17T07:00:00Z"
    )

    assert report["summary"]["passed"] is True
    assert any(
        "outside the catalogue" in warning for warning in report["warnings"]
    )
