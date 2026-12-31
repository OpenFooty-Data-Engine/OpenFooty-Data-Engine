"""Assemble versioned pre-match model features without scoring or predicting."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_WEIGHTS_PATH = ROOT / "config" / "model_feature_weights.json"
FEATURE_RECORD_VERSION = "unified-pre-match-feature-record-v1"

TACTICAL_GROUP_METRICS = {
    "playing_style": (
        "possession_percent",
        "passes",
        "pass_accuracy_percent",
        "crosses_per_100_passes",
        "cross_accuracy_percent",
        "long_balls_per_100_passes",
        "long_ball_accuracy_percent",
    ),
    "defensive_structure": (
        "tackles",
        "effective_tackle_rate_percent",
        "interceptions",
        "clearances",
        "effective_clearance_rate_percent",
        "shots_blocked",
        "saves",
        "fouls",
        "defensive_actions",
        "defensive_actions_per_100_opponent_possession",
    ),
    "attacking_approach": (
        "shots",
        "shots_on_target",
        "tracked_xg",
        "xg_per_tracked_shot",
        "mean_shot_distance_m",
        "penalty_area_shot_share",
        "six_yard_box_shot_share",
        "outside_box_shot_share",
        "open_play_shot_share",
        "set_piece_shot_share",
        "corner_shot_share",
        "direct_free_kick_shot_share",
        "penalty_shot_share",
        "crosses",
        "corners",
    ),
}


def _utc(value: object, field: str) -> datetime:
    raw = str(value or "").strip()
    if not raw:
        raise ValueError(f"Missing {field}")
    parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"Timezone-naive {field}: {raw}")
    return parsed.astimezone(timezone.utc)


def _canonical_sha256(payload: Any) -> str:
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def load_model_weights(path: str | Path = DEFAULT_WEIGHTS_PATH) -> dict[str, Any]:
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    if config.get("schema_version") != 1:
        raise ValueError("Unsupported model feature weight configuration")
    model = config.get("model_weights")
    tactical = config.get("tactical_subweights")
    if not isinstance(model, dict) or not isinstance(tactical, dict):
        raise ValueError("Model and tactical weight maps are required")
    expected_model = {
        "recent_form",
        "goals_scored",
        "goals_conceded",
        "home_away",
        "strength_of_schedule",
        "player_availability",
        "tactical_analysis",
    }
    expected_tactical = {
        "playing_style",
        "defensive_structure",
        "attacking_approach",
        "tactical_compatibility",
    }
    if set(model) != expected_model or set(tactical) != expected_tactical:
        raise ValueError("Model weight keys do not match the original feature contract")
    if any(not isinstance(v, int) or isinstance(v, bool) or v < 0 for v in model.values()):
        raise ValueError("Model weights must be non-negative integer percentages")
    if any(not isinstance(v, int) or isinstance(v, bool) or v < 0 for v in tactical.values()):
        raise ValueError("Tactical subweights must be non-negative integer percentages")
    if sum(model.values()) != 100:
        raise ValueError("Model weights must sum to 100 percent")
    if sum(tactical.values()) != model["tactical_analysis"]:
        raise ValueError("Tactical subweights must sum to the tactical-analysis weight")
    if config.get("weight_unit") != "percent":
        raise ValueError("Model weight unit must be percent")
    policy = config.get("policy", {})
    if (
        policy.get("apply_weights") is not False
        or policy.get("normalize_features") is not False
        or policy.get("renormalize_missing_components") is not False
        or policy.get("impute_missing_values") is not False
        or policy.get("emit_prediction") is not False
        or policy.get("allow_training_rows") is not False
    ):
        raise ValueError("Feature-record configuration must remain non-scoring and fail-closed")
    return config


def _target_signature(target: Mapping[str, Any]) -> tuple[str, ...]:
    return (
        str(target.get("fixture_id") or ""),
        str(target.get("competition_id") or ""),
        str(target.get("season_id") or ""),
        str(target.get("kickoff_utc") or ""),
    )


def _assert_same_target(
    expected: Mapping[str, Any],
    actual: Mapping[str, Any],
    component_name: str,
) -> None:
    if _target_signature(expected) != _target_signature(actual):
        raise ValueError(f"{component_name} target fixture identity does not match temporal features")


def _walk_retrieval_timestamps(value: Any, path: str = "$"):
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}"
            if key in {
                "retrieved_at_utc",
                "source_retrieved_at_utc",
                "latest_selected_source_retrieval_utc",
            } and child not in (None, ""):
                yield child_path, child
            else:
                yield from _walk_retrieval_timestamps(child, child_path)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _walk_retrieval_timestamps(child, f"{path}[{index}]")


def _check_pre_kickoff_retrievals(
    component: Mapping[str, Any],
    kickoff: datetime,
    component_name: str,
) -> None:
    for path, value in _walk_retrieval_timestamps(component):
        retrieved = _utc(value, f"{component_name} {path}")
        if retrieved >= kickoff:
            raise ValueError(
                f"{component_name} contains a source retrieval at/after target kickoff: {path}"
            )


def _collect_hashes(value: Any) -> list[str]:
    found: set[str] = set()

    def visit(node: Any) -> None:
        if isinstance(node, dict):
            for key, child in node.items():
                if key in {
                    "record_hash",
                    "archive_sha256",
                    "snapshot_sha256",
                    "payload_sha256",
                } and isinstance(child, str) and child:
                    found.add(child)
                else:
                    visit(child)
        elif isinstance(node, list):
            for child in node:
                visit(child)

    visit(value)
    return sorted(found)


def _team_history_complete(team: Mapping[str, Any]) -> bool:
    history = team.get("history") or {}
    return (
        history.get("coverage_complete") is True
        and history.get("weighted_features") is not None
    )


def _venue_history_complete(team: Mapping[str, Any]) -> bool:
    venue = team.get("venue_history") or {}
    return (
        venue.get("coverage_complete") is True
        and venue.get("weighted_features") is not None
    )


def _strength_complete(team: Mapping[str, Any]) -> bool:
    return (
        team.get("team_history_complete") is True
        and team.get("opponent_ratings_complete") is True
        and team.get("weighted_strength_of_schedule") is not None
    )


def _tactical_group_status(
    tactical: Mapping[str, Any], group: str
) -> dict[str, Any]:
    missing: dict[str, list[str]] = {}
    for role in ("home_team", "away_team"):
        team = tactical.get(role) or {}
        coverage = team.get("feature_coverage") or {}
        missing[role] = [
            metric
            for metric in TACTICAL_GROUP_METRICS[group]
            if coverage.get(metric, {}).get("complete") is not True
        ]
    complete = not any(missing.values()) and all(
        (tactical.get(role) or {}).get("history_complete") is True
        for role in ("home_team", "away_team")
    )
    return {
        "status": "complete" if complete else "incomplete",
        "complete": complete,
        "missing_metrics_by_team": missing,
    }


def _component_status(complete: bool, reason: str) -> dict[str, Any]:
    return {
        "status": "complete" if complete else "incomplete",
        "complete": complete,
        "reason": reason if not complete else None,
    }


def build_unified_pre_match_feature_record(
    temporal_feature: Mapping[str, Any],
    strength_feature: Mapping[str, Any],
    tactical_feature: Mapping[str, Any],
    availability_feature: Mapping[str, Any] | None = None,
    *,
    weights_path: str | Path = DEFAULT_WEIGHTS_PATH,
    now: datetime | None = None,
    apply_scoring: bool = False,
) -> dict[str, Any]:
    """Join feature outputs for one exact target fixture.

