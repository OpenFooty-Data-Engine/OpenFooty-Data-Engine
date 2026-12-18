#!/usr/bin/env python3
"""Bounded Highlightly match-statistics qualification probe.

Calls the documented /statistics/{matchId} endpoint for a small set of
completed matches, records field names and hashes, and never persists the API
key or full provider payloads.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_URL = "https://soccer.highlightly.net"
USER_AGENT = "OpenFooty-Data-Engine/0.1 highlightly-statistics-probe"


def _get(path: str, api_key: str, *, timeout: int = 30) -> tuple[int, bytes]:
    request = urllib.request.Request(
        f"{BASE_URL}{path}",
        headers={
            "x-rapidapi-key": api_key,
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.getcode(), response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def _json(body: bytes) -> Any:
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


def _team_summary(team: dict[str, Any]) -> dict[str, Any]:
    statistics = team.get("statistics")
    rows = statistics if isinstance(statistics, list) else []
    return {
        "team_id": (team.get("team") or {}).get("id"),
        "team_name": (team.get("team") or {}).get("name"),
        "statistic_count": len(rows),
        "statistic_names": sorted({
            str(row.get("displayName") or "")
            for row in rows
            if isinstance(row, dict) and row.get("displayName")
        }),
    }


def _lineup_summary(team: dict[str, Any]) -> dict[str, Any]:
    initial = team.get("initialLineup")
    substitutes = team.get("substitutes")
    return {
        "team_id": team.get("id"),
        "team_name": team.get("name"),
        "formation": team.get("formation"),
        "initial_lineup_count": sum(len(row) for row in initial if isinstance(row, list)) if isinstance(initial, list) else 0,
        "substitute_count": len(substitutes) if isinstance(substitutes, list) else 0,
        "player_fields": sorted({key for row in (substitutes or []) if isinstance(row, dict) for key in row}),
    }


def probe_match(match_id: str, api_key: str) -> dict[str, Any]:
    status, body = _get(f"/statistics/{match_id}", api_key)
    payload = _json(body) if status == 200 else None
    teams: list[dict[str, Any]] = []
    if isinstance(payload, list):
        teams = [_team_summary(team) for team in payload if isinstance(team, dict)]

    lineup_status, lineup_body = _get(f"/lineups/{match_id}", api_key)
    lineup_payload = _json(lineup_body) if lineup_status == 200 else None
    lineups: dict[str, Any] = {}
    if isinstance(lineup_payload, dict):
        lineups = {
            side: _lineup_summary(lineup_payload[side])
            for side in ("homeTeam", "awayTeam")
            if isinstance(lineup_payload.get(side), dict)
        }

    return {
        "match_id": match_id,
        "http_status": status,
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "team_count": len(teams),
        "teams": teams,
        "plan_message": payload if status != 200 else None,
        "lineups_http_status": lineup_status,
        "lineups_bytes": len(lineup_body),
        "lineups_sha256": hashlib.sha256(lineup_body).hexdigest(),
        "lineups": lineups,
        "lineups_message": lineup_payload if lineup_status != 200 else None,
    }


def probe_standings(league_id: str, season: str, api_key: str) -> dict[str, Any]:
    status, body = _get(f"/standings?leagueId={league_id}&season={season}", api_key)
    payload = _json(body) if status == 200 else None
    groups = payload.get("groups") if isinstance(payload, dict) else None
    rows: list[dict[str, Any]] = []
    if isinstance(groups, list):
        for group in groups:
            standings = group.get("standings") if isinstance(group, dict) else None
            if isinstance(standings, list):
                rows.extend(row for row in standings if isinstance(row, dict))
    return {
        "league_id": league_id,
        "season": season,
        "http_status": status,
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "group_count": len(groups) if isinstance(groups, list) else 0,
        "row_count": len(rows),
        "row_fields": sorted({key for row in rows for key in row}),
        "message": payload if status != 200 else None,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--match-ids",
        default="1336484370,1319251620,1340541087,1340804897,1330389508",
        help="Comma-separated Highlightly match ids",
    )
    parser.add_argument(
        "--standings-leagues",
        default="33973:2026,119924:2026,115669:2026",
        help="Comma-separated leagueId:season pairs for standings",
    )
    parser.add_argument("--output-dir", default="artifacts/highlightly-statistics")
    args = parser.parse_args()

    api_key = os.environ.get("HIGHLIGHTLY_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("HIGHLIGHTLY_API_KEY is not configured; no request sent.")

    match_ids = [value.strip() for value in args.match_ids.split(",") if value.strip()]
    if not 1 <= len(match_ids) <= 10:
        raise SystemExit("Use between 1 and 10 match ids per probe run.")

    standings_pairs: list[tuple[str, str]] = []
    for value in args.standings_leagues.split(","):
        league_id, _, season = value.strip().partition(":")
        if league_id and season:
            standings_pairs.append((league_id, season))

    report = {
        "report_version": "highlightly-statistics-probe-v2",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "base_url": BASE_URL,
        "requested_match_ids": match_ids,
        "results": [probe_match(match_id, api_key) for match_id in match_ids],
        "standings": [
            probe_standings(league_id, season, api_key)
            for league_id, season in standings_pairs
        ],
        "raw_payloads_persisted": False,
        "canonical_ingestion": False,
        "prediction_use": False,
    }
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    path = output / "highlightly_statistics_probe.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "results": [
            {
                "match_id": row["match_id"],
                "http_status": row["http_status"],
                "bytes": row["bytes"],
                "team_count": row["team_count"],
                "statistic_counts": [team["statistic_count"] for team in row["teams"]],
                "lineups_http_status": row["lineups_http_status"],
                "lineups": {
                    side: {
                        "formation": value["formation"],
                        "initial_lineup_count": value["initial_lineup_count"],
                        "substitute_count": value["substitute_count"],
                    }
                    for side, value in row["lineups"].items()
                },
            }
            for row in report["results"]
        ],
        "standings": [
            {
                "league_id": row["league_id"],
                "season": row["season"],
                "http_status": row["http_status"],
                "group_count": row["group_count"],
                "row_count": row["row_count"],
            }
            for row in report["standings"]
        ],
        "report": str(path),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
