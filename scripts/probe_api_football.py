#!/usr/bin/env python3
"""Bounded API-Football technical-evaluation probe.

Checks account status, one completed-fixture date, and statistics/lineups for
up to two fixtures. No raw provider payloads or credentials are persisted.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from openfooty.source_control import require_source_operation

BASE_URL = "https://v3.football.api-sports.io"
SOURCE_ID = "api-football"
USER_AGENT = "OpenFooty-Data-Engine/0.1 api-football-probe"


def _get(path: str, params: dict[str, str], api_key: str) -> tuple[int, bytes]:
    url = f"{BASE_URL}{path}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(
        url,
        headers={
            "x-apisports-key": api_key,
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.getcode(), response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def _json(body: bytes) -> Any:
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


def _summary(path: str, params: dict[str, str], api_key: str) -> tuple[dict[str, Any], Any]:
    status, body = _get(path, params, api_key)
    payload = _json(body) if status == 200 else None
    return {
        "path": path,
        "params": params,
        "http_status": status,
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "errors": payload.get("errors") if isinstance(payload, dict) else None,
    }, payload


def probe(api_key: str, probe_date: str) -> dict[str, Any]:
    require_source_operation(SOURCE_ID, "technical_evaluation")

    status_summary, status_payload = _summary("/status", {}, api_key)
    fixture_summary, fixture_payload = _summary(
        "/fixtures", {"date": probe_date, "timezone": "UTC"}, api_key
    )

    fixtures = fixture_payload.get("response") if isinstance(fixture_payload, dict) else []
    fixtures = fixtures if isinstance(fixtures, list) else []
    completed = [
        row for row in fixtures
        if isinstance(row, dict)
        and ((row.get("fixture") or {}).get("status") or {}).get("short") in {"FT", "AET", "PEN"}
    ]

    statistics: list[dict[str, Any]] = []
    lineups: list[dict[str, Any]] = []
    for row in completed[:2]:
        fixture_id = str((row.get("fixture") or {}).get("id"))
        stats_summary, stats_payload = _summary(
            "/fixtures/statistics", {"fixture": fixture_id}, api_key
        )
        teams = stats_payload.get("response") if isinstance(stats_payload, dict) else []
        teams = teams if isinstance(teams, list) else []
        statistics.append({
            **stats_summary,
            "fixture_id": fixture_id,
            "team_count": len(teams),
            "statistic_names_by_team": [
                sorted({
                    str(item.get("type") or "")
                    for item in (team.get("statistics") or [])
                    if isinstance(item, dict) and item.get("type")
                })
                for team in teams
                if isinstance(team, dict)
            ],
        })

        lineup_summary, lineup_payload = _summary(
            "/fixtures/lineups", {"fixture": fixture_id}, api_key
        )
        lineup_rows = lineup_payload.get("response") if isinstance(lineup_payload, dict) else []
        lineup_rows = lineup_rows if isinstance(lineup_rows, list) else []
        lineups.append({
            **lineup_summary,
            "fixture_id": fixture_id,
            "team_count": len(lineup_rows),
            "teams": [
                (team.get("team") or {}).get("name")
                for team in lineup_rows
                if isinstance(team, dict)
            ],
        })

    return {
        "report_version": "api-football-probe-v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_id": SOURCE_ID,
        "probe_date": probe_date,
        "account": status_summary,
        "account_payload": status_payload,
        "fixtures": fixture_summary,
        "fixture_count": len(fixtures),
        "completed_fixture_count": len(completed),
        "statistics": statistics,
        "lineups": lineups,
        "raw_payloads_persisted": False,
        "canonical_ingestion": False,
        "prediction_use": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--date",
        default=(date.today() - timedelta(days=1)).isoformat(),
        help="UTC date of completed fixtures to inspect",
    )
    parser.add_argument("--output-dir", default="artifacts/api-football-probe")
    args = parser.parse_args()

    api_key = (
        os.environ.get("API_FOOTBALL_API_KEY", "").strip()
        or os.environ.get("APISPORTS_API_KEY", "").strip()
    )
    if not api_key:
        raise SystemExit("API_FOOTBALL_API_KEY is not configured; no request sent.")

    report = probe(api_key, args.date)
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    path = output / "api_football_probe.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "account": {
            "http_status": report["account"]["http_status"],
            "errors": report["account"]["errors"],
        },
        "fixture_count": report["fixture_count"],
        "completed_fixture_count": report["completed_fixture_count"],
        "statistics": [
            {
                "fixture_id": row["fixture_id"],
                "http_status": row["http_status"],
                "team_count": row["team_count"],
                "statistic_counts": [len(names) for names in row["statistic_names_by_team"]],
            }
            for row in report["statistics"]
        ],
        "lineups": [
            {
                "fixture_id": row["fixture_id"],
                "http_status": row["http_status"],
                "team_count": row["team_count"],
            }
            for row in report["lineups"]
        ],
        "report": str(path),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
