from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from openfooty.adapters.sportsapipro import (
    _compare_with_pitchapi,
    _metric_rows,
    collect_sportsapipro_statistics,
)
from openfooty.csv_store import CsvStore
from openfooty.source_control import SourceControlError, require_source_operation


class _Response:
    def __init__(self, payload: dict, status: int = 200):
        self._raw = json.dumps(payload).encode("utf-8")
        self.status = status

    def read(self) -> bytes:
        return self._raw

    def getcode(self) -> int:
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _event(*, event_id: int = 100, finished: bool = True) -> dict:
    return {
        "id": event_id,
        "startTimestamp": 1797076800,
        "status": {"type": "finished" if finished else "notstarted"},
        "homeTeam": {"id": 1, "name": "Hull City"},
        "awayTeam": {"id": 2, "name": "Tottenham Hotspur"},
        "homeScore": {"current": 2, "period1": 1},
        "awayScore": {"current": 0, "period1": 0},
        "tournament": {
            "id": 1,
            "slug": "premier-league",
            "uniqueTournament": {"id": 17, "slug": "premier-league", "name": "Premier League"},
        },
        "season": {"year": "26/27"},
        "venue": {"name": "MKM Stadium"},
    }


def _statistics() -> dict:
    return {
        "data": {
            "statistics": [
                {
                    "period": "ALL",
                    "groups": [
                        {
                            "groupName": "Match overview",
                            "statisticsItems": [
                                {"key": "ballPossession", "name": "Ball possession", "home": "60%", "away": "40%", "homeValue": 60, "awayValue": 40},
                                {"key": "totalShotsOnGoal", "name": "Total shots", "home": "12", "away": "8", "homeValue": 12, "awayValue": 8},
                                {"key": "shotsOnGoal", "name": "Shots on target", "home": "5", "away": "2", "homeValue": 5, "awayValue": 2},
                                {"key": "cornerKicks", "name": "Corner kicks", "home": "7", "away": "3", "homeValue": 7, "awayValue": 3},
                                {"key": "fouls", "name": "Fouls", "home": "10", "away": "14", "homeValue": 10, "awayValue": 14},
                                {"key": "expectedGoals", "name": "Expected goals", "home": "1.75", "away": "0.80", "homeValue": 1.75, "awayValue": 0.8},
                            ],
                        }
                    ],
                },
                {"period": "1ST", "groups": []},
            ]
        }
    }


class _Opener:
    def __init__(self, *, schedule: dict | None = None, statistics: dict | None = None):
        self.schedule = schedule or {"events": [_event()], "totalPages": 1}
        self.statistics = statistics or _statistics()
        self.urls: list[str] = []

    def __call__(self, request, timeout=30):
        url = request.full_url
        self.urls.append(url)
        if "/api/schedule/" in url:
            return _Response(self.schedule)
        if "/api/match/" in url and url.endswith("/statistics"):
            return _Response(self.statistics)
        raise AssertionError(f"unexpected URL: {url}")


def _collect(tmp_path: Path, opener: _Opener, **kwargs):
    return collect_sportsapipro_statistics(
        tmp_path / "out",
        api_key="test-key",
        opener=opener,
        sleeper=lambda _: None,
        min_interval=0,
        now=datetime(2026, 12, 19, 12, tzinfo=timezone.utc),
        lookback_days=1,
        max_matches=10,
        max_requests=10,
        **kwargs,
    )


def test_collect_writes_quarantine_export_and_requested_metric_coverage(tmp_path):
    opener = _Opener()
    report = _collect(tmp_path, opener)

    assert report["status"] == "COLLECTED_QUARANTINE"
    assert report["observations_collected"] == 1
    assert report["requests_attempted"] == 2
    assert report["coverage"]["status"] == "QUALIFIED_ALL_REQUESTED_METRICS"
    assert report["coverage"]["requested_metrics"]["shots"]["observations_with_metric"] == 1
    assert report["source_permission"]["activity_permissions"]["canonical_ingestion"] is False
    assert (tmp_path / "out" / "sportsapipro_statistics.json").is_file()
    assert (tmp_path / "out" / "sportsapipro_metric_rows.csv").is_file()
    assert not (tmp_path / "out" / "match_statistics.csv").exists()
    export = json.loads((tmp_path / "out" / "sportsapipro_statistics.json").read_text())
    assert export["source_id"] == "sportsapipro"
    assert export["observations"][0]["home_goals"] == 2
    assert export["observations"][0]["metrics"][0]["unit"] == "percent"


