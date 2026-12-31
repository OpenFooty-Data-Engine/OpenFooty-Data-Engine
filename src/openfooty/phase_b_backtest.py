"""Phase B: chronological, leakage-safe backtest of the frozen-weight V1 scorer.

This runner evaluates the engine's production seven-component scoring formulas
against matches that have already been played and settled. It uses the same
producers the live path uses (``temporal_features``, ``strength_of_schedule``,
``tactical_rule_score``) and the same scorer (``model_prediction_scoring``) and
evaluator (``evaluation``), but pulls its records straight from the operational
PostgreSQL database instead of a CSV snapshot.

Historical scope
----------------
The operational database holds a full prior season (2025-26) of results and
accepted team statistics for the target competitions, plus UEFA 2024-25 and
2025-26. Player-level availability evidence is not available for the prior
domestic seasons, so every historical forecast is produced on a documented
reduced basis: the ``player_availability`` component is marked unavailable and
its weight (5%) is excluded from the composite. No value is imputed.

Leakage safety
--------------
A target fixture is scored only from evidence strictly before its kickoff
(results, statistics and opponent ratings are all scoped before kickoff by the
producers). Result rows carry ``availability_basis="observed_retrieval"`` with
an availability timestamp equal to the match kickoff, which is the earliest
point the outcome could be known; a row is only ever used when a later target
kicks off after it. Nothing is invented: every score, probability and outcome
is computed from accepted database rows, and provenance (source URL, source id
and content hash) is carried through from the evidence tables.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping

from openfooty.evaluation import (
    build_evaluation_report,
    write_evaluation_report,
)
from openfooty.model_feature_record import DEFAULT_WEIGHTS_PATH, load_model_weights
from openfooty.model_prediction_scoring import (
    probabilities_from_margin,
    score_prediction,
)
from openfooty.strength_of_schedule import build_strength_of_schedule_features
from openfooty.tactical_rule_score import build_rule_scored_tactics
from openfooty.temporal_features import build_pre_match_team_features

BACKTEST_VERSION = "openfooty-phase-b-backtest-v1"
REDUCED_BASIS_MODEL_VERSION = "openfooty-weighted-model-scoring-v1:reduced-basis"
WEIGHT_CONFIG_ID = "openfooty-original-model-weights-v1"
SEASON_CHAIN = {
    "2026-27": "2025-26",
    "2025-26": "2024-25",
    "2024-25": "2023-24",
}
CORE_SEASONS = ("2025-26",)
COMPLETED = "completed"
AVAILABILITY_BASIS = "observed_retrieval"


def _stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _sha256(payload: Any) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
            "utf-8"
        )
    ).hexdigest()


def _parse_utc(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def reduced_basis_probabilities(normalized_margin: float) -> dict[str, float]:
    """Map a normalised composite margin to float probabilities that sum to 1."""
    raw = probabilities_from_margin(normalized_margin)
    probabilities = {
        "home": raw["home_win"] / 100.0,
        "draw": raw["draw"] / 100.0,
        "away": raw["away_win"] / 100.0,
    }
    total = sum(probabilities.values())
    probabilities = {label: round(value / total, 9) for label, value in probabilities.items()}
    largest = max(probabilities, key=probabilities.get)
    probabilities[largest] = round(probabilities[largest] + (1.0 - sum(probabilities.values())), 9)
    return probabilities


def _record_row(
    fixture_id: str,
    competition_id: str,
    season_id: str,
    home_team_id: str,
    away_team_id: str,
    kickoff_utc: str,
    home_score: int,
    away_score: int,
    source_key: str,
    source_url: str,
    record_hash: str,
) -> dict[str, Any]:
    return {
        "match_id": fixture_id,
        "fixture_id": fixture_id,
        "source_id": source_key,
        "source_record_id": fixture_id,
        "season_id": season_id,
        "competition_id": competition_id,
        "home_team_id": home_team_id,
        "away_team_id": away_team_id,
        "kickoff_utc": kickoff_utc,
        "status": COMPLETED,
        "home_goals": home_score,
        "away_goals": away_score,
        "home_score": home_score,
        "away_score": away_score,
        "source_url": source_url or "",
        "record_hash": record_hash or "",
        "retrieved_at_utc": kickoff_utc,
        "availability_basis": AVAILABILITY_BASIS,
        "availability_utc": kickoff_utc,
    }


def _target_row(
    fixture_id: str,
    competition_id: str,
    season_id: str,
    home_team_id: str,
    away_team_id: str,
    kickoff_utc: str,
    source_key: str,
    source_url: str,
    record_hash: str,
    forecast_lead_hours: int,
) -> dict[str, Any]:
    kickoff = _parse_utc(kickoff_utc)
    retrieved = kickoff - timedelta(hours=forecast_lead_hours)
    return {
        "fixture_id": fixture_id,
        "season_id": season_id,
        "competition_id": competition_id,
        "home_team_id": home_team_id,
        "away_team_id": away_team_id,
        "kickoff_utc": kickoff_utc,
        "retrieved_at_utc": _stamp(retrieved),
        "source_id": source_key,
        "source_record_id": fixture_id,
        "record_hash": record_hash or "",
        "source_url": source_url or "",
    }


def _load_rows(
    conn,
    season_keys: tuple[str, ...],
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    sql = """
    SELECT
      f.fixture_id::text AS fixture_id,
      f.competition_key AS competition_id,
      f.season_key AS season_id,
      f.home_team_id::text AS home_team_id,
      f.away_team_id::text AS away_team_id,
      f.kickoff_utc::text AS kickoff_utc,
      r.home_score::text AS home_score,
      r.away_score::text AS away_score,
      r.observed_at::text AS observed_at,
      r.recorded_at::text AS recorded_at,
      COALESCE(e.source_id::text, '') AS source_id,
      COALESCE(r.source_url, '') AS source_url,
      COALESCE(e.content_sha256, '') AS record_hash
    FROM openfooty.v_prediction_fixtures f
    JOIN openfooty.v_prediction_results r ON r.fixture_id = f.fixture_id
    LEFT JOIN openfooty.evidence_records e ON e.evidence_id = r.evidence_id
    WHERE f.season_key LIKE ANY(%s)
      AND f.lifecycle_status = 'completed'
    """
    patterns = [f"%:{season}" for season in season_keys]
    with conn.cursor() as cur:
        cur.execute(sql, (patterns,))
        cols = [d[0] for d in cur.description]
        raw = cur.fetchall()
    rows = [dict(zip(cols, row)) for row in raw]
    # The results view can carry two evidence rows for the same fixture (both
    # accepted, identical score, recorded seconds apart). Keep the first
    # recorded deterministic row per fixture so the history stays a clean set.
    rows.sort(key=lambda row: (row["fixture_id"], row.get("recorded_at") or "", row.get("source_url") or ""))
    seen: set[str] = set()
    rows = [row for row in rows if not (row["fixture_id"] in seen or seen.add(row["fixture_id"]))]
    source_ids = {row["source_id"] for row in rows if row["source_id"]}
    source_key_map: dict[str, str] = {}
    if source_ids:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT source_id::text, source_key FROM openfooty.sources WHERE source_id = ANY(%s)",
                (list(source_ids),),
            )
            for sid, key in cur.fetchall():
                source_key_map[sid] = key
    return rows, source_key_map


def _stats_by_fixture(
    conn,
    season_keys: tuple[str, ...],
) -> dict[str, list[tuple[str, str, str, float]]]:
    sql = """
    SELECT
      fx.fixture_id::text AS fixture_id,
      fts.team_id::text AS team_id,
      sd.metric_key AS metric,
      fx.home_team_id::text AS home_team_id,
      fts.numeric_value::float8 AS value
    FROM openfooty.fixture_team_statistics fts
    JOIN openfooty.fixtures fx ON fx.fixture_id = fts.fixture_id
    JOIN openfooty.competition_seasons cs ON cs.season_id = fx.season_id
    JOIN openfooty.statistic_definitions sd ON sd.statistic_id = fts.statistic_id
    WHERE cs.season_key LIKE ANY(%s)
      AND fx.lifecycle_status = 'completed'
      AND fts.status = 'accepted'
      AND sd.metric_key IN ('shots', 'shots_on_target')
    """
    patterns = [f"%:{season}" for season in season_keys]
    out: dict[str, list[tuple[str, str, str, float]]] = {}
    with conn.cursor() as cur:
        cur.execute(sql, (patterns,))
        for fixture_id, team_id, metric, home_team_id, value in cur.fetchall():
            role = "home" if team_id == home_team_id else "away"
            out.setdefault(fixture_id, []).append((team_id, metric, role, value))
    return out


def _tactical_assessment(
    prior_stats: list[tuple[str, str, str, str, float]],
    home_team_id: str,
    away_team_id: str,
) -> tuple[dict[str, Any] | None, int | None]:
    """Score one matchup from pre-kickoff shots statistics.

    Each stat tuple is ``(fixture_id, team_id, metric, role, value)``. Distinct
    fixtures per team give the matches-reviewed count; a team needs at least 3
    scored fixtures with shot data before the rules module will score.
    """
    buckets: dict[str, dict[str, float]] = {}
    match_ids: dict[str, set[str]] = {}
    for (fixture_id, team_id, metric, role, value) in prior_stats:
        bucket = buckets.setdefault(
            team_id, {"shots_for": 0.0, "shots_against": 0.0, "sot_for": 0.0, "sot_against": 0.0}
        )
        if metric == "shots":
            if role == "home":
                bucket["shots_for"] += value
            else:
                bucket["shots_against"] += value
        elif metric == "shots_on_target":
            if role == "home":
                bucket["sot_for"] += value
            else:
                bucket["sot_against"] += value
        match_ids.setdefault(team_id, set()).add(fixture_id)
    team_rates: dict[str, dict[str, float]] = {}
    match_counts: dict[str, int] = {}
    for team_id, bucket in buckets.items():
        count = len(match_ids.get(team_id, set()))
        total_shots = bucket["shots_for"] + bucket["shots_against"]
        if count < 3 or total_shots <= 0:
            continue
        team_rates[team_id] = {
            "shot_share": bucket["shots_for"] / total_shots,
            "shots_on_target_for_per_match": bucket["sot_for"] / count,
            "shots_on_target_against_per_match": bucket["sot_against"] / count,
        }
        match_counts[team_id] = count
    if home_team_id not in team_rates or away_team_id not in team_rates:
        return None, None
    matches_reviewed = min(match_counts[home_team_id], match_counts[away_team_id])
    assessment = build_rule_scored_tactics(
        home_team_id=home_team_id,
        away_team_id=away_team_id,
        team_rates=team_rates,
        matches_reviewed=matches_reviewed,
        cross_division=False,
    )
    if assessment.get("available") is not True:
        return None, None
    return assessment, matches_reviewed


def _build_predictions(
    rows: list[dict[str, Any]],
    stats_by_fixture: Mapping[str, list[tuple[str, str, str, float]]],
    weights: Mapping[str, Any],
    *,
    forecast_lead_hours: int,
    require_venue: bool,
) -> tuple[list[dict[str, Any]], Counter, list[dict[str, Any]]]:
    by_competition: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        by_competition.setdefault(row["competition_id"], []).append(row)

    predictions: list[dict[str, Any]] = []
    baseline_results: list[dict[str, Any]] = []
    excluded = Counter()

    for competition_id, comp_rows in sorted(by_competition.items()):
        season_ids = sorted({row["season_id"] for row in comp_rows})
        for season_id in season_ids:
            prior_tag = season_id.rsplit(":", 1)[-1]
            prev_season_id = f"{competition_id}:{SEASON_CHAIN[prior_tag]}" if prior_tag in SEASON_CHAIN else None
            competition_history = sorted(
                (row for row in comp_rows if row["season_id"] in (season_id, prev_season_id)),
                key=lambda r: (r["kickoff_utc"], r["fixture_id"]),
            )
            targets = sorted(
                (row for row in comp_rows if row["season_id"] == season_id),
                key=lambda r: (r["kickoff_utc"], r["fixture_id"]),
            )
            history_rows = [
                _record_row(
                    fixture_id=row["fixture_id"],
                    competition_id=competition_id,
                    season_id=row["season_id"],
                    home_team_id=row["home_team_id"],
                    away_team_id=row["away_team_id"],
                    kickoff_utc=row["kickoff_utc"],
                    home_score=int(row["home_score"] or 0),
                    away_score=int(row["away_score"] or 0),
                    source_key=row["_source_key"],
                    source_url=row["_source_url"],
                    record_hash=row["_record_hash"],
                )
                for row in competition_history
            ]
            for target in targets:
                kickoff_utc = target["kickoff_utc"]
                target_row = _target_row(
                    fixture_id=target["fixture_id"],
                    competition_id=competition_id,
                    season_id=season_id,
                    home_team_id=target["home_team_id"],
                    away_team_id=target["away_team_id"],
                    kickoff_utc=kickoff_utc,
                    source_key=target["_source_key"],
                    source_url=target["_source_url"],
                    record_hash=target["_record_hash"],
                    forecast_lead_hours=forecast_lead_hours,
                )
                target_history = [
                    row for row in history_rows if row["match_id"] != target_row["fixture_id"]
                ]
                try:
                    temporal = build_pre_match_team_features(
                        target_history,
                        [target_row],
                        current_season_id=season_id,
                        previous_season_id=prev_season_id or f"{competition_id}:0000-00",
                    )[0]
                    sos = build_strength_of_schedule_features(
                        target_history,
                        [target_row],
                        current_season_id=season_id,
                        previous_season_id=prev_season_id or f"{competition_id}:0000-00",
                    )[0]
                except Exception as exc:
                    excluded[f"producer_error:{type(exc).__name__}:{str(exc)[:60]}"] += 1
                    continue

                home_temporal = temporal["home_team"]
                away_temporal = temporal["away_team"]
                home_features = (home_temporal.get("history") or {}).get("weighted_features") or {}
                away_features = (away_temporal.get("history") or {}).get("weighted_features") or {}

                kickoff_dt = _parse_utc(kickoff_utc)
                history_kickoffs = {
                    row["fixture_id"]: _parse_utc(row["kickoff_utc"])
                    for row in competition_history
                }
                prior_stats = []
                for fixture_id, stats in stats_by_fixture.items():
                    match_kickoff = history_kickoffs.get(fixture_id)
                    if match_kickoff is None or match_kickoff >= kickoff_dt:
                        continue
                    prior_stats.extend(
                        (fixture_id, team_id, metric, role, value)
                        for (team_id, metric, role, value) in stats
                    )
                tactical, matches_reviewed = _tactical_assessment(
                    prior_stats,
                    target["home_team_id"],
                    target["away_team_id"],
                )
                if tactical is None:
                    excluded["tactical_unavailable"] += 1
                tactical_complete = tactical is not None
                tactical_margin = (
                    tactical["home"]["tactical_score"] - tactical["away"]["tactical_score"]
                    if tactical_complete
                    else None
                )

                components = {
                    "recent_form": {
                        "home": {"weighted_points_rate": home_features.get("weighted_points_rate")},
                        "away": {"weighted_points_rate": away_features.get("weighted_points_rate")},
                    },
                    "goals_scored": {
                        "home_weighted_goals_for_per_match": home_features.get("weighted_goals_for_per_match"),
                        "away_weighted_goals_for_per_match": away_features.get("weighted_goals_for_per_match"),
                    },
                    "goals_conceded": {
                        "home_weighted_goals_against_per_match": home_features.get("weighted_goals_against_per_match"),
                        "away_weighted_goals_against_per_match": away_features.get("weighted_goals_against_per_match"),
                    },
                    "home_away": {
                        "home_team_home_venue": home_temporal.get("venue_history"),
                        "away_team_away_venue": away_temporal.get("venue_history"),
                    },
                    "strength_of_schedule": {
                        "home": sos["home_team"],
                        "away": sos["away_team"],
                    },
                    "tactical_analysis": {
                        "tactical_compatibility": {
                            "status": {"complete": tactical_complete},
                            "score": tactical_margin,
                        }
                    },
                }
                try:
                    scoring = score_prediction({"components": components}, weights=weights)
                except Exception as exc:
                    excluded[f"scoring_error:{type(exc).__name__}"] += 1
                    continue

                available = {
                    name
                    for name, detail in scoring.get("component_scores", {}).items()
                    if detail.get("available") is True
                }
                if not {"recent_form", "goals_scored", "goals_conceded", "strength_of_schedule", "tactical_analysis"} <= available:
                    excluded["core_components_missing"] += 1
                    continue
                if require_venue and "home_away" not in available:
                    excluded["venue_component_missing"] += 1
                    continue

                composite = scoring["composite_margin"]
                missing = scoring.get("missing_components") or []
                basis = sum(weights["model_weights"][name] for name in available)
                if basis <= 0:
                    excluded["zero_basis"] += 1
                    continue
                normalized_margin = composite / (basis / 100.0)
                probabilities = reduced_basis_probabilities(normalized_margin)
                feature_hash = _sha256(
                    {
                        "target_fixture": target_row["fixture_id"],
                        "kickoff_utc": kickoff_utc,
                        "basis_percent": basis,
                        "components": {
                            name: components[name] for name in sorted(available)
                        },
                    }
                )
                forecast_time = _parse_utc(kickoff_utc) - timedelta(hours=forecast_lead_hours)
                home_score = int(target["home_score"] or 0)
                away_score = int(target["away_score"] or 0)
                # Backtest observation policy: a result is knowable at full time
                # plus a small buffer, never at its December ingestion timestamp.
                observed_at = _stamp(_parse_utc(kickoff_utc) + timedelta(minutes=90))
                result = {
                    "status": COMPLETED,
                    "home_goals": home_score,
                    "away_goals": away_score,
                    "result_observed_at_utc": observed_at,
                    "source_id": target["_source_key"],
                    "source_url": target["_source_url"],
                    "record_hash": target["_record_hash"],
                }
                predictions.append(
                    {
                        "prediction_id": f"{BACKTEST_VERSION}:{target['fixture_id']}",
                        "fixture_id": target["fixture_id"],
                        "competition_id": competition_id,
                        "season_id": season_id,
                        "home_team_id": target["home_team_id"],
                        "away_team_id": target["away_team_id"],
                        "kickoff_utc": kickoff_utc,
                        "prediction_created_at_utc": _stamp(forecast_time),
                        "feature_record_generated_at_utc": _stamp(forecast_time),
                        "feature_record_prediction_ready": True,
                        "prediction_ready": True,
                        "feature_record_sha256": feature_hash,
                        "model_version": REDUCED_BASIS_MODEL_VERSION,
                        "weight_config_id": WEIGHT_CONFIG_ID,
                        "probabilities": probabilities,
                        "prediction_basis_percent": basis,
                        "prediction_missing_components": missing,
                        "prediction_architecture": "six-component-reduced-basis",
                        "prediction_composite_margin": composite,
                        "prediction_component_scores": {
                            name: {
                                "margin": detail.get("margin"),
                                "normalised_margin": detail.get("normalised_margin"),
                                "contribution": detail.get("contribution"),
                                "weight_percent": detail.get("weight_percent"),
                            }
                            for name, detail in scoring.get("component_scores", {}).items()
                        },
                        "actual_result": result,
                    }
                )
                baseline_results.append(
                    {
                        "fixture_id": target["fixture_id"],
                        "kickoff_utc": kickoff_utc,
                        "status": COMPLETED,
                        "home_goals": home_score,
                        "away_goals": away_score,
                        "result_observed_at_utc": observed_at,
                        "source_id": target["_source_key"],
                        "source_url": target["_source_url"],
                        "record_hash": target["_record_hash"],
                    }
                )

    return predictions, excluded, baseline_results


def _summary_table(report: Mapping[str, Any]) -> str:
    lines = ["| competition | matches | accuracy | brier | log_loss | ece | base_brier | skill |", "|---|---|---|---|---|---|---|---|"]
    overall = report["metrics"]
    base = overall.get("baseline") or {}
    lines.append(
        "| **all** | {} | {} | {} | {} | {} | {} | {} |".format(
            overall["sample_size"], overall["accuracy"], overall["brier_score"],
            overall["log_loss"], overall["calibration"]["expected_calibration_error"],
            base.get("brier_score"), base.get("brier_skill_score"),
        )
    )
    for row in report.get("breakdowns") or []:
        m = row["metrics"]
        b = m.get("baseline") or {}
        lines.append(
            "| {}:{} | {} | {} | {} | {} | {} | {} | {} |".format(
                row["competition_id"], row["season_id"], m["sample_size"], m["accuracy"],
                m["brier_score"], m["log_loss"], m["calibration"]["expected_calibration_error"],
                b.get("brier_score"), b.get("brier_skill_score"),
            )
        )
    return "\n".join(lines)


def _cache_path(output_dir: str | Path) -> Path:
    return Path(output_dir) / "phase_b_predictions.json"


def run_backtest(
    *,
    database_url: str,
    output_dir: str | Path,
    season_keys: tuple[str, ...] = CORE_SEASONS,
    require_venue: bool = True,
    forecast_lead_hours: int = 24,
    max_targets: int | None = None,
    evaluation_cut_utc: str | None = None,
    refresh: bool = False,
) -> dict[str, Any]:
    weights = load_model_weights(DEFAULT_WEIGHTS_PATH)
    cache = _cache_path(output_dir)
    cache_key = _sha256({
        "runner_version": "6",
        "season_keys": sorted(season_keys),
        "require_venue": require_venue,
        "forecast_lead_hours": forecast_lead_hours,
        "max_targets": max_targets,
    })
    predictions: list[dict[str, Any]] = []
    baseline_results: list[dict[str, Any]] = []
    excluded: Counter = Counter()
    if not refresh and cache.exists():
        payload = json.loads(cache.read_text(encoding="utf-8"))
        if payload.get("cache_key") == cache_key:
            predictions = payload["predictions"]
            baseline_results = payload["baseline_results"]
            excluded = Counter(payload["excluded"])
        else:
            cache.unlink()

    if not predictions:
        import psycopg  # lazy: the module must import without a DB driver installed

        conn = psycopg.connect(database_url)
        try:
            rows, source_key_map = _load_rows(conn, season_keys)
            stats_by_fixture = _stats_by_fixture(conn, season_keys)
        finally:
            conn.close()
        if max_targets:
            rows = sorted(rows, key=lambda r: (r["kickoff_utc"], r["fixture_id"]))[:max_targets]

        for row in rows:
            row["_source_key"] = source_key_map.get(row["source_id"]) or "openfooty-db"
            row["_source_url"] = row["source_url"]
            row["_record_hash"] = row["record_hash"]
            row["_observed_at"] = row["observed_at"]

        predictions, excluded, baseline_results = _build_predictions(
            rows,
            stats_by_fixture,
            weights,
            forecast_lead_hours=forecast_lead_hours,
            require_venue=require_venue,
        )
        predictions.sort(key=lambda row: row["kickoff_utc"])
        if predictions:
            Path(output_dir).mkdir(parents=True, exist_ok=True)
            cache.write_text(
                json.dumps(
                    {
                        "cache_key": cache_key,
                        "predictions": predictions,
                        "baseline_results": baseline_results,
                        "excluded": dict(excluded),
                    },
                    indent=2,
                    sort_keys=True,
                )
                + "\n",
                encoding="utf-8",
            )
    if not predictions:
        return {"status": "blocked", "reason": "no scorable fixtures", "excluded": dict(excluded)}

    # Chronological train/eval split within the single available season: the
    # early-season results become the Laplace-smoothed class-frequency baseline
    # and the model is evaluated only on fixtures from the cut forward.
    if evaluation_cut_utc:
        cut = _parse_utc(evaluation_cut_utc)
    else:
        median_index = len(predictions) // 2
        cut = _parse_utc(predictions[median_index]["kickoff_utc"])
    baseline_results = [
        row
        for row in baseline_results
        if _parse_utc(row["kickoff_utc"]) < cut
        and _parse_utc(row["result_observed_at_utc"]) < cut
    ]
    predictions = [row for row in predictions if _parse_utc(row["kickoff_utc"]) >= cut]
    if not predictions:
        return {"status": "blocked", "reason": "no scorable fixtures after evaluation cut", "excluded": dict(excluded)}
    if not baseline_results:
        return {"status": "blocked", "reason": "no baseline results before evaluation cut", "excluded": dict(excluded)}

    evaluation_start = _stamp(cut)
    evaluation_end_dt = _parse_utc(predictions[-1]["kickoff_utc"]) + timedelta(days=1)
    report = build_evaluation_report(
        predictions,
        baseline_results,
        evaluation_start_utc=evaluation_start,
        evaluation_end_utc=_stamp(evaluation_end_dt),
        evaluation_as_of_utc=_stamp(datetime.now(timezone.utc) + timedelta(minutes=1)),
        calibration_bins=10,
    )
    report["backtest_version"] = BACKTEST_VERSION
    report["prediction_architecture"] = predictions[0]["prediction_architecture"]
    report["basis_percent"] = predictions[0]["prediction_basis_percent"]
    report["excluded_counts"] = dict(sorted(excluded.items()))
    report["fixture_count"] = len(predictions)
    write_evaluation_report(report, output_dir)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-url", default=None)
    parser.add_argument("--output-dir", default="diagnostics/phase_b", type=Path)
    parser.add_argument("--require-venue", action="store_true", default=True)
    parser.add_argument("--no-venue", dest="require_venue", action="store_false")
    parser.add_argument("--lead-hours", type=int, default=24)
    parser.add_argument("--max-targets", type=int, default=None)
    parser.add_argument("--evaluation-cut", default=None, help="ISO-8601 kickoff cut: earlier results form baseline, model evaluated from this time")
    parser.add_argument("--refresh", action="store_true", help="Force recomputation instead of loading the cached predictions artifact")
    parser.add_argument("--include-uefa-oot", action="store_true")
    args = parser.parse_args()

    url = args.database_url
    if not url:
        import os
        url = os.environ.get("OPENFOOTY_CANONICAL_DATABASE_URL") or ""
    if not url:
        canonical = Path("/workspace/work/.url_operational")
        if canonical.exists():
            url = canonical.read_text().strip()

    season_keys = list(CORE_SEASONS)
    if args.include_uefa_oot:
        season_keys.append("2024-25")

    report = run_backtest(
        database_url=url,
        output_dir=args.output_dir,
        season_keys=tuple(season_keys),
        require_venue=args.require_venue,
        forecast_lead_hours=args.lead_hours,
        max_targets=args.max_targets,
        evaluation_cut_utc=args.evaluation_cut,
        refresh=args.refresh,
    )
    if report.get("status") == "blocked":
        print(json.dumps(report, indent=2, sort_keys=True))
        return 2
    metrics = report["metrics"]
    print(json.dumps({
        "status": "ok",
        "prediction_count": metrics["sample_size"],
        "accuracy": metrics["accuracy"],
        "brier_score": metrics["brier_score"],
        "log_loss": metrics["log_loss"],
        "expected_calibration_error": metrics["calibration"]["expected_calibration_error"],
        "baseline_brier": (metrics.get("baseline") or {}).get("brier_score"),
        "brier_skill_score": (metrics.get("baseline") or {}).get("brier_skill_score"),
        "excluded": report["excluded_counts"],
    }, indent=2, sort_keys=True))
    print()
    print(_summary_table(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())