"""Regression tests for write_evaluation_report JSON serialization."""
from __future__ import annotations

import json

from openfooty.evaluation import build_evaluation_report, write_evaluation_report


def _prediction(index):
    return {
        "prediction_id": f"prediction-{index}",
        "fixture_id": f"fixture-{index}",
        "competition_id": "eng.1",
        "season_id": "2026",
        "home_team_id": f"home-{index}",
        "away_team_id": f"away-{index}",
        "kickoff_utc": "2026-11-10T15:00:00Z",
        "prediction_created_at_utc": "2026-11-09T10:00:00Z",
        "feature_record_generated_at_utc": "2026-11-09T09:55:00Z",
        "feature_record_sha256": "a" * 64,
        "feature_record_prediction_ready": True,
        "prediction_ready": True,
        "model_version": "model-v1",
        "weight_config_id": "openfooty-original-model-weights-v1",
        "probabilities": {"home": 0.6, "draw": 0.25, "away": 0.15},
        "actual_result": {
            "status": "completed",
            "home_goals": 2,
            "away_goals": 0,
            "result_observed_at_utc": "2026-11-10T17:00:00Z",
            "source_id": "espn",
            "source_url": "https://example.org/result/1",
            "record_hash": "b" * 64,
        },
    }


def _baseline():
    return [{
        "fixture_id": f"baseline-{i}",
        "kickoff_utc": f"2026-10-{i:02d}T15:00:00Z",
        "status": "completed",
        "home_goals": 1,
        "away_goals": 0,
        "result_observed_at_utc": f"2026-10-{i:02d}T17:00:00Z",
        "source_id": "espn",
        "source_url": f"https://example.org/baseline/{i}",
        "record_hash": f"{i:064x}",
    } for i in range(1, 3)]


def test_write_evaluation_report_serializes_datetime_prediction_rows(tmp_path):
    report = build_evaluation_report(
        [_prediction(1), _prediction(2)],
        _baseline(),
        evaluation_start_utc="2026-11-01T00:00:00Z",
        evaluation_end_utc="2026-12-01T00:00:00Z",
        evaluation_as_of_utc="2026-12-02T00:00:00Z",
    )
    json_path, md_path = write_evaluation_report(report, tmp_path)
    assert json_path.exists() and md_path.exists()
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["prediction_count"] == 2
    assert payload["prediction_rows"][0]["fixture_id"] == "fixture-1"