def test_collect_skips_finished_fixtures_already_covered_by_pitchapi(tmp_path):
    data_dir = tmp_path / "data"
    store = CsvStore(data_dir)
    store.write("teams", [
        {"team_id": "hull", "name": "Hull City"},
        {"team_id": "spurs", "name": "Tottenham Hotspur"},
    ])
    store.write("fixtures", [{
        "fixture_id": "f1",
        "competition_id": "eng-premier-league",
        "season_id": "eng-premier-league:2026-27",
        "home_team_id": "hull",
        "away_team_id": "spurs",
        "kickoff_date": "2026-12-12",
    }])
    store.write("match_statistics", [{
        "fixture_id": "f1", "team_id": "hull", "statistic": "fouls",
        "value": "10", "source_id": "pitchapi",
    }])
    report = _collect(
        tmp_path,
        _Opener(),
        data_dir=data_dir,
        skip_covered_by="pitchapi",
    )
    assert report["status"] == "NO_TARGET_FIXTURES"
    assert report["target_fixtures_seen"] == 0
    assert report["covered_fixtures_skipped"] == 1


def test_collect_fails_closed_before_network_without_a_key(tmp_path):
    opener = _Opener()
    report = collect_sportsapipro_statistics(
        tmp_path / "out",
        api_key="",
        opener=opener,
        sleeper=lambda _: None,
        min_interval=0,
        now=datetime(2026, 12, 19, 12, tzinfo=timezone.utc),
        lookback_days=1,
    )
    assert report["status"] == "SKIPPED_SECRET_MISSING"
    assert opener.urls == []
    assert report["requests_attempted"] == 0


def test_canonical_ingestion_is_excluded_even_with_public_access_evidence():
    with pytest.raises(SourceControlError):
        require_source_operation("sportsapipro", "canonical_ingestion")
    require_source_operation("sportsapipro", "quarantine_collection")


def test_compare_with_pitchapi_flags_high_value_overlap():
    observations = [{
        "source_event_id": "100",
        "competition_id": "eng-premier-league",
        "kickoff_utc": "2026-12-12T12:00:00Z",
        "home_team": "Hull City",
        "away_team": "Tottenham Hotspur",
        "metrics": [
            {"statistic": "ballPossession", "home_value": 60, "away_value": 40},
            {"statistic": "totalShotsOnGoal", "home_value": 12, "away_value": 8},
            {"statistic": "shotsOnGoal", "home_value": 5, "away_value": 2},
            {"statistic": "cornerKicks", "home_value": 7, "away_value": 3},
            {"statistic": "fouls", "home_value": 10, "away_value": 14},
        ],
    }]
    pitchapi = {
        "observations": [{
            "source_event_id": "p1",
            "kickoff_utc": "2026-12-12T12:00:00Z",
            "home_team": "Hull City",
            "away_team": "Tottenham Hotspur",
            "teams": [
                {"home_away": "home", "metrics": {
                    "BallPossesion": "60", "total_shots": "12", "ShotsOnTarget": "5",
                    "corners": "7", "fouls": "10",
                }},
                {"home_away": "away", "metrics": {
                    "BallPossesion": "40", "total_shots": "8", "ShotsOnTarget": "2",
                    "corners": "3", "fouls": "14",
                }},
            ],
        }]
    }
    result = _compare_with_pitchapi(observations, pitchapi)
    assert result["compared_fixtures"] == 1
    assert result["metrics_compared"] == 10
    assert result["exact"] == 10
    assert result["assessment"] == "LIKELY_COMMON_UPSTREAM_OR_REPACKAGED"


def test_metric_rows_keep_percent_and_decimal_units():
    rows = _metric_rows(_statistics())
    by_key = {row["statistic"]: row for row in rows}
    assert by_key["ballPossession"]["unit"] == "percent"
    assert by_key["expectedGoals"]["unit"] == "decimal"
    assert by_key["cornerKicks"]["unit"] == "count"


def test_competition_slug_collision_is_not_matched_without_the_configured_id(tmp_path):
    event = _event()
    event["tournament"]["uniqueTournament"] = {
        "id": 999,
        "slug": "championship",
        "name": "Northern Ireland Championship",
    }
    event["tournament"]["slug"] = "championship"
    report = _collect(tmp_path, _Opener(schedule={"events": [event], "totalPages": 1}))
    assert report["status"] == "NO_TARGET_FIXTURES"
    assert report["target_fixtures_seen"] == 0
    assert report["observations_collected"] == 0


def test_compare_artifact_directory_prefers_the_export_over_a_report(tmp_path):
    from openfooty.adapters.sportsapipro import _load_json

    artifact = tmp_path / "artifact"
    artifact.mkdir()
    (artifact / "pitchapi_collection_1.json").write_text(json.dumps({
        "status": "COLLECTED", "rows_written": 1,
    }), encoding="utf-8")
    (artifact / "pitchapi_statistics.json").write_text(json.dumps({
        "observations": [{"source_event_id": "p1"}],
    }), encoding="utf-8")
    loaded = _load_json(artifact)
    assert loaded["observations"][0]["source_event_id"] == "p1"
