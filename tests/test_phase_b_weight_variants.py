"""Tests for deterministic Phase B weight-variant sensitivity evaluation."""
from __future__ import annotations

import pytest

from openfooty.phase_b_weight_variants import (
    VARIANTS,
    evaluate_variants,
    variant_probabilities,
)

HASH = "a" * 64


def _prediction(
    fixture_id: str,
    kickoff: str,
    actual: tuple[int, int],
    margins: dict[str, float],
) -> dict:
    return {
        "prediction_id": f"pt:{fixture_id}",
        "fixture_id": fixture_id,
        "competition_id": "tst",
        "season_id": "tst:2025-26",
        "home_team_id": "home",
        "away_team_id": "away",
        "kickoff_utc": f"{kickoff}T15:00:00+00:00",
        "prediction_created_at_utc": "2025-01-01T00:00:00+00:00",
        "feature_record_generated_at_utc": "2025-01-01T00:00:00+00:00",
        "feature_record_prediction_ready": True,
        "prediction_ready": True,
        "feature_record_sha256": HASH,
        "model_version": "openfooty-weighted-model-scoring-v1",
        "weight_config_id": "openfooty-original-model-weights-v1",
        "probabilities": {"home": 0.4, "draw": 0.3, "away": 0.3},
        "actual_result": {
            "status": "completed",
            "home_goals": actual[0],
            "away_goals": actual[1],
            "result_observed_at_utc": f"{kickoff}T16:30:00+00:00",
            "source_id": "src",
            "source_url": "https://example.test/r",
            "record_hash": HASH,
        },
        "prediction_component_scores": {
            key: {"normalised_margin": margins.get(key)} for key in margins
        },
    }


def _baseline(fixture_id: str, kickoff: str, actual: tuple[int, int]) -> dict:
    return {
        "fixture_id": fixture_id,
        "kickoff_utc": f"{kickoff}T15:00:00+00:00",
        "status": "completed",
        "home_goals": actual[0],
        "away_goals": actual[1],
        "result_observed_at_utc": f"{kickoff}T16:30:00+00:00",
        "source_id": "src",
        "source_url": "https://example.test/r",
        "record_hash": HASH,
    }


def _corpus() -> tuple[list[dict], list[dict]]:
    all_keys = [
        "recent_form", "goals_scored", "goals_conceded", "home_away",
        "strength_of_schedule", "player_availability", "tactical_analysis",
    ]
    base_margins = {key: 0.0 for key in all_keys}
    predictions = [
        # Four pre-cut (train-side) and four post-cut (evaluation-side) rows.
        _prediction(f"p{i}", f"2025-01-0{i + 1}", (1, 0), dict(base_margins))
        for i in range(8)
    ]
    for row in predictions[4:]:
        row["prediction_component_scores"]["recent_form"]["normalised_margin"] = 20.0
        row["prediction_component_scores"]["home_away"]["normalised_margin"] = 20.0
        row["actual_result"]["home_goals"] = 2
    baselines = [
        _baseline(f"b{i}", f"2024-11-{i + 1:02d}", (2, 0)) for i in range(4)
    ]
    return predictions, baselines


def test_variant_probabilities_respects_zeroed_weight():
    margins = {
        "recent_form": 10.0,
        "goals_scored": 0.0,
        "goals_conceded": 0.0,
        "home_away": 10.0,
        "strength_of_schedule": 0.0,
        "player_availability": 0.0,
        "tactical_analysis": 30.0,
    }
    row = _prediction("p0", "2025-01-01", (1, 0), margins)
    frozen = variant_probabilities(row, VARIANTS["openfooty-original-model-weights-v1"])
    reweighted = variant_probabilities(row, VARIANTS["openfooty-reweighted-v1b"])
    assert frozen is not None and reweighted is not None
    assert frozen["home"] != reweighted["home"]
    # Dropping the tactical weight (here a +30 home margin at 30% weight)
    # reduces the home edge compared with the frozen composite.
    assert reweighted["home"] < frozen["home"]


def test_evaluate_variants_reports_all_variants_deterministically():
    predictions, baselines = _corpus()
    rows_a, cut = evaluate_variants(predictions, baselines)
    rows_b, _ = evaluate_variants(predictions, baselines)
    assert rows_a == rows_b
    assert {row["weight_config_id"] for row in rows_a} == set(VARIANTS)
    for row in rows_a:
        assert row["sample_size"] == 4
        assert 0.0 < row["brier_score"] <= 2.0
        assert row["brier_skill_score"] <= 1.0
    by_id = {row["weight_config_id"]: row for row in rows_a}
    assert (
        by_id["openfooty-reweighted-v1b"]["brier_score"]
        != by_id["openfooty-original-model-weights-v1"]["brier_score"]
    )
    assert cut.startswith("2025-01-0")


def test_variants_with_missing_weight_key_are_rejected():
    predictions, baselines = _corpus()
    with pytest.raises(ValueError):
        evaluate_variants(
            predictions,
            baselines,
            {"bad-variant": {key: 0 for key in ("recent_form",)}},
        )