from __future__ import annotations

import hashlib
import json
from datetime import date, timedelta

from openfooty.backtest_corpus import build_backtest_corpus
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


def _registry(path) -> None:
    links = []
    for season in ("2025-26", "2026-27"):
        for source_team, canonical in (("a", "A"), ("b", "B")):
            links.append({
                "link_id": f"{season}-{source_team}",
                "source_id": "openfootball_football_json",
                "source_team_id": source_team,
                "source_competition_id": "de-bundesliga",
                "source_season_id": f"de-bundesliga:{season}",
                "canonical_team_id": canonical,
                "link_status": "approved",
            })
    path.write_text(json.dumps({"source_links": links}), encoding="utf-8")


def _write(store: CsvStore) -> None:
    fixtures = []
    results = []
    for index in range(10):
        fixture_id = f"old{index}"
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
            "home_score": "1",
            "away_score": "0",
            "half_time_home_score": "0",
            "half_time_away_score": "0",
            "result_status": "final",
        })
    # The 11th 2025/26 match has ten prior results for both teams.
    target_2025 = "target-2025"
    fixtures.append({
        **_prov(target_2025),
        "fixture_id": target_2025,
        "competition_id": "de-bundesliga",
        "season_id": "de-bundesliga:2025-26",
        "home_team_id": "a",
        "away_team_id": "b",
        "kickoff_date": "2025-11-21",
        "kickoff_time_local": "15:30",
        "kickoff_timezone": "Europe/Berlin",
        "status": "completed",
        "venue": "Stadium",
        "round": "11",
    })
    results.append({
        **_prov(target_2025),
        "fixture_id": target_2025,
        "home_score": "2",
        "away_score": "1",
        "half_time_home_score": "1",
        "half_time_away_score": "0",
        "result_status": "final",
    })
    # The 2026/27 target draws its ten-match history from 2025/26.
    target_2026 = "target-2026"
    fixtures.append({
        **_prov(target_2026),
        "fixture_id": target_2026,
        "competition_id": "de-bundesliga",
        "season_id": "de-bundesliga:2026-27",
        "home_team_id": "a",
        "away_team_id": "b",
        "kickoff_date": "2026-08-15",
        "kickoff_time_local": "15:30",
        "kickoff_timezone": "Europe/Berlin",
        "status": "completed",
        "venue": "Stadium",
        "round": "1",
    })
    results.append({
        **_prov(target_2026),
        "fixture_id": target_2026,
        "home_score": "1",
        "away_score": "1",
        "half_time_home_score": "0",
        "half_time_away_score": "1",
        "result_status": "final",
    })
    store.write("fixtures", fixtures)
    store.write("results", results)
    store.write("seasons", [
        {
            **_prov("2025-26"), "season_id": "de-bundesliga:2025-26",
            "competition_id": "de-bundesliga", "season_name": "2025-26",
            "start_date": "2025-08-22", "end_date": "2026-05-16", "is_current": "false",
        },
        {
            **_prov("2026-27"), "season_id": "de-bundesliga:2026-27",
            "competition_id": "de-bundesliga", "season_name": "2026-27",
            "start_date": "2026-08-15", "end_date": "2027-05-15", "is_current": "true",
        },
    ])


def test_corpus_reconciles_and_uses_previous_season_history(tmp_path):
    store = CsvStore(tmp_path / "data")
    _write(store)
    registry = tmp_path / "registry.json"
    _registry(registry)
    report = build_backtest_corpus(
        data_dir=tmp_path / "data",
        identity_registry_path=registry,
        generated_at_utc="2026-12-19T12:00:00Z",
    )
    assert report["status"] == "BUILT"
    assert report["summary"]["reconciles"] is True
    assert report["summary"]["completed_fixtures"] == 12
    assert report["summary"]["included_fixtures"] == 2
    assert report["summary"]["excluded_fixtures"] == 10
    rows = {row["fixture_id"]: row for row in report["rows"]}
    assert set(rows) == {"target-2025", "target-2026"}
    assert rows["target-2025"]["previous_season_out_of_scope"] is True
    assert rows["target-2026"]["previous_season_out_of_scope"] is False
    for row in rows.values():
        assert row["horizon_days"] == 7
        assert row["as_of_utc"] < row["kickoff_utc"]
        assert row["availability"]["history_basis_counts"].get(
            "reconstructed_kickoff_plus_lag", 0
        ) > 0
        assert len(row["row_sha256"]) == 64
    assert all(item["reasons"] for item in report["exclusions"])


def test_corpus_is_deterministic(tmp_path):
    store = CsvStore(tmp_path / "data")
    _write(store)
    registry = tmp_path / "registry.json"
    _registry(registry)
    first = build_backtest_corpus(
        data_dir=tmp_path / "data",
        identity_registry_path=registry,
        generated_at_utc="2026-12-19T12:00:00Z",
    )
    second = build_backtest_corpus(
        data_dir=tmp_path / "data",
        identity_registry_path=registry,
        generated_at_utc="2026-12-19T12:00:00Z",
    )
    assert first["corpus_sha256"] == second["corpus_sha256"]
    assert [row["fixture_id"] for row in first["rows"]] == [
        row["fixture_id"] for row in second["rows"]
    ]
