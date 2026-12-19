from __future__ import annotations

import json

from openfooty.readiness_report import (
    build_readiness_report,
    render_readiness_markdown,
    write_readiness_report,
)


def _corpus() -> dict:
    return {
        "competition_id": "de-bundesliga",
        "corpus_sha256": "a" * 64,
        "corpus_version": "openfooty-backtest-corpus-v1",
        "season_ids": ["de-bundesliga:2025-26"],
        "summary": {
            "by_season": {
                "de-bundesliga:2025-26": {
                    "completed_fixtures": 306,
                    "included_fixtures": 216,
                    "excluded_fixtures": 90,
                    "exclusion_reason_counts": {"history_empty": 10},
                }
            }
        },
        "rows": [{
            "season_id": "de-bundesliga:2025-26",
            "kickoff_utc": "2025-11-21T19:30:00Z",
            "coverage": {
                "home_sos_complete": True,
                "away_sos_complete": False,
                "statistics_rows": 0,
            },
            "temporal_features": {
                "home_team": {"history": {"coverage_complete": True}},
                "away_team": {"history": {"coverage_complete": True}},
            },
        }],
    }


def _forward() -> dict:
    return {
        "status": "BLOCKED",
        "run_date_utc": "2026-12-16",
        "window": {"start_utc_exclusive": "2026-12-16T08:00:00Z", "end_utc_inclusive": "2026-12-23T08:00:00Z"},
        "fixtures_in_horizon": 2,
        "ready_packages": 0,
        "blocked_packages": 2,
        "block_reason_counts": {
            "FIXTURE_IDENTITY_UNRESOLVED": 2,
            "INSUFFICIENT_HISTORY": 1,
        },
        "records": [
            {
                "fixture_id": "f1",
                "competition_id": "de-bundesliga",
                "readiness_status": None,
                "block_reasons": ["FIXTURE_IDENTITY_UNRESOLVED", "INSUFFICIENT_HISTORY"],
            },
            {
                "fixture_id": "f2",
                "competition_id": "eng-pl",
                "readiness_status": None,
                "block_reasons": ["FIXTURE_IDENTITY_UNRESOLVED"],
            },
        ],
    }


def test_readiness_report_counts_both_paths(tmp_path):
    report = build_readiness_report(
        _corpus(), _forward(), generated_at_utc="2026-12-16T09:00:00Z"
    )
    assert report["backtest_competition_id"] == "de-bundesliga"
    assert report["forward_competitions"] == ["de-bundesliga", "eng-pl"]
    season = report["backtest"]["by_season"][0]
    assert season["evaluable_fixtures"] == 1
    assert season["feature_coverage"]["fixtures_with_both_sos_complete"] == 0
    assert season["feature_coverage"]["fixtures_with_temporal_history_complete"] == 1
    assert report["forward"]["by_competition"]["de-bundesliga"]["blocked"] == 1
    assert report["gaps"]["identity_blocked_competitions"] == ["de-bundesliga", "eng-pl"]
    assert report["gaps"]["history_limited_competitions"] == ["de-bundesliga"]
    assert report["gaps"]["statistics_missing"] is True
    assert report["model_predictions"] == "NO_MODEL_PREDICTIONS"
    assert report["model_skill_claim"] is False
    path = write_readiness_report(report, tmp_path)
    assert json.loads(path.read_text(encoding="utf-8"))["report_sha256"] == report["report_sha256"]
    markdown = render_readiness_markdown(report)
    assert "Identity blocked competitions" in markdown
    assert "No model predictions exist" in markdown
