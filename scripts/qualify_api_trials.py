"""Run bounded, non-persistent API Ninjas/API-Football qualification probes."""
from __future__ import annotations

import argparse
import json
import os
import re
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from openfooty.provider_policy import ProviderPolicyBlocked, require_collection_allowed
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


def _api_ninjas_probe(
    target_dates: list[str],
    competition_codes: tuple[str, ...] | list[str] | None = None,
) -> dict[str, Any]:
    key = os.getenv("API_NINJAS_API_KEY")
    if not key:
        return {"status": "skipped_missing_secret", "requests_attempted": 0}
    try:
        require_collection_allowed("api_ninjas")
    except ProviderPolicyBlocked as exc:
        return {
            "status": "skipped_provider_policy_blocked",
            "requests_attempted": 0,
            "provider_policy": exc.record,
        }
    leagues = (
        tuple(APINinjasClient.TARGET_COMPETITIONS)
        if competition_codes is None else tuple(competition_codes)
    )
    if not leagues or len(set(leagues)) != len(leagues):
        raise ValueError("competition_codes must be a non-empty unique sequence")
    unknown = set(leagues) - set(APINinjasClient.TARGET_COMPETITIONS)
    if unknown:
        raise ValueError(f"unsupported API Ninjas competition codes: {sorted(unknown)}")
    client = APINinjasClient(
        api_key=key,
        budget=RequestBudget(len(target_dates) * len(leagues)),
        timeout=20,
    )
    by_date: dict[str, Any] = {}
    completed_dates: list[str] = []
    aggregate: dict[str, Counter[str]] = {
        league: Counter() for league in leagues
    }
    observations: list[dict[str, Any]] = []
    original_date_differences: list[dict[str, Any]] = []
    fixture_id_date_tokens: list[dict[str, Any]] = []
    errors: list[str] = []
    rate_limited = False

    for target_date in target_dates:
        by_competition: dict[str, Any] = {}
        for league in leagues:
            try:
                payload = client.matches(league=league, date=target_date)
                rows = _rows(payload)
                status_counts = Counter(
                    str(row.get("status") or "unknown").casefold() for row in rows
                )
                date_mismatches = 0
                missing_or_non_utc_kickoffs = 0
                missing_team_ids = 0
                for row in rows:
                    aggregate[league][str(row.get("status") or "unknown").casefold()] += 1
                    returned_date = row.get("date")
                    if returned_date != target_date:
                        date_mismatches += 1
                    kickoff = row.get("start_time")
                    try:
                        parsed_kickoff = datetime.fromisoformat(
                            str(kickoff).replace("Z", "+00:00")
                        )
                        if (
                            parsed_kickoff.tzinfo is None
                            or parsed_kickoff.utcoffset() != timedelta(0)
                        ):
                            missing_or_non_utc_kickoffs += 1
                    except (TypeError, ValueError):
                        missing_or_non_utc_kickoffs += 1
                    home_id = (row.get("home_team") or {}).get("team_id")
                    away_id = (row.get("away_team") or {}).get("team_id")
                    if not home_id or not away_id:
                        missing_team_ids += 1
                    game_id = row.get("game_id") or row.get("id")
                    original_date = row.get("original_date")
                    if original_date and returned_date and original_date != returned_date:
                        original_date_differences.append({
                            "game_id": str(game_id) if game_id else None,
                            "league": row.get("league") or league,
                            "queried_date": target_date,
                            "provider_date": returned_date,
                            "original_date": original_date,
                            "start_time": kickoff,
                            "home_team": (row.get("home_team") or {}).get("name"),
                            "away_team": (row.get("away_team") or {}).get("name"),
                        })
                    game_id_date_match = re.search(r"(?<!\d)(20\d{6})(?!\d)", str(game_id or ""))
                    if game_id_date_match:
                        game_id_date = datetime.strptime(
                            game_id_date_match.group(1), "%Y%m%d"
                        ).date().isoformat()
                        fixture_id_date_tokens.append({
                            "game_id": str(game_id),
                            "game_id_date_token": game_id_date,
                            "provider_date": returned_date,
                            "queried_date": target_date,
                            "original_date": original_date,
                            "token_matches_provider_date": game_id_date == returned_date,
                            "token_matches_queried_date": game_id_date == target_date,
                            "token_matches_original_date": game_id_date == original_date,
                        })
                    observations.append({
                            "game_id": str(game_id) if game_id else None,
                            "identity_status": "identified" if game_id else "missing_provider_fixture_id",
                            "raw_provider_row": row,
                            "league": row.get("league") or league,
                            "queried_date": target_date,
                            "provider_date": returned_date,
                            "start_time": kickoff,
                            "status": row.get("status"),
                            "home_team_id": home_id,
                            "home_team": (row.get("home_team") or {}).get("name"),
                            "away_team_id": away_id,
                            "away_team": (row.get("away_team") or {}).get("name"),
                            "original_date": row.get("original_date"),
                            "updated_at": row.get("updated_at"),
                        })
                by_competition[league] = {
                    "rows_returned": len(rows),
                    "identified_rows": sum(
                        bool(row.get("game_id") or row.get("id")) for row in rows
                    ),
                    "scheduled_rows": status_counts.get("scheduled", 0),
                    "status_counts": dict(status_counts),
                    "provider_date_mismatches": date_mismatches,
                    "missing_or_non_utc_kickoffs": missing_or_non_utc_kickoffs,
                    "missing_home_or_away_team_ids": missing_team_ids,
                }
            except ProviderAPIError as exc:
                errors.append(f"{target_date} {league}: {exc}")
                if exc.status_code == 429:
                    rate_limited = True
                    break
        by_date[target_date] = by_competition
        if rate_limited:
            break
        completed_dates.append(target_date)

    ids = [item["game_id"] for item in observations if item["game_id"] is not None]
    duplicate_ids = sorted(
        game_id for game_id, count in Counter(ids).items() if count > 1
    )
    totals = Counter()
    for competition_counts in aggregate.values():
        totals.update(competition_counts)
    return {
        "status": (
            "rate_limited" if rate_limited
            else "completed_with_errors" if errors
            else "completed"
        ),
        "target_dates_provider_local_calendar": target_dates,
        "dates_attempted": list(by_date),
        "dates_completed": completed_dates,
        "competitions_requested_per_date": len(leagues),
        "competition_codes_requested": list(leagues),
        "documented_free_faq_competitions": list(client.DOCUMENTED_FREE_COMPETITIONS),
        "by_date": by_date,
        "aggregate_status_counts_by_competition": {
            league: dict(counts) for league, counts in aggregate.items()
        },
        "aggregate_status_counts": dict(totals),
        "observation_count": len(observations),
        "unique_provider_fixture_ids": len(set(ids)),
        "duplicate_provider_fixture_ids_across_queries": duplicate_ids,
        "observations": observations,
        "original_date_difference_count": len(original_date_differences),
        "original_date_differences": original_date_differences,
        "fixture_id_date_tokens": fixture_id_date_tokens,
        "errors": errors,
        "requests_attempted": client.requests_attempted,
        "request_evidence": [item.__dict__ for item in client.evidence],
        "qualification_checks": {
            "provider_native_kickoff_claim": "API Ninjas documentation states start_time is UTC",
            "provider_date_semantics": "league home timezone; varies by competition",
            "date_mismatches": sum(
                value.get("provider_date_mismatches", 0)
                for day in by_date.values() for value in day.values()
            ),
            "missing_or_non_utc_kickoffs": sum(
                value.get("missing_or_non_utc_kickoffs", 0)
                for day in by_date.values() for value in day.values()
            ),
            "missing_home_or_away_team_ids": sum(
                value.get("missing_home_or_away_team_ids", 0)
                for day in by_date.values() for value in day.values()
            ),
            "fixture_lifecycle": (
                "not established by a single multi-date collection; requires repeated "
                "snapshots of the same fixture across time"
            ),
            "identity_reconciliation": "pending independent canonical-team matching",
        },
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
        "--date-count", type=int, choices=(1, 2, 3), default=1,
        help="Number of consecutive calendar dates to query (maximum 3; up to 63 requests).",
    )
    parser.add_argument(
        "--providers",
        nargs="+",
        choices=("api_ninjas", "api_football"),
        default=("api_ninjas", "api_football"),
    )
    parser.add_argument(
        "--api-ninjas-project-targets",
        action="store_true",
        help="Query exactly the 20 competitions in config/target_competitions.toml (excludes MLS).",
    )
    parser.add_argument("--output", default="diagnostics/api_provider_trial.json")
    args = parser.parse_args()
    first_date = date.fromisoformat(args.date)
    target_dates = [
        (first_date + timedelta(days=offset)).isoformat()
        for offset in range(args.date_count)
    ]

    report: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "bounded, non-persistent technical qualification only",
    }
    if "api_ninjas" in args.providers:
        codes = (
            APINinjasClient.PROJECT_TARGET_COMPETITIONS
            if args.api_ninjas_project_targets else None
        )
        report["api_ninjas"] = _api_ninjas_probe(target_dates, competition_codes=codes)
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
