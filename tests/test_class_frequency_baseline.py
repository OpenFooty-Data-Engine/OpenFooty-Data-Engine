from __future__ import annotations

import hashlib
from datetime import date, timedelta

from openfooty.class_frequency_baseline import build_class_frequency_baseline
from openfooty.csv_store import CsvStore


def _prov(fixture_id: str) -> dict:
    return {
        "source_id": "openfootball_football_json",
        "source_url": "https://example.test/football.json",
        "retrieved_at_utc": "2026-12-19T10:00:00Z",
        "parser_version": "2",
        "source_record_id": fixture_id,
        "record_hash": hashlib.sha256(fixture_id.encode("utf-8")).hexdigest(),
    }


def _write_results(store: CsvStore) -> None:
    fixtures = []
    results = []
    outcomes = [("2", "0")] * 6 + [("1", "1")] * 2 + [("0", "1")] * 2
    for index, (home, away) in enumerate(outcomes):
        fixture_id = f"base{index}"
        day = date(2025, 8, 22) + timedelta(days=index * 7)
        fixtures.append({
            **_prov(fixture_id),
            "fixture_id": fixture_id,
            "competition_id": "de-bundesliga",
            "season_id": "de-bundesliga:2025-26",
            "home_team_id": "a",
            "away_team_id": "b",
            "kickoff_date": day.isoformat(),
            "kickoff_time_local": "15:30",
            "kickoff_timezone": "Europe/Berlin",
            "status": "completed",
            "venue": "Stadium",
            "round": str(index + 1),
        })
        results.append({
            **_prov(fixture_id),
            "fixture_id": fixture_id,
            "home_score": home,
            "away_score": away,
            "half_time_home_score": "0",
            "half_time_away_score": "0",
            "result_status": "final",
        })
    store.write("fixtures", fixtures)
    store.write("results", results)


def _corpus() -> dict:
    return {
        "corpus_version": "openfooty-backtest-corpus-v1",
        "corpus_sha256": "a" * 64,
        "competition_id": "de-bundesliga",
        "season_ids": ["de-bundesliga:2025-26", "de-bundesliga:2026-27"],
        "rows": [
            {
                "season_id": "de-bundesliga:2025-26",
                "kickoff_utc": "2025-11-21T14:30:00Z",
                "outcome": {"result": "home_win"},
                "coverage": {"statistics_rows": 0, "home_sos_complete": True, "away_sos_complete": True},
            },
            {
                "season_id": "de-bundesliga:2026-27",
                "kickoff_utc": "2026-08-15T13:30:00Z",
                "outcome": {"result": "draw"},
                "coverage": {"statistics_rows": 0, "home_sos_complete": True, "away_sos_complete": False},
            },
        ],
        "summary": {
            "by_season": {
                "de-bundesliga:2025-26": {
                    "completed_fixtures": 306,
                    "included_fixtures": 216,
                    "excluded_fixtures": 90,
                    "exclusion_reason_counts": {"history_empty": 10},
                },
                "de-bundesliga:2026-27": {
                    "completed_fixtures": 33,
                    "included_fixtures": 25,
                    "excluded_fixtures": 8,
                    "exclusion_reason_counts": {"insufficient_history:home": 4},
                },
            }
        },
    }


def test_baseline_uses_laplace_and_previous_season(tmp_path):
    store = CsvStore(tmp_path / "data")
    _write_results(store)
    report = build_class_frequency_baseline(
        _corpus(),
        data_dir=tmp_path / "data",
        generated_at_utc="2026-12-19T13:00:00Z",
        minimum_baseline_matches=1,
    )
    assert report["status"] == "REPORTED"
    assert report["model_predictions"] == "NO_MODEL_PREDICTIONS"
    assert report["model_metrics"] is None
    assert report["model_skill_claim"] is False
    first, second = report["baselines"]
    assert first["baseline_source_season"] == "de-bundesliga:2025-26"
    assert first["baseline_training_match_count"] == 10
    assert first["baseline_training_class_counts"] == {"home": 6, "draw": 2, "away": 2}
    assert first["baseline_probabilities"] == {
        "home": 7 / 13,
        "draw": 3 / 13,
        "away": 3 / 13,
    }
    assert second["baseline_source_season"] == "de-bundesliga:2025-26"
    assert second["baseline_training_match_count"] == 10
    assert second["coverage_denominators"]["completed_fixtures"] == 33
    assert second["coverage_denominators"]["fixtures_with_both_sos_complete"] == 0
    assert sum(second["baseline_probabilities"].values()) == 1


def test_baseline_reports_blocked_without_support(tmp_path):
    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [])
    store.write("results", [])
    report = build_class_frequency_baseline(
        _corpus(),
        data_dir=tmp_path / "data",
        generated_at_utc="2026-12-19T13:00:00Z",
        minimum_baseline_matches=1,
    )
    assert report["status"] == "BLOCKED_NO_BASELINE_SUPPORT"
    assert all(
        item["status"] == "BLOCKED_NO_BASELINE_SUPPORT"
        for item in report["baselines"]
    )
    assert all(item["baseline_probabilities"] is None for item in report["baselines"])
