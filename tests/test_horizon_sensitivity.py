from __future__ import annotations

import json

import pytest

from openfooty.horizon_sensitivity import (
    build_horizon_sensitivity,
    render_horizon_markdown,
    write_horizon_report,
)


def _corpus(horizon: int, digest: str, row_hash: str) -> dict:
    return {
        "competition_id": "de-bundesliga",
        "horizon_days": horizon,
        "corpus_sha256": digest,
        "generated_at_utc": "2026-12-19T12:00:00Z",
        "season_ids": ["de-bundesliga:2025-26"],
        "summary": {
            "by_season": {
                "de-bundesliga:2025-26": {
                    "completed_fixtures": 1,
                    "included_fixtures": 1,
                    "excluded_fixtures": 0,
                    "exclusion_reason_counts": {},
                }
            }
        },
        "rows": [{
            "fixture_id": "f1",
            "season_id": "de-bundesliga:2025-26",
            "row_sha256": row_hash,
            "outcome": {"result": "home_win"},
            "coverage": {
                "home_sos_complete": True,
                "away_sos_complete": True,
                "home_used_matches": 10,
                "away_used_matches": 10,
                "statistics_rows": 0,
            },
            "temporal_features": {
                "home_team": {"history": {"coverage_complete": True}},
                "away_team": {"history": {"coverage_complete": True}},
            },
        }],
    }


def test_horizon_report_compares_without_merging(tmp_path):
    report = build_horizon_sensitivity(
        _corpus(7, "a" * 64, "row-a"),
        _corpus(1, "b" * 64, "row-b"),
        generated_at_utc="2026-12-19T13:00:00Z",
    )
    assert report["status"] == "COMPARABLE"
    assert report["horizons"]["t7"]["horizon_days"] == 7
    assert report["horizons"]["t1"]["horizon_days"] == 1
    assert report["row_comparison"]["shared_fixtures"] == 1
    assert report["row_comparison"]["changed_feature_rows"] == 1
    assert report["row_comparison"]["unchanged_feature_rows"] == 0
    assert report["outcome_counts"] == {"home_win": 2}
    assert report["boundaries"]["corpora_merged"] is False
    assert report["model_predictions"] == "NO_MODEL_PREDICTIONS"
    assert report["model_skill_claim"] is False
    path = write_horizon_report(report, tmp_path)
    assert json.loads(path.read_text(encoding="utf-8"))["report_sha256"] == report["report_sha256"]
    assert "Changed feature rows" in render_horizon_markdown(report)


def test_horizon_report_rejects_the_same_horizon():
    with pytest.raises(ValueError, match="different horizons"):
        build_horizon_sensitivity(
            _corpus(7, "a" * 64, "row-a"),
            _corpus(7, "b" * 64, "row-b"),
        )
