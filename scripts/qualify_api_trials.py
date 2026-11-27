"""Run bounded, non-persistent API Ninjas/API-Football qualification probes."""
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
    client = APINinjasClient(api_key=key, budget=RequestBudget(21), timeout=20)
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
        "competitions_requested": len(client.TARGET_COMPETITIONS),
        "documented_free_faq_competitions": list(client.DOCUMENTED_FREE_COMPETITIONS),
        "competitions_returned": len(by_competition),
        "by_competition": by_competition,
        "errors": errors,
        "requests_attempted": client.requests_attempted,
        "request_evidence": [item.__dict__ for item in client.evidence],
    }


def _api_football_probe() -> dict[str, Any]:
    key = os.getenv("API_FOOTBALL_API_KEY") or os.getenv("APISPORTS_API_KEY")
    if not key:
        return {"status": "skipped_missing_secret", "requests_attempted": 0}

    client = APIFootballClient(
        api_key=key,
        budget=RequestBudget(6),
        timeout=20,
        minimum_interval=7.5,
    )
    try:
        status_payload = client.status()
        status_response = status_payload.get("response") or {}
        subscription = status_response.get("subscription") or {}
        requests = status_response.get("requests") or {}
        account_status = {
            "plan": subscription.get("plan"),
            "active": subscription.get("active"),
            "daily_request_limit": requests.get("limit_day"),
            "requests_used": requests.get("current"),
        }
    except ProviderAPIError as exc:
        account_status = {"error": str(exc)}
        if exc.status_code == 429:
            return {
                "status": "rate_limited",
                "account_status": account_status,
                "requests_attempted": client.requests_attempted,
                "request_evidence": [item.__dict__ for item in client.evidence],
                "current_2026_season_access": "denied_by_account",
            }

    season_catalogues: dict[str, Any] = {}
    season_errors: dict[str, str] = {
        "2026": (
            "Prior live request returned: Free plans do not have access to this season; "
            "the provider advised seasons 2022 to 2024."
        )
    }
    raw_leagues_by_season: dict[int, list[dict[str, Any]]] = {}

    for season in (2024, 2023, 2022):
        try:
            payload = client.leagues(season=season)
        except ProviderAPIError as exc:
            season_errors[str(season)] = str(exc)
            if exc.status_code == 429:
                break
            continue

        rows = _rows(payload)
        raw_leagues_by_season[season] = rows
        season_catalogues[str(season)] = [
            {
                "league_id": (row.get("league") or {}).get("id"),
                "league_name": (row.get("league") or {}).get("name"),
                "country": (row.get("country") or {}).get("name"),
                "season": next(
                    (
                        item.get("year")
                        for item in row.get("seasons", [])
                        if isinstance(item, dict) and item.get("year") == season
                    ),
                    season,
                ),
                "coverage": next(
                    (
                        item.get("coverage")
                        for item in row.get("seasons", [])
                        if isinstance(item, dict) and item.get("year") == season
                    ),
                    None,
                ),
            }
            for row in rows
        ]

    accessible_seasons = [int(year) for year, rows in season_catalogues.items() if rows]
    fixture_sample: dict[str, Any] = {"status": "not_attempted"}
    statistics_sample: dict[str, Any] = {"status": "not_attempted"}
    if accessible_seasons and client.budget.used < client.budget.maximum:
        sample_season = max(accessible_seasons)
        sample_leagues = raw_leagues_by_season[sample_season]
        # Prefer the English Premier League; use another returned league only
        # if the requested competition is absent from the account catalogue.
        sample_league = next(
            (
                (row.get("league") or {}).get("id")
                for row in sample_leagues
                if (row.get("league") or {}).get("id") == 39
            ),
            None,
        )
        if sample_league is None:
            sample_league = next(
                (
                    (row.get("league") or {}).get("id")
                    for row in sample_leagues
                    if isinstance(row.get("league"), dict)
                    and (row.get("league") or {}).get("id") is not None
                ),
                None,
            )
        if sample_league is not None:
            try:
                fixture_payload = client.fixtures(league=sample_league, season=sample_season)
                fixtures = _rows(fixture_payload)
                statuses = Counter(
                    str(((row.get("fixture") or {}).get("status") or {}).get("short") or "unknown")
                    for row in fixtures
                )
                fixture_sample = {
                    "status": "completed",
                    "league_id": sample_league,
                    "season": sample_season,
                    "fixture_records": len(fixtures),
                    "status_counts": dict(statuses),
                    "sample_fixture_ids": [
                        (row.get("fixture") or {}).get("id")
                        for row in fixtures[:5]
                    ],
                }
                completed_fixture = next(
                    (
                        row for row in fixtures
                        if str(((row.get("fixture") or {}).get("status") or {}).get("short") or "")
                        in {"FT", "AET", "PEN"}
                    ),
                    None,
                )
                fixture_id = (completed_fixture or {}).get("fixture", {}).get("id")
                if fixture_id is not None and client.budget.used < client.budget.maximum:
                    stats_payload = client.fixture_statistics(fixture=fixture_id)
                    stats_rows = _rows(stats_payload)
                    statistics_sample = {
                        "status": "completed",
                        "fixture_id": fixture_id,
                        "team_records": len(stats_rows),
                        "metrics_by_team": [
                            {
                                "team": (row.get("team") or {}).get("name"),
                                "metric_count": len(row.get("statistics") or []),
                                "metric_names": [
                                    item.get("type")
                                    for item in row.get("statistics") or []
                                    if isinstance(item, dict)
                                ],
                            }
                            for row in stats_rows
                        ],
                    }
            except ProviderAPIError as exc:
                fixture_sample = {"status": "failed", "error": str(exc)}

    return {
        "status": (
            "rate_limited"
            if any("rateLimit" in error for error in season_errors.values())
            else "completed" if season_catalogues else "failed"
        ),
        "account_status": account_status,
        "seasons_requested": [2024, 2023, 2022],
        "seasons_with_catalogue": accessible_seasons,
        "league_records_by_season": {
            year: len(rows) for year, rows in season_catalogues.items()
        },
        "season_catalogues": season_catalogues,
        "season_errors": season_errors,
        "historical_fixture_sample": fixture_sample,
        "historical_statistics_sample": statistics_sample,
        "current_2026_season_access": "denied_by_account",
        "requests_attempted": client.requests_attempted,
        "request_evidence": [item.__dict__ for item in client.evidence],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--date",
        default=(datetime.now(timezone.utc).date() + timedelta(days=1)).isoformat(),
        help="Calendar date for API Ninjas; provider interprets it in league home timezone.",
    )
    parser.add_argument(
        "--providers",
        nargs="+",
        choices=("api_ninjas", "api_football"),
        default=("api_ninjas", "api_football"),
    )
    parser.add_argument("--output", default="diagnostics/api_provider_trial.json")
    args = parser.parse_args()
    date.fromisoformat(args.date)

    report: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "bounded, non-persistent technical qualification only",
    }
    if "api_ninjas" in args.providers:
        report["api_ninjas"] = _api_ninjas_probe(args.date)
    if "api_football" in args.providers:
        report["api_football"] = _api_football_probe()
    report["promotion"] = {
        "canonical_ingestion": False,
        "production_provider_priority_changed": False,
        "prediction_use_enabled": False,
    }

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if any(
        report.get(name, {}).get("status") in {"completed", "completed_with_errors"}
        for name in args.providers
    ) else 2


if __name__ == "__main__":
    raise SystemExit(main())
