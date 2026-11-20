from openfooty.coverage import build_current_season_coverage
from openfooty.csv_store import CsvStore


def _prov(source="provider", retrieved="2026-11-20T10:00:00Z"):
    return {
        "source_id": source,
        "source_url": "https://example.invalid/data",
        "retrieved_at_utc": retrieved,
        "parser_version": "1",
    }


def test_current_season_coverage_counts_rows_and_does_not_infer_verification(tmp_path):
    store = CsvStore(tmp_path)
    store.write("seasons", [{
        **_prov(), "season_id": "league:2026-27", "season_name": "2026-27",
        "competition_id": "league", "is_current": "true",
    }])
    store.write("competitions", [{
        **_prov(), "competition_id": "league", "name": "Test League",
    }])
    store.write("teams", [
        {**_prov(), "team_id": "home", "name": "Home"},
        {**_prov(), "team_id": "away", "name": "Away"},
    ])
    store.write("fixtures", [{
        **_prov(), "fixture_id": "f1", "competition_id": "league",
        "season_id": "league:2026-27", "home_team_id": "home", "away_team_id": "away",
    }])
    store.write("results", [{
        **_prov(), "fixture_id": "f1", "home_score": "1", "away_score": "0",
    }])
    store.write("source_observations", [{
        **_prov("openligadb"), "observation_id": "o1", "dataset": "fixtures",
        "entity_key": "pl:2026:1", "field_name": "season", "observed_value": "2026",
    }, {
        **_prov("openligadb"), "observation_id": "o2", "dataset": "fixtures",
        "entity_key": "pl:2026:1", "field_name": "competition_shortcut", "observed_value": "pl",
    }, {
        **_prov("openligadb"), "observation_id": "o3", "dataset": "goalgetters",
        "entity_key": "pl:2026:player:77", "field_name": "season", "observed_value": "2026",
    }, {
        **_prov("openligadb"), "observation_id": "o4", "dataset": "goalgetters",
        "entity_key": "pl:2026:player:77", "field_name": "competition_shortcut", "observed_value": "pl",
    }])

    report = build_current_season_coverage(
        store, generated_at_utc="2026-11-20T11:00:00Z"
    )
    summary = report["summary"]
    cells = {
        (row["competition_id"], row["dataset"]): row
        for row in report["competition_dataset_matrix"]
    }
    assert summary["competitions_observed"] == 2
    assert cells[("league", "teams")]["normalized_rows"] == 2
    assert cells[("league", "fixtures")]["normalized_rows"] == 1
    assert cells[("league", "results")]["normalized_rows"] == 1
    assert cells[("league", "match_statistics")]["status"] == "MISSING"
    assert cells[("pl", "fixtures")]["provider_observation_rows"] == 1
    assert cells[("pl", "fixtures")]["status"] == "PRESENT_UNVERIFIED"
    assert cells[("pl", "goalgetters")]["provider_observation_rows"] == 1
    assert summary["verified_cells"] == 0


def test_coverage_marks_stale_data_and_preserves_current_season_boundary(tmp_path):
    store = CsvStore(tmp_path)
    store.write("seasons", [{
        **_prov(), "season_id": "league:2026-27", "season_name": "2026-27",
        "competition_id": "league", "is_current": "true",
    }])
    store.write("competitions", [{
        **_prov(), "competition_id": "league", "name": "Test League",
    }])
    store.write("fixtures", [{
        **_prov(retrieved="2026-10-01T00:00:00Z"), "fixture_id": "old",
        "competition_id": "league", "season_id": "league:2026-27",
    }, {
        **_prov(), "fixture_id": "historic", "competition_id": "league",
        "season_id": "league:2025-26",
    }])
    report = build_current_season_coverage(
        store, generated_at_utc="2026-11-20T00:00:00Z", freshness_days=21
    )
    cell = next(
        row for row in report["competition_dataset_matrix"]
        if row["competition_id"] == "league" and row["dataset"] == "fixtures"
    )
    assert cell["normalized_rows"] == 1
    assert cell["status"] == "STALE"
