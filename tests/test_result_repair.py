from __future__ import annotations

from pathlib import Path

from openfooty.csv_store import CsvStore
from openfooty.result_repair import repair_results
from openfooty.schemas import SCHEMAS

NOW = "2026-12-19T16:00:00Z"


def _store(tmp_path: Path, *, status: str = "completed", result: dict | None = None) -> CsvStore:
    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [{
        "fixture_id": "f1",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "status": status,
    }])
    if result is not None:
        store.write("results", [result])
    return store


def _evidence(**overrides: str) -> dict:
    row = {
        "fixture_id": "f1",
        "home_score": "2",
        "away_score": "0",
        "result_status": "final",
        "source_id": "espn",
        "source_url": "https://www.espn.com/soccer/match/_/gameId/1",
        "retrieved_at_utc": "2026-12-19T12:43:35Z",
        "source_record_id": "1",
        "authority_class": "QUALIFIED_PROVIDER",
    }
    row.update(overrides)
    return {"results": [row]}


def test_repairs_missing_result_row_with_provenance(tmp_path):
    store = _store(tmp_path)
    report = repair_results(
        store, _evidence(), now_utc=NOW, output_dir=tmp_path / "out"
    )
    assert report["status"] == "REPAIRED"
    assert report["inserted"][0]["fixture_id"] == "f1"
    result = store.read("results")[0]
    assert result["home_score"] == "2"
    assert result["away_score"] == "0"
    assert result["result_status"] == "final"
    assert result["source_id"] == "espn"
    assert len(result["record_hash"]) == 64
    observations = store.read("source_observations")
    assert {row["field_name"] for row in observations} == {
        "home_score", "away_score", "result_status"
    }
    provenance = store.read("fixture_field_provenance")
    assert {row["field_name"] for row in provenance} == {
        "home_score", "away_score", "result_status"
    }
    assert all(row["authority_class"] == "QUALIFIED_PROVIDER" for row in provenance)


def test_sets_only_the_empty_status_on_an_existing_result(tmp_path):
    store = _store(tmp_path, result={
        **{column: "" for column in SCHEMAS["results"]},
        "fixture_id": "f1",
        "home_score": "0",
        "away_score": "0",
        "source_id": "completion-evidence",
        "source_url": "https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/en.1.json",
        "retrieved_at_utc": "2026-12-18T21:58:40Z",
    })
    report = repair_results(
        store,
        _evidence(
            home_score="0",
            away_score="0",
            source_id="completion-evidence",
            source_url="https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/en.1.json",
            authority_class="COMPLETION_EVIDENCE",
        ),
        now_utc=NOW,
        output_dir=tmp_path / "out",
    )
    assert report["status"] == "REPAIRED"
    assert report["updated"][0]["fields"] == {"result_status": "final"}
    result = store.read("results")[0]
    assert result["home_score"] == "0"
    assert result["result_status"] == "final"


def test_conflicting_score_is_not_overwritten(tmp_path):
    store = _store(tmp_path, result={
        **{column: "" for column in SCHEMAS["results"]},
        "fixture_id": "f1",
        "home_score": "1",
        "away_score": "0",
        "result_status": "",
    })
    report = repair_results(
        store, _evidence(), now_utc=NOW, output_dir=tmp_path / "out"
    )
    assert report["status"] == "NO_CHANGES"
    assert report["conflicts"][0]["current"] == "1"
    assert store.read("results")[0]["result_status"] == ""


def test_uncompleted_fixture_is_rejected(tmp_path):
    store = _store(tmp_path, status="scheduled")
    report = repair_results(
        store, _evidence(), now_utc=NOW, output_dir=tmp_path / "out"
    )
    assert report["status"] == "NO_CHANGES"
    assert report["skipped"][0]["reason"] == "fixture_not_completed"
    assert store.read("results") == []
