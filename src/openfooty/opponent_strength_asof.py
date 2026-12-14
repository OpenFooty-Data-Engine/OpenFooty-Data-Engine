"""As-of opponent-strength adapter over retained snapshot rows.

This module turns retained ``fixtures.csv`` and ``results.csv`` rows into the
per-match opponent strengths the v3 prediction response needs. It reuses the
leakage-safe strength-of-schedule module and never invents a rating: a match
whose opponent cannot be rated carries ``None`` and an explicit reason.

Provenance gates mirror ``team_history_profiles._history_provenance`` so a
single malformed row can never fail the whole response.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

from openfooty.strength_of_schedule import (
    build_strength_of_schedule_features,
)
from openfooty.team_history_profiles import _history_provenance

ADAPTER_VERSION = "opponent-strength-asof-adapter-v1"
STRENGTH_SCALE = "points_rate_x100"
DEFAULT_MINIMUM_MATCHES = 6


def _fixture_kickoff_utc(fixture: dict[str, Any]) -> str | None:
    date = (fixture.get("kickoff_date") or "").strip()
    local = (fixture.get("kickoff_time_local") or "").strip()
    zone = (fixture.get("kickoff_timezone") or "").strip()
    if not date or not local or not zone:
        return None
    try:
        local_dt = datetime.fromisoformat(f"{date}T{local}")
        return (
            local_dt.replace(tzinfo=ZoneInfo(zone))
            .astimezone(timezone.utc)
            .isoformat(timespec="seconds")
            .replace("+00:00", "Z")
        )
    except (ValueError, KeyError):
        return None


def _history_rows(
    fixtures: list[dict[str, str]],
    results: list[dict[str, str]],
    *,
    competition_id: str,
    season_ids: set[str],
    same_competition_only: bool,
    exclude_fixture_id: str | None = None,
) -> tuple[list[dict[str, Any]], int, set[str]]:
    """Build SoS input rows, dropping rows that fail provenance gates."""
    by_fixture = {row.get("fixture_id"): row for row in results}
    rows: list[dict[str, Any]] = []
    dropped = 0
    competitions: set[str] = set()
    for fixture in fixtures:
        if exclude_fixture_id and fixture.get("fixture_id") == exclude_fixture_id:
            continue
        if (fixture.get("season_id") or "").strip() not in season_ids:
            continue
        competition = (fixture.get("competition_id") or "").strip()
        if same_competition_only and competition != competition_id:
            continue
        competitions.add(competition)
        kickoff = _fixture_kickoff_utc(fixture)
        if kickoff is None:
            dropped += 1
            continue
        result = by_fixture.get(fixture.get("fixture_id"))
        status = (result or {}).get("result_status") or fixture.get("status") or ""
        rows.append(
            {
                "fixture_id": fixture.get("fixture_id"),
                "source_id": fixture.get("source_id"),
                "source_record_id": fixture.get("source_record_id"),
                "record_hash": fixture.get("record_hash"),
                "source_url": fixture.get("source_url"),
                "retrieved_at_utc": fixture.get("retrieved_at_utc"),
                "season_id": fixture.get("season_id"),
                "competition_id": competition,
                "home_team_id": fixture.get("home_team_id"),
                "away_team_id": fixture.get("away_team_id"),
                "kickoff_utc": kickoff,
                "status": status,
                "home_goals": (result or {}).get("home_score"),
                "away_goals": (result or {}).get("away_score"),
            }
        )
    filtered: list[dict[str, Any]] = []
    for row in rows:
        if _history_provenance(row) is None:
            dropped += 1
            continue
        filtered.append(row)
    return filtered, dropped, competitions


def _match_entry(opponent: dict[str, Any]) -> dict[str, Any]:
    rating = opponent["opponent_strength"]
    rate = rating.get("weighted_points_rate")
    rated = isinstance(rate, (int, float)) and not isinstance(rate, bool)
    reason = None
    if not rated:
        flags = ",".join(rating.get("quality_flags") or []) or "NO_QUALIFYING_HISTORY"
        reason = f"opponent_history_{rating.get('coverage_status', 'insufficient')}:{flags}"
    return {
        "source_fixture_id": str(opponent["team_match_id"]),
        "opponent_team_id": str(opponent["opponent_team_id"]),
        "opponent_strength": round(100 * float(rate), 4) if rated else None,
        "opponent_strength_status": "rated" if rated else "unrated",
        "opponent_strength_basis": STRENGTH_SCALE if rated else "unavailable",
        "opponent_strength_unavailable_reason": reason,
        "coverage_status": rating.get("coverage_status", "insufficient"),
        "used_match_count": rating.get("used_match_count"),
    }


def _unavailable(reason: str, *, minimum_matches: int) -> dict[str, Any]:
    return {
        "feature_version": ADAPTER_VERSION,
        "scale": STRENGTH_SCALE,
        "status": "unavailable",
        "reason": reason,
        "minimum_matches": minimum_matches,
        "home": {"team_id": None, "matches": []},
        "away": {"team_id": None, "matches": []},
    }


def build_opponent_strength_asof(
    *,
    fixtures: list[dict[str, str]],
    results: list[dict[str, str]],
    target: dict[str, Any],
    current_season_id: str,
    previous_season_id: str | None,
    same_competition_only: bool = True,
    minimum_matches: int = DEFAULT_MINIMUM_MATCHES,
) -> dict[str, Any]:
    """Return per-match 0-100 opponent strengths for both target teams."""
    if not previous_season_id:
        return _unavailable("previous_season_unavailable", minimum_matches=minimum_matches)
    season_ids = {current_season_id, previous_season_id}
    rows, dropped, competitions = _history_rows(
        fixtures,
        results,
        competition_id=target["competition_id"],
        season_ids=season_ids,
        same_competition_only=same_competition_only,
        exclude_fixture_id=target.get("fixture_id"),
    )
    if not same_competition_only and len(competitions - {target["competition_id"]}) > 0:
        return _unavailable("mixed_competition_scope", minimum_matches=minimum_matches)
    if not rows:
        return _unavailable("no_provenance_qualified_history", minimum_matches=minimum_matches)
    try:
        features = build_strength_of_schedule_features(
            rows,
            [target],
            current_season_id=current_season_id,
            previous_season_id=previous_season_id,
            same_competition_only=same_competition_only,
            minimum_matches=minimum_matches,
        )
    except ValueError as error:
        return _unavailable(f"strength_of_schedule_input_invalid:{error}", minimum_matches=minimum_matches)

    feature = features[0]
    home = [_match_entry(item) for item in feature["home_team"]["opponents"]]
    away = [_match_entry(item) for item in feature["away_team"]["opponents"]]
    rated_total = sum(
        1 for entry in (*home, *away) if entry["opponent_strength_status"] == "rated"
    )
    status = "available" if rated_total else "unavailable"
    return {
        "feature_version": ADAPTER_VERSION,
        "scale": STRENGTH_SCALE,
        "status": status,
        "reason": None if rated_total else "no_rated_opponents",
        "minimum_matches": minimum_matches,
        "dropped_rows": dropped,
        "policy": {
            "history_window": 10,
            "minimum_matches": minimum_matches,
            "same_competition_only": same_competition_only,
            "current_season_id": current_season_id,
            "previous_season_id": previous_season_id,
        },
        "home": {"team_id": feature["home_team"]["team_id"], "matches": home},
        "away": {"team_id": feature["away_team"]["team_id"], "matches": away},
    }
