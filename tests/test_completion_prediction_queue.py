"""Tests for the prediction-critical completion queue."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from openfooty.completion_prediction import (
    PredictionQueueError,
    build_prediction_completion_queue,
    build_prediction_completion_queue_from_store,
    write_prediction_completion_queue,
)


def _datasets(team_status="APPROVED"):
    return {
        "teams": [
            {"team_id": "team-1", "canonical_name": "Home", "country": "England",
             "competition_id": "epl", "identity_status": team_status, "source_url": "https://example.com/team"},
            {"team_id": "team-2", "canonical_name": "Away", "country": "England",
             "competition_id": "epl", "identity_status": "APPROVED", "source_url": "https://example.com/team2"},
        ],
        "competitions": [{"competition_id": "epl"}],
        "seasons": [{"season_id": "2026-27"}],
        "fixtures": [{"fixture_id": "fixture-1"}],
        "team_aliases": [
            {"team_id": "team-1", "source_team_id": "src-1", "alias": "Home FC",
             "source_url": "https://example.com/alias"},
        ],
        "standings": [
            {"competition_id": "epl", "season_id": "2026-27", "team_id": "team-1",
             "position": "1", "points": "30", "played": "12", "goal_difference": "12",
             "goals_for": "24", "goals_against": "12", "standings_as_of": "2026-12-01T00:00:00Z",
             "source_url": "https://example.com/standings"},
        ],
        "match_statistics": [
            {"fixture_id": "fixture-1", "team_id": "team-1", "shots": "12",
             "shots_on_target": "5", "possession": "55", "passes": "500", "pass_accuracy": "84",
             "source_url": "https://example.com/stats"},
        ],
        "team_performance": [
            {"team_id": "team-1", "season_id": "2026-27", "matches": "10", "wins": "6",
             "draws": "2", "losses": "2", "goals_for": "20", "goals_against": "10",
             "points_per_game": "2.0", "source_url": "https://example.com/form"},
        ],
        "player_availability": [
            {"team_id": "team-1", "player_id": "p1", "status": "available", "importance": "80",
             "observed_at_utc": "2026-12-01T00:00:00Z", "source_url": "https://example.com/news"},
        ],
        "tactical_observations": [
            {"team_id": "team-1", "formation": "4-3-3", "pressing": "high", "build_up": "short",
             "observed_at_utc": "2026-12-01T00:00:00Z", "source_url": "https://example.com/tactics"},
        ],
        "tactical_assessments": [
            {"team_id": "team-1", "formula_version": "rule-v1", "rules_version": "rules-v1",
             "score": "70", "as_of_utc": "2026-12-01T00:00:00Z", "source_url": "https://example.com/score"},
        ],
    }


def test_queue_emits_priority_and_ready_dependency():
    datasets = _datasets()
    datasets["standings"][0]["points"] = ""
    queue = build_prediction_completion_queue(datasets, generated_at_utc="2026-12-14T00:00:00Z")
    item = next(item for item in queue["items"] if item["field_name"] == "points")
    assert item["dataset"] == "standings"
    assert item["state"] == "MISSING"
    assert item["priority"] == "P1"
    assert item["dependency_status"] == "READY"
    assert item["investigable"] is True


def test_unapproved_team_identity_blocks_downstream_items():
    datasets = _datasets(team_status="HOLD")
    datasets["player_availability"][0]["status"] = ""
    queue = build_prediction_completion_queue(datasets)
    item = next(item for item in queue["items"] if item["dataset"] == "player_availability")
    assert item["dependency_status"] == "BLOCKED_BY_DEPENDENCY"
    assert item["dependency_reason"] == "TEAM_IDENTITY_NOT_APPROVED"
    assert item["investigable"] is False
    assert queue["summary"]["blocked_items"] > 0


def test_missing_upstream_dataset_blocks_dependent_items():
    datasets = _datasets()
    datasets.pop("competitions")
    datasets["standings"][0]["points"] = ""
    queue = build_prediction_completion_queue(datasets)
    item = next(item for item in queue["items"] if item["dataset"] == "standings")
    assert item["dependency_reason"] == "UPSTREAM_COMPETITIONS_MISSING"
    assert item["investigable"] is False


def test_queue_is_deterministic_and_refuses_overwrite(tmp_path):
    datasets = _datasets()
    datasets["standings"][0]["points"] = ""
    first = build_prediction_completion_queue(datasets, generated_at_utc="2026-12-14T00:00:00Z")
    second = build_prediction_completion_queue(datasets, generated_at_utc="2026-12-14T00:00:00Z")
    assert first == second
    path = write_prediction_completion_queue(first, tmp_path)
    assert write_prediction_completion_queue(first, tmp_path) == path
    path.write_text(json.dumps({"queue_sha256": "0" * 64}), encoding="utf-8")
    with pytest.raises(FileExistsError):
        write_prediction_completion_queue(first, tmp_path)


def test_unknown_dataset_is_rejected():
    with pytest.raises(PredictionQueueError, match="unsupported prediction datasets"):
        build_prediction_completion_queue({"not_a_dataset": []})


def test_store_helper_omits_missing_datasets_instead_of_inventing_them():
    class _Store:
        def __init__(self, datasets):
            self.datasets = datasets

        def path_for(self, name):
            return Path("/tmp") if name in self.datasets else Path("/nonexistent")

        def read(self, name):
            return self.datasets[name]

    datasets = _datasets()
    datasets["standings"][0]["points"] = ""
    queue = build_prediction_completion_queue_from_store(_Store(datasets))
    item = next(item for item in queue["items"] if item["dataset"] == "standings")
    assert item["dependency_status"] == "READY"
    assert "player_availability" not in queue["summary"]["by_dataset"]
