from __future__ import annotations

import hashlib
import json

from openfooty.csv_store import CsvStore
from openfooty.forward_corpus import build_forward_corpus, write_forward_corpus


def _prov(record_id: str) -> dict:
    return {
        "source_id": "openfootball_football_json",
        "source_url": "https://example.test/football.json",
        "retrieved_at_utc": "2026-01-01T00:00:00Z",
        "parser_version": "2",
        "source_record_id": record_id,
        "record_hash": hashlib.sha256(record_id.encode("utf-8")).hexdigest(),
    }


def _write_data(root):
    store = CsvStore(root)
    store.write("teams", [
        {"team_id": "h", "name": "Home FC", "competition_id": "test-league", "season_id": "test-league:2026-27"},
        {"team_id": "a", "name": "Away FC", "competition_id": "test-league", "season_id": "test-league:2026-27"},
    ])
    store.write("fixtures", [{
        **_prov("fixture-1"),
        "fixture_id": "fixture-1",
        "competition_id": "test-league",
        "season_id": "test-league:2026-27",
        "home_team_id": "h",
        "away_team_id": "a",
        "kickoff_date": "2026-01-03",
        "kickoff_time_local": "15:00",
        "kickoff_timezone": "UTC",
        "status": "scheduled",
        "venue": "Stadium",
        "round": "1",
    }])
    store.write("results", [])
    store.write("seasons", [{
        "competition_id": "test-league",
        "season_id": "test-league:2026-27",
        "start_date": "2026-08-01",
        "end_date": "2027-05-31",
    }])


def test_forward_corpus_blocks_every_unresolved_fixture(tmp_path):
    data = tmp_path / "data"
    _write_data(data)
    report = build_forward_corpus(
        data_dir=data,
        team_registry_path=tmp_path / "missing-team.json",
        fixture_registry_path=tmp_path / "missing-fixture.json",
        schedule_evidence_path=tmp_path / "missing-schedule.json",
        now_utc="2026-01-01T08:00:00Z",
    )
    assert report["status"] == "BLOCKED"
    assert report["fixtures_in_horizon"] == 1
    assert report["ready_packages"] == 0
    record = report["records"][0]
    assert "FIXTURE_IDENTITY_UNRESOLVED" in record["block_reasons"]
    assert "SCHEDULE_UNCONFIRMED" in record["block_reasons"]
    assert "INSUFFICIENT_HISTORY" in record["block_reasons"]
    assert record["package_sha256"] is None
    path = write_forward_corpus(report, tmp_path / "out")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    assert manifest["status"] == "BLOCKED"
    assert manifest["records"][0]["record_path"].endswith(".json")


def test_forward_corpus_is_empty_and_explicit_outside_horizon(tmp_path):
    data = tmp_path / "data"
    _write_data(data)
    report = build_forward_corpus(
        data_dir=data,
        team_registry_path=tmp_path / "missing-team.json",
        fixture_registry_path=tmp_path / "missing-fixture.json",
        schedule_evidence_path=tmp_path / "missing-schedule.json",
        now_utc="2026-02-01T08:00:00Z",
    )
    assert report["status"] == "NO_FIXTURES_IN_HORIZON"
    assert report["fixtures_in_horizon"] == 0
    assert report["records"] == []


def test_forward_corpus_excludes_completed_fixtures_by_status(tmp_path):
    data = tmp_path / "data"
    _write_data(data)
    store = CsvStore(data)
    fixtures = store.read("fixtures")
    completed = dict(fixtures[0])
    completed.update({
        "fixture_id": "fixture-2",
        "kickoff_date": "2026-01-04",
        "status": "completed",
        **_prov("fixture-2"),
    })
    fixtures.append(completed)
    store.write("fixtures", fixtures)
    report = build_forward_corpus(
        data_dir=data,
        team_registry_path=tmp_path / "missing-team.json",
        fixture_registry_path=tmp_path / "missing-fixture.json",
        schedule_evidence_path=tmp_path / "missing-schedule.json",
        now_utc="2026-01-01T08:00:00Z",
    )
    assert report["fixtures_in_horizon"] == 2
    assert report["forward_candidates"] == 1
    assert report["excluded_by_status"] == {"completed": 1}
    assert report["blocked_packages"] == 1
