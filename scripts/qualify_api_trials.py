"""Run a small, non-persistent API Ninjas/API-Football qualification probe."""
from __future__ import annotations

import argparse
import json
import os
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from openfooty.provider_api_trials import (
    APIFootballClient,
    APINinjasClient,
    ProviderAPIError,
    RequestBudget,
)


def _rows(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [row for row in payload if isinstance(row, dict)]
    if isinstance(payload, dict):
        for key in ("response", "results", "data", "matches"):
            value = payload.get(key)
            if isinstance(value, list):
                return [row for row in value if isinstance(row, dict)]
    return []


def _api_ninjas_probe(target_date: str) -> dict[str, Any]:
    key = os.getenv("API_NINJAS_API_KEY")
    if not key:
        return {"status": "skipped_missing_secret", "requests_attempted": 0}
    client = APINinjasClient(api_key=key, budget=RequestBudget(20), timeout=20)
    by_competition: dict[str, Any] = {}
    errors: list[str] = []
    for league in client.TARGET_COMPETITIONS:
        try:
            payload = client.matches(league=league, date=target_date)
            rows = _rows(payload)
            status_counts = Counter(str(row.get("status") or "unknown").casefold() for row in rows)
            by_competition[league] = {
                "rows_returned": len(rows),
                "identified_rows": sum(bool(row.get("game_id") or row.get("id")) for row in rows),
                "scheduled_rows": sum(
                    str(row.get("status") or "").casefold() in {"scheduled", "not started", "ns"}
                    for row in rows
                ),
                "status_counts": dict(status_counts),
            }
        except ProviderAPIError as exc:
            errors.append(f"{league}: {exc}")
            if exc.status_code == 429:
                break
    return {
        "status": "completed_with_errors" if errors else "completed",
        "target_date_provider_local_calendar": target_date,
        "competitions_requested": len(client.TARGET_COMPETITIONS),\n        "documented_free_faq_competitions": list(client.DOCUMENTED_FREE_COMPETITIONS),
        "competitions_returned": len(by_competition),
        "by_competition": by_competition,
        "errors": errors,
        "requests_attempted": client.requests_attempted,
        "request_evidence": [item.__dict__ for item in client.evidence],
    }


def _api_football_probe(target_date: str) -> dict[str, Any]:
    key = os.getenv("API_FOOTBALL_API_KEY") or os.getenv("APISPORTS_API_KEY")
    if not key:
        return {"status": "skipped_missing_secret", "requests_attempted": 0}
    client = APIFootballClient(api_key=key, budget=RequestBudget(5), timeout=20)
    try:
        leagues_payload = client.leagues(season=2026)
        fixtures_payload = client.fixtures(date=target_date, timezone="UTC")
    except ProviderAPIError as exc:
        return {
            "status": "failed",
            "error": str(exc),
            "http_status": exc.status_code,
            "requests_attempted": client.requests_attempted,
            "request_evidence": [item.__dict__ for item in client.evidence],
        }

    leagues = _rows(leagues_payload)
    fixtures = _rows(fixtures_payload)
    competition_ids = {
        str((row.get("league") or {}).get("id"))
        for row in leagues
        if isinstance(row.get("league"), dict) and row["league"].get("id") is not None
    }
    fixtures_by_league = Counter(
        str((row.get("league") or {}).get("id", "unknown"))
        for row in fixtures
        if isinstance(row.get("league"), dict)
    )
    scheduled = sum(
        str(((row.get("fixture") or {}).get("status") or {}).get("short") or "").upper()
        in {"NS", "TBD"}
        for row in fixtures
    )
    return {
        "status": "completed",
        "target_date_utc": target_date,
        "season_requested": 2026,
        "league_records": len(leagues),
        "unique_league_ids": len(competition_ids),
        "fixture_records": len(fixtures),
        "scheduled_fixtures": scheduled,
        "fixture_counts_by_league_id": dict(fixtures_by_league),
        "coverage_by_league": [
            {
                "league_id": (row.get("league") or {}).get("id"),
                "league_name": (row.get("league") or {}).get("name"),
                "country": (row.get("country") or {}).get("name"),
                "season": row.get("seasons", [{}])[0].get("year")
                if row.get("seasons") else None,
                "coverage": row.get("seasons", [{}])[0].get("coverage")
                if row.get("seasons") else None,
            }
            for row in leagues
        ],
        "requests_attempted": client.requests_attempted,
        "request_evidence": [item.__dict__ for item in client.evidence],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--date",
        default=(datetime.now(timezone.utc).date() + timedelta(days=1)).isoformat(),
        help="Calendar date to probe; API Ninjas interprets it in each league's home timezone.",
    )
    parser.add_argument("--output", default="diagnostics/api_provider_trial.json")
    args = parser.parse_args()
    date.fromisoformat(args.date)

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "single-date, non-persistent technical qualification only",
        "api_ninjas": _api_ninjas_probe(args.date),
        "api_football": _api_football_probe(args.date),
        "promotion": {
            "canonical_ingestion": False,
            "production_provider_priority_changed": False,
            "prediction_use_enabled": False,
        },
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if any(
        report[name]["status"] in {"completed", "completed_with_errors"}
        for name in ("api_ninjas", "api_football")
    ) else 2


if __name__ == "__main__":
    raise SystemExit(main())
