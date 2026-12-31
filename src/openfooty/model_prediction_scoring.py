"""Weighted seven-component scoring for the frozen V1 baseline.

This module turns a completed unified pre-match feature record into the
approved-model scoring output the app contract expects: per-component margins,
a frozen-weight composite margin and a V1 baseline home/draw/away probability
mapping. Scores come only from the numeric values the feature producers already
computed from pre-kickoff evidence (weighted points rates, goals per match,
venue rates, opponent strength, validated availability impact and validated
tactical compatibility). Nothing is imputed: when a component has no numeric
value the fixture is left unscored and the missing components are reported.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from openfooty.model_feature_record import DEFAULT_WEIGHTS_PATH, load_model_weights

SCORING_VERSION = "openfooty-weighted-model-scoring-v1"
PROBABILITY_VERSION = "openfooty-v1-logistic-baseline-v1"

# Per-component normalisation scales: the denominator applied inside tanh so
# that a margin of one scale unit contributes roughly 76% of its weight.
MARGIN_SCALES = {
    "recent_form": 1.5,
    "goals_scored": 1.0,
    "goals_conceded": 1.0,
    "home_away": 1.5,
    "strength_of_schedule": 0.5,
    "player_availability": 1.0,
    "tactical_analysis": 5.0,
}

SOURCE_GROUPS = {
    "recent_form": "temporal",
    "goals_scored": "temporal",
    "goals_conceded": "temporal",
    "home_away": "temporal",
    "strength_of_schedule": "strength_of_schedule",
    "player_availability": "player_availability",
    "tactical_analysis": "tactical",
}


class ScoringError(ValueError):
    """Raised when a scored value is malformed."""


def _rate(value: Any, field: str) -> float | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if isinstance(value, bool):
        raise ScoringError(f"{field} must be a number, not a boolean")
    try:
        parsed = float(value)
    except (TypeError, ValueError) as error:
        raise ScoringError(f"{field} must be numeric") from error
    if not math.isfinite(parsed):
        raise ScoringError(f"{field} must be finite")
    return parsed


def _venue_points_rate(component: Mapping[str, Any], side: str) -> float:
    key = "home_team_home_venue" if side == "home" else "away_team_away_venue"
    venue = component.get(key) or {}
    return _rate(
        ((venue.get("weighted_features") or {}).get("weighted_points_rate")),
        f"home_away.{side} weighted_points_rate",
    )


def _component_values(feature_record: Mapping[str, Any]) -> dict[str, tuple[float, float]]:
    """Return ``{component_name: (home_value, away_value)}`` from the record.

    Only numeric fields already produced by the feature builders are read. A
    component without both numeric sides is simply absent from the result.
    """
    components = feature_record.get("components")
    if not isinstance(components, Mapping):
        raise ScoringError("feature record has no components mapping")

    values: dict[str, tuple[float, float]] = {}

    recent_form = components.get("recent_form") or {}
    home_rate = _rate((recent_form.get("home") or {}).get("weighted_points_rate"), "recent_form.home")
    away_rate = _rate((recent_form.get("away") or {}).get("weighted_points_rate"), "recent_form.away")
    if home_rate is not None and away_rate is not None:
        values["recent_form"] = (home_rate, away_rate)

    goals_scored = components.get("goals_scored") or {}
    home_gf = _rate(goals_scored.get("home_weighted_goals_for_per_match"), "goals_scored.home")
    away_gf = _rate(goals_scored.get("away_weighted_goals_for_per_match"), "goals_scored.away")
    if home_gf is not None and away_gf is not None:
        values["goals_scored"] = (home_gf, away_gf)

    goals_conceded = components.get("goals_conceded") or {}
    home_ga = _rate(goals_conceded.get("home_weighted_goals_against_per_match"), "goals_conceded.home")
    away_ga = _rate(goals_conceded.get("away_weighted_goals_against_per_match"), "goals_conceded.away")
    if home_ga is not None and away_ga is not None:
        values["goals_conceded"] = (away_ga, home_ga)  # inverted: fewer conceded favours the side

    home_away = components.get("home_away") or {}
    home_venue = _venue_points_rate(home_away, "home")
    away_venue = _venue_points_rate(home_away, "away")
    if home_venue is not None and away_venue is not None:
        values["home_away"] = (home_venue, away_venue)

    strength = components.get("strength_of_schedule") or {}
    home_sos = _rate((strength.get("home") or {}).get("weighted_strength_of_schedule"), "strength_of_schedule.home")
    away_sos = _rate((strength.get("away") or {}).get("weighted_strength_of_schedule"), "strength_of_schedule.away")
    if home_sos is not None and away_sos is not None:
        values["strength_of_schedule"] = (home_sos, away_sos)

    availability = components.get("player_availability") or {}
    observations = availability.get("observations") or {}
    if isinstance(observations, Mapping):
        home_team = observations.get("home_team") or {}
        away_team = observations.get("away_team") or {}
        home_impact = _rate(home_team.get("team_impact_score"), "player_availability.home")
        away_impact = _rate(away_team.get("team_impact_score"), "player_availability.away")
        if home_impact is not None and away_impact is not None:
            values["player_availability"] = (home_impact, away_impact)

    tactical = components.get("tactical_analysis") or {}
    compatibility = tactical.get("tactical_compatibility") or {}
    if compatibility.get("status", {}).get("complete") is True:
        score = _rate(compatibility.get("score"), "tactical_analysis.compatibility")
        if score is not None:
            # Compatibility is defined as a home-minus-away margin.
            values["tactical_analysis"] = (score, 0.0)

    return values


def component_margins(feature_record: Mapping[str, Any]) -> dict[str, float]:
    """Return ``{component_name: home_favouring_margin_in_native_units}``."""
    values = _component_values(feature_record)
    return {
        name: home - away for name, (home, away) in values.items()
    }


def score_prediction(
    feature_record: Mapping[str, Any],
    *,
    weights_path: str | Path = DEFAULT_WEIGHTS_PATH,
    weights: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Score one completed feature record with the frozen V1 weights.

    ``weights`` overrides loading from ``weights_path`` when supplied, so
    callers (e.g. the backtest runner) can score with the exact weight config
    they already loaded instead of silently using the module default.

    Returns an envelope with per-component scores, the composite margin,
    a baseline probability mapping and the strict missing-component list. The
    caller decides whether the output may be emitted as a production forecast.
    """
    if weights is None:
        weights = load_model_weights(weights_path)
    model_weights = weights["model_weights"]

    margins = component_margins(feature_record)
    all_components = set(MARGIN_SCALES)
    missing = sorted(all_components - set(margins))

    component_scores: dict[str, Any] = {}
    composite = 0.0
    for name in all_components:
        weight = model_weights.get("tactical_analysis" if name == "tactical_analysis" else name)
        if weight is None:
            raise ScoringError(f"no frozen weight for component {name}")
        if name not in margins:
            component_scores[name] = {
                "available": False,
                "weight_percent": weight,
                "margin": None,
            }
            continue
        margin = margins[name]
        normalised = round(100.0 * math.tanh(margin / MARGIN_SCALES[name]), 4)
        component_scores[name] = {
            "available": True,
            "weight_percent": weight,
            "margin": round(margin, 4),
            "normalised_margin": normalised,
            "contribution": round((weight / 100.0) * normalised, 4),
        }
        composite += (weight / 100.0) * normalised
    composite = round(composite, 4)

    evidence = _evidence_refs(feature_record, set(margins))
    probabilities = (
        probabilities_from_margin(composite) if not missing else None
    )
    return {
        "scoring_version": SCORING_VERSION,
        "probability_version": PROBABILITY_VERSION,
        "complete": not missing,
        "component_scores": component_scores,
        "composite_margin": composite,
        "prediction_score": composite,
        "prediction_probabilities": probabilities,
        "evidence_refs": evidence,
        "missing_components": missing,
    }