``apply_scoring`` additionally runs the frozen-weight V1 scoring on the joined
components. A fixture with an incomplete component is never scored (no
imputation); the aggregation is only applied when the caller opts in.
"""
    weights = load_model_weights(weights_path)
    target = temporal_feature.get("target_fixture")
    if not isinstance(target, Mapping):
        raise ValueError("Temporal feature output is missing target_fixture")
    fixture_id = str(target.get("fixture_id") or "")
    competition_id = str(target.get("competition_id") or "")
    home_id = str(target.get("home_team_id") or "")
    away_id = str(target.get("away_team_id") or "")
    if not fixture_id or not competition_id or not home_id or not away_id or home_id == away_id:
        raise ValueError("Temporal target fixture has incomplete or conflicting identity")
    kickoff = _utc(target.get("kickoff_utc"), "target kickoff")
    target_retrieved = _utc(target.get("retrieved_at_utc"), "target retrieved_at_utc")
    if target_retrieved >= kickoff:
        raise ValueError("Target fixture was not retrieved before kickoff")

    strength_target = strength_feature.get("target_fixture")
    tactical_target = tactical_feature.get("target_fixture")
    if not isinstance(strength_target, Mapping) or not isinstance(tactical_target, Mapping):
        raise ValueError("Strength and tactical features must include target_fixture")
    _assert_same_target(target, strength_target, "Strength-of-schedule")
    _assert_same_target(target, tactical_target, "Tactical")

    temporal_policy = temporal_feature.get("history_policy") or {}
    strength_policy = strength_feature.get("history_policy") or {}
    tactical_policy = tactical_feature.get("history_policy") or {}
    for name, policy in (
        ("temporal", temporal_policy),
        ("strength-of-schedule", strength_policy),
        ("tactical", tactical_policy),
    ):
        if name == "strength-of-schedule":
            strict_scope = (
                policy.get("strict_kickoff_and_retrieval_time_boundaries") is True
                and policy.get("opponent_strength_as_of_historical_match_kickoff") is True
            )
        else:
            strict_scope = policy.get("strictly_before_target_kickoff") is True
        if not strict_scope:
            raise ValueError(f"{name} history policy does not enforce strict pre-kickoff scope")
        if policy.get("target_fixtures_current_season_only") is not True:
            raise ValueError(f"{name} history policy does not restrict targets to current season")
        if policy.get("older_season_fallback") is not False:
            raise ValueError(f"{name} history policy allows an older-season fallback")

    home_temporal = temporal_feature.get("home_team") or {}
    away_temporal = temporal_feature.get("away_team") or {}
    home_strength = strength_feature.get("home_team") or {}
    away_strength = strength_feature.get("away_team") or {}
    home_tactical = tactical_feature.get("home_team") or {}
    away_tactical = tactical_feature.get("away_team") or {}
    if (
        str(home_temporal.get("team_id")) != home_id
        or str(away_temporal.get("team_id")) != away_id
        or str(home_strength.get("team_id")) != home_id
        or str(away_strength.get("team_id")) != away_id
        or str(home_tactical.get("team_id")) != home_id
        or str(away_tactical.get("team_id")) != away_id
    ):
        raise ValueError("One or more feature components have mismatched home/away team identity")

    _check_pre_kickoff_retrievals(temporal_feature, kickoff, "Temporal")
    _check_pre_kickoff_retrievals(strength_feature, kickoff, "Strength-of-schedule")
    _check_pre_kickoff_retrievals(tactical_feature, kickoff, "Tactical")

    if availability_feature is not None:
        if str(availability_feature.get("fixture_id") or "") != fixture_id:
            raise ValueError("Availability observations refer to a different fixture")
        if str(availability_feature.get("competition_id") or "") != competition_id:
            raise ValueError("Availability observations refer to a different competition")
        if str(availability_feature.get("as_of_kickoff_utc") or "") != str(target["kickoff_utc"]):
            raise ValueError("Availability observations refer to a different target kickoff")
        if availability_feature.get("supported") is False:
            if (
                str(availability_feature.get("home_team_id") or "") != home_id
                or str(availability_feature.get("away_team_id") or "") != away_id
            ):
                raise ValueError("Unsupported availability observation has mismatched team identity")
        else:
            availability_home = availability_feature.get("home_team") or {}
            availability_away = availability_feature.get("away_team") or {}
            if availability_home.get("canonical_team_id") != home_id:
                raise ValueError("Availability home-team identity mismatch")
            if availability_away.get("canonical_team_id") != away_id:
                raise ValueError("Availability away-team identity mismatch")
            _check_pre_kickoff_retrievals(availability_feature, kickoff, "Availability")

    temporal_home_complete = _team_history_complete(home_temporal)
    temporal_away_complete = _team_history_complete(away_temporal)
    venue_home_complete = _venue_history_complete(home_temporal)
    venue_away_complete = _venue_history_complete(away_temporal)
    sos_home_complete = _strength_complete(home_strength)
    sos_away_complete = _strength_complete(away_strength)

    tactical_groups = {
        group: _tactical_group_status(tactical_feature, group)
        for group in (
            "playing_style",
            "defensive_structure",
            "attacking_approach",
        )
    }
    compatibility = tactical_feature.get("tactical_matchup") or {}
    compatibility_score = compatibility.get("compatibility_score")
    compatibility_validated = (
        compatibility_score is not None
        and compatibility.get("compatibility_validated") is True
        and compatibility.get("compatibility_calibrated") is True
        and bool(compatibility.get("formula_version"))
    )
    if compatibility_score is not None and not compatibility_validated:
        raise ValueError("Tactical compatibility score is present without validation metadata")

    availability_supported = (
        availability_feature is not None
        and availability_feature.get("supported") is not False
    )
    availability_impact_validated = (
        availability_supported
        and availability_feature.get("team_impact_score") is not None
        and availability_feature.get("team_impact_validated") is True
        and availability_feature.get("team_impact_calibrated") is True
        and bool(availability_feature.get("team_impact_formula_version"))
    )
    if (
        availability_feature is not None
        and availability_feature.get("team_impact_score") is not None
        and not availability_impact_validated
    ):
        raise ValueError("Availability impact score is present without validation metadata")

    components = {
        "recent_form": {
            "weight_percent": weights["model_weights"]["recent_form"],
            "status": _component_status(
                temporal_home_complete and temporal_away_complete,
                "Both teams require complete pre-match last-10 history",
            ),
            "home": {
                "form_last_10": (home_temporal.get("history") or {}).get("form_last_10"),
                "weighted_points_rate": (
                    ((home_temporal.get("history") or {}).get("weighted_features") or {})
                    .get("weighted_points_rate")
                ),
            },
            "away": {
                "form_last_10": (away_temporal.get("history") or {}).get("form_last_10"),
                "weighted_points_rate": (
                    ((away_temporal.get("history") or {}).get("weighted_features") or {})
                    .get("weighted_points_rate")
                ),
            },
        },
        "goals_scored": {
            "weight_percent": weights["model_weights"]["goals_scored"],
            "status": _component_status(
                temporal_home_complete and temporal_away_complete,
                "Both teams require complete scored last-10 history",
            ),
            "home_weighted_goals_for_per_match": (
                ((home_temporal.get("history") or {}).get("weighted_features") or {})
                .get("weighted_goals_for_per_match")
            ),
            "away_weighted_goals_for_per_match": (
                ((away_temporal.get("history") or {}).get("weighted_features") or {})
                .get("weighted_goals_for_per_match")
            ),
        },
        "goals_conceded": {
            "weight_percent": weights["model_weights"]["goals_conceded"],
            "status": _component_status(
                temporal_home_complete and temporal_away_complete,
                "Both teams require complete scored last-10 history",
            ),
            "home_weighted_goals_against_per_match": (
                ((home_temporal.get("history") or {}).get("weighted_features") or {})
                .get("weighted_goals_against_per_match")
            ),
            "away_weighted_goals_against_per_match": (
                ((away_temporal.get("history") or {}).get("weighted_features") or {})
                .get("weighted_goals_against_per_match")
            ),
        },
        "home_away": {
            "weight_percent": weights["model_weights"]["home_away"],
            "status": _component_status(
                venue_home_complete and venue_away_complete,
                "Both teams require complete target-venue last-10 history",
            ),
            "home_team_home_venue": home_temporal.get("venue_history"),
            "away_team_away_venue": away_temporal.get("venue_history"),
        },
        "strength_of_schedule": {
            "weight_percent": weights["model_weights"]["strength_of_schedule"],
            "status": _component_status(
                sos_home_complete and sos_away_complete,
                "Both teams require complete last-10 opponent ratings",
            ),
            "home": home_strength,
            "away": away_strength,
        },
        "player_availability": {
            "weight_percent": weights["model_weights"]["player_availability"],
            "status": _component_status(
                availability_impact_validated,
                "No validated team-impact aggregation is available; raw observations remain diagnostic only",
            ),
            "observations": availability_feature,
            "team_impact_score": (
                availability_feature.get("team_impact_score")
                if availability_feature else None
            ),
        },
        "tactical_analysis": {
            "weight_percent": weights["model_weights"]["tactical_analysis"],
            "status": _component_status(
                all(item["complete"] for item in tactical_groups.values())
                and compatibility_validated,
                "Tactical subcomponents require complete metric coverage and a validated compatibility formula",
            ),
            "subweights_percent": weights["tactical_subweights"],
            "playing_style": {
                "status": tactical_groups["playing_style"],
                "home": home_tactical.get("playing_style"),
                "away": away_tactical.get("playing_style"),
            },
            "defensive_structure": {
                "status": tactical_groups["defensive_structure"],
                "home": home_tactical.get("defensive_structure"),
                "away": away_tactical.get("defensive_structure"),
            },
            "attacking_approach": {
                "status": tactical_groups["attacking_approach"],
                "home": home_tactical.get("attacking_approach"),
                "away": away_tactical.get("attacking_approach"),
            },
            "tactical_compatibility": {
                "status": _component_status(
                    compatibility_validated,
                    "Compatibility score is not validated and calibrated",
                ),
                "score": compatibility_score,
                "descriptive_context": compatibility,
            },
            "source": tactical_feature.get("source"),
        },
    }

    blockers = []
    for name, component in components.items():
        if component["status"]["complete"] is not True:
            blockers.append(f"INCOMPLETE_COMPONENT:{name}")
    blockers.append("WEIGHTED_SCORING_NOT_IMPLEMENTED")
    blockers.append("PREDICTION_AND_TRAINING_USE_DISABLED")

    component_hashes = {
        "temporal": _collect_hashes(temporal_feature),
        "strength_of_schedule": _collect_hashes(strength_feature),
        "tactical": _collect_hashes(tactical_feature),
        "player_availability": _collect_hashes(availability_feature or {}),
    }
    deterministic_payload = {
        "schema_version": FEATURE_RECORD_VERSION,
        "target_fixture": dict(target),
        "weight_config": weights,
        "component_source_hashes": component_hashes,
        "components": components,
    }
    record_hash = _canonical_sha256(deterministic_payload)
    generated = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)

    scoring = None
    if apply_scoring:
        from openfooty.model_prediction_scoring import score_prediction

        scoring = score_prediction(
            {
                "components": components,
                "component_source_hashes": component_hashes,
                "feature_record_sha256": record_hash,
            }
        )
    scoring_complete = bool(scoring and scoring["complete"])
    if apply_scoring:
        blockers = [
            blocker for blocker in blockers if blocker != "WEIGHTED_SCORING_NOT_IMPLEMENTED"
        ]
    return {
        "schema_version": FEATURE_RECORD_VERSION,
        "feature_record_id": f"{fixture_id}:{record_hash[:16]}",
        "generated_at_utc": generated.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "feature_record_sha256": record_hash,
        "target_fixture": dict(target),
        "weight_config": weights,
        "component_source_hashes": component_hashes,
        "components": components,
        "feature_record_complete": all(
            component["status"]["complete"] for component in components.values()
        ),
        "prediction_ready": scoring_complete,
        "prediction_score": scoring["prediction_score"] if scoring_complete else None,
        "prediction_probabilities": (
            scoring["prediction_probabilities"] if scoring_complete else None
        ),
        "weights_applied": scoring_complete,
        "normalization_applied": scoring_complete,
        "missing_component_renormalization_applied": False,
        "training_use": False,
        "blockers": sorted(set(blockers)),
        "provenance": {
            "temporal_feature_version": temporal_feature.get("feature_version"),
            "strength_feature_version": strength_feature.get("feature_version"),
            "tactical_feature_version": tactical_feature.get("feature_version"),
            "tactical_source": (tactical_feature.get("source") or {}).get("source_id"),
            "availability_source": (
                availability_feature.get("source_id") if availability_feature else None
            ),
        },
    }


def write_feature_record(
    record: Mapping[str, Any], output_dir: str | Path
) -> Path:
    """Write an idempotent content-addressed record; never overwrite different content."""
    fixture_id = str(record.get("target_fixture", {}).get("fixture_id") or "")
    season_id = str(record.get("target_fixture", {}).get("season_id") or "")
    competition_id = str(record.get("target_fixture", {}).get("competition_id") or "")
    digest = str(record.get("feature_record_sha256") or "")
    if not fixture_id or not season_id or not competition_id or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("Feature record identity/hash is incomplete")
    safe_fixture = re.sub(r"[^A-Za-z0-9._-]+", "_", fixture_id)
    path = (
        Path(output_dir)
        / season_id
        / competition_id
        / f"{safe_fixture}_{digest[:16]}.json"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(record, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists():
        existing = json.loads(path.read_text(encoding="utf-8"))
        if existing.get("feature_record_sha256") != digest:
            raise FileExistsError(f"Refusing to overwrite different feature record: {path}")
        return path
    path.write_text(payload, encoding="utf-8")
    return path
