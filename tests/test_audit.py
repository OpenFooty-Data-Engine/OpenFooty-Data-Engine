from openfooty.audit import audit_collection
from openfooty.csv_store import CsvStore


def _provenance():
    return {
        "source_id": "test-source",
        "source_url": "https://example.invalid/source.json",
        "retrieved_at_utc": "2026-11-17T07:00:00Z",
        "parser_version": "1",
    }


def test_audit_passes_for_consistent_fixture_and_result(tmp_path):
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
        "kickoff_date": "2026-11-17", "kickoff_time_local": "20:00",
        "kickoff_timezone": "", "status": "finished",
    }])
    store.write("results", [{
        **_provenance(), "fixture_id": "fixture", "home_score": "2",
        "away_score": "1", "result_status": "final",
    }])
    catalogue = {
        "source_id": "test-source",
        "competitions": [{
            "competition_id": "league", "name": "League", "expected_match_count": 1,
        }],
    }

    report = audit_collection(store, catalogue)
    assert report["summary"]["passed"] is True
    assert report["summary"]["fixtures"] == 1
    assert report["competitions_detail"][0]["completed_results"] == 1


def test_audit_rejects_fixture_count_and_missing_provenance(tmp_path):
    store = CsvStore(tmp_path)
    store.write("competitions", [{"competition_id": "league", "name": "League"}])
    catalogue = {
        "source_id": "test-source",
        "competitions": [{
            "competition_id": "league", "name": "League", "expected_match_count": 1,
        }],
    }

    report = audit_collection(store, catalogue)
    assert report["summary"]["passed"] is False
    assert any("fixture count mismatch" in error for error in report["errors"])
    assert any("provenance field" in error for error in report["errors"])


def test_audit_checks_derived_standings_and_team_performance(tmp_path):
    from openfooty.derived import derive_standings_and_performance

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
        "kickoff_date": "2026-11-17", "kickoff_time_local": "20:00",
        "kickoff_timezone": "", "status": "finished",
    }])
    store.write("results", [{
        **_provenance(), "fixture_id": "fixture", "home_score": "2",
        "away_score": "1", "result_status": "final",
    }])
    derived = derive_standings_and_performance(
        store.read("fixtures"), store.read("results"), store.read("teams"),
        calculated_at_utc="2026-11-17T07:00:00Z",
    )
    for dataset, rows in derived.items():
        store.write(dataset, rows)

    catalogue = {
        "source_id": "test-source",
        "competitions": [{
            "competition_id": "league", "name": "League", "expected_match_count": 1,
        }],
    }
    report = audit_collection(store, catalogue)
    assert report["summary"]["passed"] is True, report["errors"]
    assert report["summary"]["standings"] == 2
    assert report["summary"]["team_performance"] == 2

    invalid = store.read("team_performance")
    invalid[0]["points"] = "99"
    store.write("team_performance", invalid)
    report = audit_collection(store, catalogue)
    assert report["summary"]["passed"] is False
    assert any("points do not match" in error for error in report["errors"])
