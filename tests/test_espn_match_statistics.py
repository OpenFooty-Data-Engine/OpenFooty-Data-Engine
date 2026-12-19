from __future__ import annotations

import json
from pathlib import Path

from openfooty.adapters import espn_summaries
from openfooty.espn_match_statistics import normalise_archive


def _fixture(*, event_id: str = "100", kickoff: str = "2026-12-14T20:00:00Z"):
    return {
        "source_id": "espn",
        "source_event_id": event_id,
        "competition_slug": "eng.1",
        "season": 2026,
        "season_year": 2026,
        "season_label": "2026/27",
        "home_team_id": "1",
        "home_team": "Home Club",
        "away_team_id": "2",
        "away_team": "Away Club",
        "kickoff_utc": kickoff,
        "home_score": 0,
        "away_score": 1,
        "status": "completed",
        "status_completed": True,
        "retrieved_at_utc": "2026-12-15T00:00:00Z",
        "source_url": "https://example.test/scoreboard",
    }


def _summary(*, shots: str = "0"):
    def row(team_id: str, name: str, side: str, shots_value: str):
        return {
            "homeAway": side,
            "team": {"id": team_id, "displayName": name},
            "statistics": [
                {"name": "totalShots", "displayValue": shots_value},
                {"name": "wonCorners", "displayValue": "0"},
                {"name": "possessionPct", "displayValue": "50"},
                {"name": "unmappedThing", "displayValue": "3"},
            ],
        }

    return {
        "boxscore": {
            "teams": [
                row("1", "Home Club", "home", shots),
                row("2", "Away Club", "away", "4"),
            ]
        }
    }


def _observation(*, shots: str = "0", retrieved: str = "2026-12-15T00:00:00Z"):
    return espn_summaries.build_observation(
        _fixture(),
        _summary(shots=shots),
        b'{"raw":"provider"}',
        retrieved,
    )


def _archive(tmp_path: Path) -> Path:
    archive = tmp_path / "archive"
    index = espn_summaries.load_archive_index(archive)
    espn_summaries.apply_observation(archive, index, _fixture(), _observation())
    (archive / "archive_index.json").write_text(json.dumps(index), encoding="utf-8")
    return archive


def test_zero_metrics_are_real_values_not_missing(tmp_path):
    report = normalise_archive(_archive(tmp_path))
    rows = [row for row in report["rows"] if row["statistic"] == "shots"]
    assert {(row["home_away"], row["value"]) for row in rows} == {
        ("home", "0"),
        ("away", "4"),
    }
    assert report["unmapped_metrics"] == ["unmappedThing"]


def test_latest_revision_wins(tmp_path):
    archive = tmp_path / "archive"
    index = espn_summaries.load_archive_index(archive)
    espn_summaries.apply_observation(archive, index, _fixture(), _observation(shots="0"))
    espn_summaries.apply_observation(
        archive,
        index,
        _fixture(),
        _observation(shots="7", retrieved="2026-12-16T00:00:00Z"),
    )
    (archive / "archive_index.json").write_text(json.dumps(index), encoding="utf-8")
    report = normalise_archive(archive)
    home_shots = [
        row["value"] for row in report["rows"]
        if row["statistic"] == "shots" and row["home_away"] == "home"
    ]
    assert home_shots == ["7"]


def test_period_scope_is_quarantined(tmp_path):
    archive = tmp_path / "archive"
    index = espn_summaries.load_archive_index(archive)
    observation = _observation()
    observation["period_scope"] = "SECOND_HALF"
    espn_summaries.apply_observation(archive, index, _fixture(), observation)
    (archive / "archive_index.json").write_text(json.dumps(index), encoding="utf-8")
    report = normalise_archive(archive)
    assert report["row_count"] == 0
    assert report["quarantined"][0]["reason"] == "PERIOD_NOT_FULL_MATCH"


def test_mutated_observation_is_quarantined(tmp_path):
    archive = _archive(tmp_path)
    observation_path = next((archive / "observations").rglob("100.json"))
    observation = json.loads(observation_path.read_text(encoding="utf-8"))
    observation["teams"][0]["metrics"]["totalShots"] = 99.0
    observation_path.write_text(json.dumps(observation), encoding="utf-8")
    report = normalise_archive(archive)
    assert report["row_count"] == 0
    assert report["quarantined"][0]["reason"] == "HASH_OR_SCHEMA_INVALID"


def test_empty_archive_is_no_candidates(tmp_path):
    archive = tmp_path / "empty"
    archive.mkdir()
    (archive / "archive_index.json").write_text(
        json.dumps({"schema_version": 1, "observations": {}, "revisions": {}}),
        encoding="utf-8",
    )
    report = normalise_archive(archive)
    assert report["status"] == "NO_CANDIDATES"
    assert report["row_count"] == 0
