from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from openfooty.adapters.premier_league_pulselive import collect_premier_league_stats
from openfooty.csv_store import CsvStore
from openfooty.highlightly_ingestion import ingest_highlightly

SOURCE_ID = "premier-league-pulselive"
COMPETITION_ID = "eng-pl"
SEASON_ID = "eng-pl:2026-27"


class _Response:
    def __init__(self, payload: dict):
        self.status = 200
        self.headers = {}
        self._body = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def getcode(self) -> int:
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def _fixture_payload() -> dict:
    kickoff = datetime.now(timezone.utc) - timedelta(days=1)
    return {
        "pageInfo": {"page": 0, "numPages": 1, "pageSize": 100, "numEntries": 1},
        "content": [{
            "id": 128923,
            "kickoff": {"millis": kickoff.timestamp() * 1000, "label": kickoff.isoformat()},
            "status": "C",
            "teams": [
                {"team": {"id": 1, "name": "Arsenal"}, "score": 3},
                {"team": {"id": 5, "name": "Chelsea"}, "score": 0},
            ],
        }],
    }


def _stats_payload() -> dict:
    return {
        "entity": {"id": 128923},
        "data": {
            "1": {"M": [
                {"name": "possession_percentage", "value": 64.1},
                {"name": "accurate_pass", "value": 565},
            ]},
            "5": {"M": [
                {"name": "possession_percentage", "value": 35.9},
                {"name": "accurate_pass", "value": 301},
            ]},
        },
    }


def test_premier_league_collector_writes_fixture_and_deep_statistics(tmp_path):
    def opener(request, timeout=30):
        url = request.full_url
        if "/fixtures?" in url:
            return _Response(_fixture_payload())
        if "/stats/match/" in url:
            return _Response(_stats_payload())
        raise AssertionError(url)

    report = collect_premier_league_stats(
        tmp_path / "quarantine",
        days=7,
        max_fixtures=1,
        max_requests=2,
        opener=opener,
        sleeper=lambda _seconds: None,
    )

    assert report["status"] == "COMPLETED"
    assert report["requests_attempted"] == 2
    assert report["fixture_observations"] == 1
    assert report["statistics_responses"] == 1
    assert report["metric_count"] == 4
    fixtures = json.loads((tmp_path / "quarantine" / "fixtures.json").read_text())
    assert fixtures[0]["competition_id"] == COMPETITION_ID
    statistics = json.loads((tmp_path / "quarantine" / "statistics.json").read_text())
    assert {metric for team in statistics[0]["teams"] for metric in team["metrics"]} == {
        "possession_percentage",
        "accurate_pass",
    }


def test_premier_league_statistics_ingest_into_exact_canonical_fixture(tmp_path):
    store = CsvStore(tmp_path / "data")
    store.write("seasons", [{
        "season_id": SEASON_ID,
        "competition_id": COMPETITION_ID,
        "season_name": "2026-27",
        "is_current": "true",
    }])
    store.write("teams", [
        {"team_id": "t-arsenal", "name": "Arsenal FC"},
        {"team_id": "t-chelsea", "name": "Chelsea FC"},
    ])
    kickoff = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(
        timespec="seconds"
    ).replace("+00:00", "Z")
    store.write("fixtures", [{
        "fixture_id": "f1",
        "competition_id": COMPETITION_ID,
        "season_id": SEASON_ID,
        "home_team_id": "t-arsenal",
        "away_team_id": "t-chelsea",
        "kickoff_date": kickoff[:10],
        "kickoff_time_local": "20:00",
        "kickoff_timezone": "Europe/London",
        "status": "completed",
        "venue": "Emirates Stadium",
        "round": "1",
    }])
    artifact = tmp_path / "artifact"
    artifact.mkdir()
    (artifact / "fixtures.json").write_text(json.dumps([{
        "source_id": SOURCE_ID,
        "provider_event_id": "128923",
        "competition_id": COMPETITION_ID,
        "season_id": SEASON_ID,
        "home_team": {"name": "Arsenal", "id": "1"},
        "away_team": {"name": "Chelsea", "id": "5"},
        "kickoff_utc": kickoff,
        "kickoff_date": kickoff[:10],
        "status": "Finished",
        "home_score": "3",
        "away_score": "0",
        "source_url": "https://footballapi.pulselive.com/football/fixtures?comps=1",
        "retrieved_at_utc": kickoff,
        "raw_payload_sha256": "a" * 64,
    }]), encoding="utf-8")
    (artifact / "statistics.json").write_text(json.dumps([{
        "source_id": SOURCE_ID,
        "provider_event_id": "128923",
        "competition_id": COMPETITION_ID,
        "season_id": SEASON_ID,
        "kickoff_utc": kickoff,
        "home_team": {"name": "Arsenal", "id": "1"},
        "away_team": {"name": "Chelsea", "id": "5"},
        "teams": [
            {"team_id": "1", "team_name": "Arsenal", "metrics": {
                "possession_percentage": {"value": "64.1", "unit": ""},
            }},
            {"team_id": "5", "team_name": "Chelsea", "metrics": {
                "possession_percentage": {"value": "35.9", "unit": ""},
            }},
        ],
        "source_url": "https://footballapi.pulselive.com/football/stats/match/128923",
        "retrieved_at_utc": kickoff,
        "raw_payload_sha256": "b" * 64,
    }]), encoding="utf-8")
    controls = json.loads(Path("config/source_controls.json").read_text(encoding="utf-8"))
    controls["sources"][SOURCE_ID]["status"] = "DOWNSTREAM_USE_APPROVED"
    control_path = tmp_path / "source_controls.json"
    control_path.write_text(json.dumps(controls), encoding="utf-8")

    report = ingest_highlightly(
        store,
        artifact,
        output_dir=tmp_path / "data",
        control_path=control_path,
        source_id=SOURCE_ID,
        parser_version="premier-league-pulselive-canonical-v1",
    )

    assert report["statistics_rows_written"] == 2
    rows = store.read("match_statistics")
    assert {(row["team_id"], row["statistic"], row["source_id"]) for row in rows} == {
        ("t-arsenal", "possession_percentage", SOURCE_ID),
        ("t-chelsea", "possession_percentage", SOURCE_ID),
    }


def test_premier_league_collector_supports_older_fixture_pages(tmp_path):
    requested_urls = []

    def opener(request, timeout=30):
        url = request.full_url
        requested_urls.append(url)
        if "/fixtures?" in url:
            return _Response(_fixture_payload())
        if "/stats/match/" in url:
            return _Response(_stats_payload())
        raise AssertionError(url)

    report = collect_premier_league_stats(
        tmp_path / "quarantine",
        days=365,
        page=2,
        max_fixtures=1,
        max_requests=2,
        opener=opener,
        sleeper=lambda _seconds: None,
    )

    assert report["status"] == "COMPLETED"
    assert report["page"] == 2
    assert "page=2" in requested_urls[0]
    assert "pageSize=40" in requested_urls[0]


def test_premier_league_collector_rejects_out_of_range_page(tmp_path):
    import pytest

    with pytest.raises(ValueError, match="page must be between 0 and 9"):
        collect_premier_league_stats(tmp_path / "quarantine", page=10)