def probabilities_from_margin(margin: float) -> dict[str, float]:
    """Map a composite margin (in [-100, 100]) to home/draw/away percentages.

    A logistic baseline: the home probability rises monotonically in the
    margin, the away probability falls symmmetrically and the draw peaks at a
    balanced match. This is the pre-calibration V1 transform the backtest will
    evaluate; it is deterministic and documented, never invented per fixture.
    """
    if not math.isfinite(margin):
        raise ScoringError("margin must be finite")
    return _logistic_triple(max(-100.0, min(100.0, margin)))


def _logistic_triple(margin: float) -> dict[str, float]:
    a = 0.025
    score = {"home_win": math.exp(a * margin), "draw": math.exp(0.0), "away_win": math.exp(-a * margin)}
    total = sum(score.values())
    return {name: round((value / total) * 100.0, 4) for name, value in score.items()}


def _evidence_refs(feature_record: Mapping[str, Any], available: set[str]) -> list[str]:
    hashes = feature_record.get("component_source_hashes") or {}
    refs: set[str] = set()
    record_hash = feature_record.get("feature_record_sha256")
    if isinstance(record_hash, str) and len(record_hash) == 64:
        refs.add(f"sha256:{record_hash}")
    for component in sorted(available):
        group = SOURCE_GROUPS[component]
        for digest in (hashes.get(group) or []):
            if isinstance(digest, str) and len(digest) == 64:
                refs.add(f"sha256:{digest}")
    return sorted(refs)