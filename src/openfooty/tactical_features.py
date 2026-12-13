"""Leakage-safe tactical profiles from distinct 11footy measurement layers."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from collections import Counter, defaultdict
from collections.abc import Mapping
from typing import Any

from openfooty.temporal_features import (
    HISTORY_WINDOW,
    LATEST_FIVE_WEIGHT,
    PRECEDING_FIVE_WEIGHT,
    _normalise_history_row,
    build_pre_match_team_features,
)
from openfooty.elevenfooty_archive import ASSET_URL, EXPECTED_SHA256, EXPECTED_SIZE, SOURCE_ID


FEATURE_VERSION = "11footy-tactical-profiles-v1"
CURRENT_SEASON_LAST_PLAYED_KICKOFF_UTC = "2026-11-08T16:30:00Z"
STAT_LAYER_USED = "feed"
EVENT_LAYER_USED = "play_by_play"
SHOT_LAYER_USED = "tracked"


def _row_hash(row: Mapping[str, Any]) -> str:
    encoded = json.dumps(
        dict(row), sort_keys=True, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _aggregate_hash(rows: list[Mapping[str, Any]]) -> str | None:
    if not rows:
        return None
    digests = sorted(_row_hash(row) for row in rows)
    return hashlib.sha256("|".join(digests).encode("ascii")).hexdigest()


def _number(row: Mapping[str, Any] | None, field: str) -> float | None:
    if row is None:
        return None
    raw = row.get(field)
    if raw is None or str(raw).strip() == "":
        return None
    try:
        value = float(raw)
    except (TypeError, ValueError) as error:
        raise ValueError(f"Invalid numeric value for {field}: {raw!r}") from error
    if value < 0:
        raise ValueError(f"Negative numeric value for {field}: {raw!r}")
    return value


def _ratio(numerator: float | None, denominator: float | None) -> float | None:
    if numerator is None or denominator is None or denominator <= 0:
        return None
    return numerator / denominator


def _weighted(values: list[float | None]) -> tuple[float | None, int]:
    valid = sum(value is not None for value in values)
    if len(values) != HISTORY_WINDOW or valid != HISTORY_WINDOW:
        return None, valid
    latest = sum(value for value in values[:5] if value is not None) / 5
    preceding = sum(value for value in values[5:10] if value is not None) / 5
    return round(
        LATEST_FIVE_WEIGHT * latest + PRECEDING_FIVE_WEIGHT * preceding, 6
    ), valid


def _validate_layer_rows(
    rows: list[dict[str, Any]],
    *,
    table: str,
    key_fields: tuple[str, ...],
    allowed_layers: set[str],
) -> None:
    seen = set()
    for row in rows:
        layer = str(row.get("layer") or "").strip().casefold()
        if layer not in allowed_layers:
            raise ValueError(f"{table} contains unknown layer {layer!r}")
        key = tuple(str(row.get(field) or "").strip() for field in key_fields)
        if any(not value for value in key):
            raise ValueError(f"{table} row is missing identity fields {key_fields}")
        if key in seen:
            raise ValueError(f"{table} contains duplicate key {key}")
        seen.add(key)


def _prepare_tables(
    team_statistics: list[dict[str, Any]],
    shots: list[dict[str, Any]],
    events: list[dict[str, Any]],
    team_sheets: list[dict[str, Any]],
) -> dict[str, Any]:
    _validate_layer_rows(
        team_statistics,
        table="match_team_statistics",
        key_fields=("match_id", "team_id", "layer"),
        allowed_layers={"feed", "report"},
    )
    _validate_layer_rows(
        shots,
        table="shots",
        key_fields=("match_id", "shot_id", "layer"),
        allowed_layers={"tracked", "commentary"},
    )
    _validate_layer_rows(
        events,
        table="match_events",
        key_fields=("match_id", "event_id", "layer"),
        allowed_layers={"play_by_play", "summary"},
    )

    sheets_by_key = {}
    for row in team_sheets:
        key = (str(row.get("match_id") or "").strip(), str(row.get("team_id") or "").strip())
        if not all(key):
            raise ValueError("match_team_sheets row is missing match_id/team_id")
        if key in sheets_by_key:
            raise ValueError(f"match_team_sheets contains duplicate key {key}")
        sheets_by_key[key] = row

    stats_by_key = {
        (str(row["match_id"]), str(row["team_id"])): row
        for row in team_statistics if str(row["layer"]).casefold() == STAT_LAYER_USED
    }
    tracked_by_key: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in shots:
        if str(row["layer"]).casefold() == SHOT_LAYER_USED:
            tracked_by_key[(str(row["match_id"]), str(row["team_id"]))].append(row)
    events_by_key: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in events:
        if str(row["layer"]).casefold() == EVENT_LAYER_USED:
            team_id = str(row.get("team_id") or "").strip()
            if team_id:
                events_by_key[(str(row["match_id"]), team_id)].append(row)

    event_match_ids = {
        str(row["match_id"]) for row in events
        if str(row["layer"]).casefold() == EVENT_LAYER_USED
    }
    return {
        "stats_by_key": stats_by_key,
        "tracked_by_key": tracked_by_key,
        "events_by_key": events_by_key,
        "event_match_ids": event_match_ids,
        "sheets_by_key": sheets_by_key,
        "report_row_count": sum(
            str(row["layer"]).casefold() == "report" for row in team_statistics
        ),
        "summary_row_count": sum(
            str(row["layer"]).casefold() == "summary" for row in events
        ),
        "commentary_row_count": sum(
            str(row["layer"]).casefold() == "commentary" for row in shots
        ),
    }


def _shot_metrics(
    rows: list[dict[str, Any]],
    feed_shots: float | None,
) -> tuple[dict[str, float | None], dict[str, Any]]:
    count = len(rows)
    if count == 0 and feed_shots not in (None, 0):
        return {
            "tracked_shots": 0.0,
            "tracked_xg": None,
            "xg_per_tracked_shot": None,
            "mean_shot_distance_m": None,
            "penalty_area_shot_share": None,
            "six_yard_box_shot_share": None,
            "outside_box_shot_share": None,
            "open_play_shot_share": None,
            "set_piece_shot_share": None,
            "corner_shot_share": None,
            "direct_free_kick_shot_share": None,
            "penalty_shot_share": None,
        }, {
            "tracked_shot_rows": 0,
            "xg_rows_complete": False,
            "feed_shot_count": feed_shots,
            "tracked_vs_feed_shot_count_match": False,
            "layer": SHOT_LAYER_USED,
            "row_hash": None,
        }
    if count == 0 and feed_shots == 0:
        return {
            "tracked_shots": 0.0,
            "tracked_xg": 0.0,
            "xg_per_tracked_shot": None,
            "mean_shot_distance_m": None,
            "penalty_area_shot_share": None,
            "six_yard_box_shot_share": None,
            "outside_box_shot_share": None,
            "open_play_shot_share": None,
            "set_piece_shot_share": None,
            "corner_shot_share": None,
            "direct_free_kick_shot_share": None,
            "penalty_shot_share": None,
        }, {
            "tracked_shot_rows": 0,
            "xg_rows_complete": True,
            "feed_shot_count": feed_shots,
            "tracked_vs_feed_shot_count_match": True,
            "layer": SHOT_LAYER_USED,
            "row_hash": None,
        }
    if count == 0 and feed_shots is None:
        return {
            "tracked_shots": 0.0,
            "tracked_xg": None,
            "xg_per_tracked_shot": None,
            "mean_shot_distance_m": None,
            "penalty_area_shot_share": None,
            "six_yard_box_shot_share": None,
            "outside_box_shot_share": None,
            "open_play_shot_share": None,
            "set_piece_shot_share": None,
            "corner_shot_share": None,
            "direct_free_kick_shot_share": None,
            "penalty_shot_share": None,
        }, {
            "tracked_shot_rows": 0,
            "xg_rows_complete": False,
            "feed_shot_count": None,
            "tracked_vs_feed_shot_count_match": None,
            "layer": SHOT_LAYER_USED,
            "row_hash": None,
        }

    xg_values = [_number(row, "xg") for row in rows]
    for value in xg_values:
        if value is not None and value > 1:
            raise ValueError(f"Tracked shot xG outside [0, 1]: {value}")
    xg_complete = all(value is not None for value in xg_values)
    xg_total = round(sum(value for value in xg_values if value is not None), 6) if xg_complete else None
    distances = [_number(row, "distance_m") for row in rows]
    distance_values = [value for value in distances if value is not None]
    distance_mean = (
        round(sum(distance_values) / len(distance_values), 6)
        if rows and len(distance_values) == len(rows) else None
    )

    def share(field: str, values: set[str]) -> float | None:
        if not rows:
            return None
        return round(
            sum(str(row.get(field) or "").strip().casefold() in values for row in rows) / count,
            6,
        )

    metrics = {
        "tracked_shots": float(count),
        "tracked_xg": xg_total,
        "xg_per_tracked_shot": round(xg_total / count, 6)
        if xg_total is not None and count else None,
        "mean_shot_distance_m": distance_mean,
        "penalty_area_shot_share": share("zone", {"penalty_area"}),
        "six_yard_box_shot_share": share("zone", {"six_yard_box"}),
        "outside_box_shot_share": share("zone", {"outside_box"}),
        "open_play_shot_share": share("situation", {"open_play"}),
        "set_piece_shot_share": share("situation", {"set_piece"}),
        "corner_shot_share": share("situation", {"corner"}),
        "direct_free_kick_shot_share": share("situation", {"direct_free_kick"}),
        "penalty_shot_share": share("situation", {"penalty"}),
    }
    return metrics, {
        "tracked_shot_rows": count,
        "xg_rows_complete": xg_complete,
        "feed_shot_count": feed_shots,
        "tracked_vs_feed_shot_count_match": feed_shots == count if feed_shots is not None else None,
        "layer": SHOT_LAYER_USED,
        "row_hash": _aggregate_hash(rows),
    }


def _event_metrics(
    rows: list[dict[str, Any]],
    *,
    match_has_play_by_play: bool,
) -> tuple[dict[str, float | None], dict[str, Any]]:
    fields = {
        "event_fouls": "foul",
        "event_corners": "corner",
        "event_offsides": "offside",
        "event_yellow_cards": "yellow_card",
        "event_red_cards": "red_card",
        "event_substitutions": "substitution",
        "event_goals": "goal",
        "event_shot_blocked": "shot_blocked",
        "event_shot_on_target": "shot_on_target",
        "event_shot_off_target": "shot_off_target",
        "event_shot_woodwork": "shot_woodwork",
    }
    if not match_has_play_by_play:
        return {name: None for name in fields}, {
            "coverage": False,
            "event_rows": 0,
            "layer": EVENT_LAYER_USED,
            "row_hash": None,
        }
    counts = Counter(str(row.get("kind") or "").strip().casefold() for row in rows)
    return {name: float(counts[kind]) for name, kind in fields.items()}, {
        "coverage": True,
        "event_rows": len(rows),
        "layer": EVENT_LAYER_USED,
        "row_hash": _aggregate_hash(rows),
    }


def _match_team_metrics(
    match: dict[str, Any],
    team_id: str,
    tables: dict[str, Any],
) -> dict[str, Any]:
    match_id = str(match["match_id"])
    key = (match_id, team_id)
    stats = tables["stats_by_key"].get(key)
    raw_stats = {
        field: _number(stats, field)
        for field in (
            "shots", "shots_on_target", "shots_blocked", "corners", "fouls",
            "offsides", "yellow_cards", "red_cards", "possession_percent",
            "passes", "accurate_passes", "crosses", "accurate_crosses",
            "long_balls", "accurate_long_balls", "tackles", "effective_tackles",
            "interceptions", "clearances", "effective_clearances", "saves",
            "penalties_taken", "penalties_scored",
        )
    }
    possession = raw_stats["possession_percent"]
    if possession is not None and possession > 100:
        raise ValueError(f"Possession outside [0, 100] for match {match_id}, team {team_id}")
    denominator_fields = {
        "shots_on_target": "shots",
        "accurate_passes": "passes",
        "accurate_crosses": "crosses",
        "accurate_long_balls": "long_balls",
        "effective_tackles": "tackles",
        "effective_clearances": "clearances",
    }
    for field, denominator_field in denominator_fields.items():
        numerator = raw_stats[field]
        denominator = raw_stats[denominator_field]
        # A missing denominator is unknown, not zero. Preserve missingness and
        # leave the derived ratio unavailable rather than rejecting the row.
        if numerator is not None and denominator is not None and numerator > denominator:
            raise ValueError(f"{field} exceeds its total for match {match_id}, team {team_id}")

    defensive_actions = None
    action_fields = [
        raw_stats["tackles"], raw_stats["interceptions"],
        raw_stats["clearances"], raw_stats["shots_blocked"],
    ]
    if all(value is not None for value in action_fields):
        defensive_actions = sum(action_fields)
    opponent_possession = 100 - possession if possession is not None else None
    event_rows = tables["events_by_key"].get(key, [])
    event_metrics, event_meta = _event_metrics(
        event_rows, match_has_play_by_play=match_id in tables["event_match_ids"]
    )
    shot_rows = tables["tracked_by_key"].get(key, [])
    shot_metrics, shot_meta = _shot_metrics(shot_rows, raw_stats["shots"])
    sheet = tables["sheets_by_key"].get(key)

    metrics: dict[str, float | None] = {
        **raw_stats,
        "pass_accuracy_percent": (
            round(_ratio(raw_stats["accurate_passes"], raw_stats["passes"]) * 100, 6)
            if _ratio(raw_stats["accurate_passes"], raw_stats["passes"]) is not None else None
        ),
        "cross_accuracy_percent": (
            round(_ratio(raw_stats["accurate_crosses"], raw_stats["crosses"]) * 100, 6)
            if _ratio(raw_stats["accurate_crosses"], raw_stats["crosses"]) is not None else None
        ),
        "long_ball_accuracy_percent": (
            round(_ratio(raw_stats["accurate_long_balls"], raw_stats["long_balls"]) * 100, 6)
            if _ratio(raw_stats["accurate_long_balls"], raw_stats["long_balls"]) is not None else None
        ),
        "crosses_per_100_passes": (
            round(_ratio(raw_stats["crosses"], raw_stats["passes"]) * 100, 6)
            if _ratio(raw_stats["crosses"], raw_stats["passes"]) is not None else None
        ),
        "long_balls_per_100_passes": (
            round(_ratio(raw_stats["long_balls"], raw_stats["passes"]) * 100, 6)
            if _ratio(raw_stats["long_balls"], raw_stats["passes"]) is not None else None
        ),
        "effective_tackle_rate_percent": (
            round(_ratio(raw_stats["effective_tackles"], raw_stats["tackles"]) * 100, 6)
            if _ratio(raw_stats["effective_tackles"], raw_stats["tackles"]) is not None else None
        ),
        "effective_clearance_rate_percent": (
            round(_ratio(raw_stats["effective_clearances"], raw_stats["clearances"]) * 100, 6)
            if _ratio(raw_stats["effective_clearances"], raw_stats["clearances"]) is not None else None
        ),
        "defensive_actions": float(defensive_actions) if defensive_actions is not None else None,
        "defensive_actions_per_100_opponent_possession": (
            round(_ratio(float(defensive_actions), opponent_possession) * 100, 6)
            if defensive_actions is not None
            and _ratio(float(defensive_actions), opponent_possession) is not None else None
        ),
        **shot_metrics,
        **event_metrics,
    }
    formation = str(sheet.get("formation") or "").strip() if sheet else ""
    if formation and not all(part.isdigit() for part in formation.split("-")):
        raise ValueError(f"Invalid formation {formation!r} for match {match_id}, team {team_id}")

    return {
        "match_id": match_id,
        "team_id": team_id,
        "season_id": match["season_id"],
        "competition_id": match["competition_id"],
        "kickoff_utc": match["kickoff_utc_text"],
        "metrics": metrics,
        "formation": formation or None,
        "coverage": {
            "team_statistics_feed": stats is not None,
            "tracked_shots": shot_meta,
            "play_by_play_events": event_meta,
            "team_sheet": sheet is not None,
        },
        "provenance": {
            "match_source_id": match["source_id"],
            "match_source_record_id": match["source_record_id"],
            "match_record_hash": match["record_hash"],
            "match_source_url": match["source_url"],
            "match_retrieved_at_utc": match["retrieved_at_utc"],
            "team_statistics_layer": STAT_LAYER_USED if stats is not None else None,
            "team_statistics_row_hash": _row_hash(stats) if stats is not None else None,
            "shot_layer": shot_meta["layer"],
            "shot_rows_hash": shot_meta["row_hash"],
            "event_layer": event_meta["layer"],
            "event_rows_hash": event_meta["row_hash"],
            "team_sheet_row_hash": _row_hash(sheet) if sheet is not None else None,
        },
    }


def _aggregate_team(
    team_id: str,
    role: str,
    team_history: dict[str, Any],
    matches_by_id: dict[str, dict[str, Any]],
    tables: dict[str, Any],
) -> dict[str, Any]:
    history_ids = team_history["history"]["history_match_ids"]
    match_rows = [matches_by_id[match_id] for match_id in history_ids]
    match_metrics = [
        _match_team_metrics(match, team_id, tables) for match in match_rows
    ]
    metric_names = sorted({
        name for row in match_metrics for name in row["metrics"]
    })
    weighted = {}
    coverage = {}
    for name in metric_names:
        values = [row["metrics"].get(name) for row in match_metrics]
        value, valid = _weighted(values)
        weighted[name] = value
        coverage[name] = {
            "available_values": valid,
            "required_values": HISTORY_WINDOW,
            "complete": len(match_metrics) == HISTORY_WINDOW and valid == HISTORY_WINDOW,
        }

    formations = [row["formation"] for row in match_metrics]
    formation_counts = Counter(value for value in formations if value)
    formation_weighted_counts = {}
    if len(formations) == HISTORY_WINDOW and all(formations):
        for formation in sorted(set(formations)):
            latest_count = formations[:5].count(formation) / 5
            preceding_count = formations[5:10].count(formation) / 5
            formation_weighted_counts[formation] = round(
                LATEST_FIVE_WEIGHT * latest_count
                + PRECEDING_FIVE_WEIGHT * preceding_count,
                6,
            )

    missing_layers = {
        "team_statistics_feed": sum(not row["coverage"]["team_statistics_feed"] for row in match_metrics),
        "play_by_play_events": sum(not row["coverage"]["play_by_play_events"]["coverage"] for row in match_metrics),
        "team_sheets": sum(not row["coverage"]["team_sheet"] for row in match_metrics),
        "tracked_shots_missing_when_feed_positive": sum(
            row["coverage"]["tracked_shots"]["tracked_shot_rows"] == 0
            and row["coverage"]["tracked_shots"]["feed_shot_count"] not in (None, 0)
            for row in match_metrics
        ),
    }
    return {
        "team_id": team_id,
        "target_role": role,
        "history_match_ids": history_ids,
        "history_match_count": len(history_ids),
        "history_complete": len(history_ids) == HISTORY_WINDOW,
        "latest_five_weight": LATEST_FIVE_WEIGHT,
        "preceding_five_weight": PRECEDING_FIVE_WEIGHT,
        "playing_style": {
            name: weighted.get(name) for name in (
                "possession_percent", "passes", "pass_accuracy_percent",
                "crosses_per_100_passes", "cross_accuracy_percent",
                "long_balls_per_100_passes", "long_ball_accuracy_percent",
            )
        },
        "defensive_structure": {
            name: weighted.get(name) for name in (
                "tackles", "effective_tackle_rate_percent", "interceptions",
                "clearances", "effective_clearance_rate_percent", "shots_blocked",
                "saves", "fouls", "defensive_actions",
                "defensive_actions_per_100_opponent_possession",
            )
        },
        "attacking_approach": {
            name: weighted.get(name) for name in (
                "shots", "shots_on_target", "tracked_xg", "xg_per_tracked_shot",
                "mean_shot_distance_m", "penalty_area_shot_share",
                "six_yard_box_shot_share", "outside_box_shot_share",
                "open_play_shot_share", "set_piece_shot_share",
                "corner_shot_share", "direct_free_kick_shot_share",
                "penalty_shot_share", "crosses", "corners",
            )
        },
        "event_context": {
            name: weighted.get(name) for name in (
                "event_fouls", "event_corners", "event_offsides",
                "event_yellow_cards", "event_red_cards", "event_substitutions",
                "event_goals", "event_shot_blocked", "event_shot_on_target",
                "event_shot_off_target", "event_shot_woodwork",
            )
        },
        "formation_profile": {
            "formation_counts": dict(sorted(formation_counts.items())),
            "weighted_formation_shares": formation_weighted_counts,
            "history": formations,
            "coverage_complete": len(formations) == HISTORY_WINDOW and all(formations),
        },
        "feature_coverage": coverage,
        "missing_layer_counts": missing_layers,
        "match_level_features": match_metrics,
        "quality_flags": sorted({
            flag
            for row in match_metrics
            for flag in (
                ["MISSING_TEAM_STATISTICS_FEED"]
                if not row["coverage"]["team_statistics_feed"] else []
            ) + (
                ["MISSING_PLAY_BY_PLAY_LAYER"]
                if not row["coverage"]["play_by_play_events"]["coverage"] else []
            ) + (
                ["MISSING_TEAM_SHEET"]
                if not row["coverage"]["team_sheet"] else []
            ) + (
                ["TRACKED_SHOT_COUNT_DIFFERS_FROM_FEED"]
                if row["coverage"]["tracked_shots"]["tracked_vs_feed_shot_count_match"] is False else []
            )
        }),
    }


def _matchup_contrasts(home: dict[str, Any], away: dict[str, Any]) -> dict[str, Any]:
    groups = ("playing_style", "defensive_structure", "attacking_approach")
    contrasts = {}
    for group in groups:
        contrasts[group] = {}
        for metric, home_value in home[group].items():
            away_value = away[group].get(metric)
            contrasts[group][metric] = (
                round(home_value - away_value, 6)
                if home_value is not None and away_value is not None else None
            )
    return {
        "home_minus_away": contrasts,
        "interaction_context": {
            "home_attack_vs_away_defence": {
                "home_tracked_xg_per_match": home["attacking_approach"]["tracked_xg"],
                "home_shots_per_match": home["attacking_approach"]["shots"],
                "away_defensive_actions_per_100_opponent_possession":
                    away["defensive_structure"]["defensive_actions_per_100_opponent_possession"],
                "away_clearances_per_match": away["defensive_structure"]["clearances"],
                "away_shots_blocked_per_match": away["defensive_structure"]["shots_blocked"],
            },
            "away_attack_vs_home_defence": {
                "away_tracked_xg_per_match": away["attacking_approach"]["tracked_xg"],
                "away_shots_per_match": away["attacking_approach"]["shots"],
                "home_defensive_actions_per_100_opponent_possession":
                    home["defensive_structure"]["defensive_actions_per_100_opponent_possession"],
                "home_clearances_per_match": home["defensive_structure"]["clearances"],
                "home_shots_blocked_per_match": home["defensive_structure"]["shots_blocked"],
            },
        },
        "compatibility_score": None,
        "compatibility_status": "NOT_CALCULATED_PENDING_VALIDATION_AND_CALIBRATION",
    }


def build_tactical_features(
    history_matches: list[dict[str, Any]],
    team_statistics: list[dict[str, Any]],
    shots: list[dict[str, Any]],
    events: list[dict[str, Any]],
    team_sheets: list[dict[str, Any]],
    target_fixtures: list[dict[str, Any]],
    *,
    current_season_id: str,
    previous_season_id: str,
    archive_sha256: str,
    same_competition_only: bool = True,
) -> list[dict[str, Any]]:
    """Build tactical profiles from pre-target history and distinct source layers."""
    digest = str(archive_sha256).casefold()
    if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        raise ValueError("A verified 64-character hexadecimal archive SHA-256 is required")
    tables = _prepare_tables(team_statistics, shots, events, team_sheets)
    base_features = build_pre_match_team_features(
        history_matches,
        target_fixtures,
        current_season_id=current_season_id,
        previous_season_id=previous_season_id,
        same_competition_only=same_competition_only,
    )
    active_seasons = {str(current_season_id), str(previous_season_id)}
    normalized_matches = [
        _normalise_history_row(row, active_seasons) for row in history_matches
    ]
    matches_by_id = {row["match_id"]: row for row in normalized_matches}
    outputs = []
    for base in base_features:
        home = _aggregate_team(
            base["target_fixture"]["home_team_id"],
            "home",
            base["home_team"],
            matches_by_id,
            tables,
        )
        away = _aggregate_team(
            base["target_fixture"]["away_team_id"],
            "away",
            base["away_team"],
            matches_by_id,
            tables,
        )
        outputs.append({
            "feature_version": FEATURE_VERSION,
            "source": {
                "source_id": "11footy",
                "archive_sha256": digest,
                "team_statistics_layer_used": STAT_LAYER_USED,
                "event_layer_used": EVENT_LAYER_USED,
                "shot_layer_used": SHOT_LAYER_USED,
                "report_rows_preserved_not_merged": tables["report_row_count"],
                "summary_rows_preserved_not_merged": tables["summary_row_count"],
                "commentary_rows_preserved_not_merged": tables["commentary_row_count"],
            },
            "target_fixture": base["target_fixture"],
            "history_policy": base["history_policy"],
            "as_of_kickoff_utc": base["as_of_kickoff_utc"],
            "home_team": home,
            "away_team": away,
            "tactical_matchup": _matchup_contrasts(home, away),
            "readiness": {
                "prediction_ready": False,
                "reason": "Feature engineering output only; caller must verify target identity, source freshness and feature completeness.",
                "current_season_data_last_played_kickoff_utc": CURRENT_SEASON_LAST_PLAYED_KICKOFF_UTC,
            },
        })
    return outputs

def _read_csv_member(archive: zipfile.ZipFile, basename: str) -> list[dict[str, str]]:
    member = next(
        (
            name for name in archive.namelist()
            if name.rsplit("/", 1)[-1].casefold() == basename.casefold()
        ),
        None,
    )
    if member is None:
        raise ValueError(f"Required 11footy table is missing: {basename}")
    with archive.open(member) as binary:
        reader = csv.DictReader(
            io.TextIOWrapper(binary, encoding="utf-8-sig", newline="")
        )
        if not reader.fieldnames:
            raise ValueError(f"11footy table has no header: {basename}")
        return [dict(row) for row in reader]


def load_11footy_tactical_inputs(
    archive_path: str | Path,
    *,
    retrieved_at_utc: str,
    current_season_id: str,
    previous_season_id: str,
    expected_sha256: str = EXPECTED_SHA256,
    expected_size: int = EXPECTED_SIZE,
) -> dict[str, Any]:
    """Verify and load only the match-related tables needed for tactical features."""
    source_path = Path(archive_path)
    payload = source_path.read_bytes()
    digest = hashlib.sha256(payload).hexdigest()
    if len(payload) != expected_size:
        raise ValueError(f"11footy archive size mismatch: {len(payload)} != {expected_size}")
    if digest != expected_sha256:
        raise ValueError(f"11footy archive SHA-256 mismatch: {digest} != {expected_sha256}")
    retrieved = datetime.fromisoformat(str(retrieved_at_utc).replace("Z", "+00:00"))
    if retrieved.tzinfo is None or retrieved.utcoffset() is None:
        raise ValueError("retrieved_at_utc must be timezone-aware")
    if retrieved.utcoffset().total_seconds() != 0:
        raise ValueError("retrieved_at_utc must be UTC")
    retrieved_text = retrieved.astimezone(timezone.utc).isoformat(
        timespec="seconds"
    ).replace("+00:00", "Z")

    current_season_id = str(current_season_id).strip()
    previous_season_id = str(previous_season_id).strip()
    if not current_season_id or not previous_season_id or current_season_id == previous_season_id:
        raise ValueError("Distinct current and previous season IDs are required")

    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        bad_member = archive.testzip()
        if bad_member is not None:
            raise ValueError(f"11footy ZIP CRC failed for {bad_member}")
        seasons = _read_csv_member(archive, "seasons.csv")
        competitions = _read_csv_member(archive, "competitions.csv")
        matches = _read_csv_member(archive, "matches.csv")
        team_statistics = _read_csv_member(archive, "match_team_statistics.csv")
        shots = _read_csv_member(archive, "shots.csv")
        events = _read_csv_member(archive, "match_events.csv")
        team_sheets = _read_csv_member(archive, "match_team_sheets.csv")

    season_ids = {str(row.get("season_id") or "").strip() for row in seasons}
    if current_season_id not in season_ids or previous_season_id not in season_ids:
        raise ValueError("Requested current/previous season IDs are absent from 11footy catalogue")
    competition_by_code = {
        str(row.get("code") or "").strip(): str(row.get("competition_id") or "").strip()
        for row in competitions
    }
    if any(not key or not value for key, value in competition_by_code.items()):
        raise ValueError("11footy competition catalogue contains incomplete IDs")

    history_matches = []
    active_match_ids = set()
    for row in matches:
        match_id = str(row.get("match_id") or "").strip()
        season_id = str(row.get("season_id") or "").strip()
        competition_code = str(row.get("competition_code") or "").strip()
        if not match_id or not season_id or competition_code not in competition_by_code:
            raise ValueError("11footy matches table contains incomplete match identity")
        history_matches.append({
            "match_id": match_id,
            "source_id": SOURCE_ID,
            "source_record_id": match_id,
            "record_hash": _row_hash(row),
            "source_url": ASSET_URL,
            "retrieved_at_utc": retrieved_text,
            "season_id": season_id,
            "competition_id": competition_by_code[competition_code],
            "home_team_id": str(row.get("home_team_id") or "").strip(),
            "away_team_id": str(row.get("away_team_id") or "").strip(),
            "kickoff_utc": str(row.get("kickoff_utc") or "").strip(),
            "status": str(row.get("status") or "").strip().casefold(),
            "home_goals": row.get("home_goals"),
            "away_goals": row.get("away_goals"),
        })
        if season_id in {current_season_id, previous_season_id}:
            active_match_ids.add(match_id)

    def scoped(rows: list[dict[str, str]]) -> list[dict[str, str]]:
        return [
            row for row in rows
            if str(row.get("match_id") or "").strip() in active_match_ids
        ]

    return {
        "source_id": SOURCE_ID,
        "archive_sha256": digest,
        "archive_size_bytes": len(payload),
        "retrieved_at_utc": retrieved_text,
        "current_season_id": current_season_id,
        "previous_season_id": previous_season_id,
        "history_matches": history_matches,
        "team_statistics": scoped(team_statistics),
        "shots": scoped(shots),
        "events": scoped(events),
        "team_sheets": scoped(team_sheets),
        "scope_counts": {
            "all_match_rows": len(matches),
            "active_season_match_rows": len(active_match_ids),
            "older_season_match_rows_excluded": len(matches) - len(active_match_ids),
            "team_statistics_rows": len(scoped(team_statistics)),
            "shot_rows": len(scoped(shots)),
            "event_rows": len(scoped(events)),
            "team_sheet_rows": len(scoped(team_sheets)),
        },
    }


def build_tactical_features_from_archive(
    archive_path: str | Path,
    target_fixtures: list[dict[str, Any]],
    *,
    retrieved_at_utc: str,
    current_season_id: str,
    previous_season_id: str,
    expected_sha256: str = EXPECTED_SHA256,
    expected_size: int = EXPECTED_SIZE,
    same_competition_only: bool = True,
) -> dict[str, Any]:
    """Verify the retained release, then build tactical features for supplied targets."""
    inputs = load_11footy_tactical_inputs(
        archive_path,
        retrieved_at_utc=retrieved_at_utc,
        current_season_id=current_season_id,
        previous_season_id=previous_season_id,
        expected_sha256=expected_sha256,
        expected_size=expected_size,
    )
    features = build_tactical_features(
        inputs["history_matches"],
        inputs["team_statistics"],
        inputs["shots"],
        inputs["events"],
        inputs["team_sheets"],
        target_fixtures,
        current_season_id=current_season_id,
        previous_season_id=previous_season_id,
        archive_sha256=inputs["archive_sha256"],
        same_competition_only=same_competition_only,
    )
    return {
        "source_scope": inputs["scope_counts"],
        "archive_sha256": inputs["archive_sha256"],
        "retrieved_at_utc": inputs["retrieved_at_utc"],
        "features": features,
    }

