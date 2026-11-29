from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from openfooty.adapters.api_football import (
    APIFootballClient,
    DEFAULT_MAX_REQUESTS_PER_RUN,
)
from openfooty.free_tier_provider_qualification import load_target_definitions, target_for_competition
from openfooty.source_control import source_permission_snapshot

SOURCE_ID = "api-football"
PARSER_VERSION = "api-football-fixture-quarantine-v1"
MAX_DAYS = 7
STATUS_MAP = {
    "NS": "scheduled",
    "TBD": "scheduled_time_unknown",
    "PST": "postponed",
    "CANC": "cancelled",
    "SUSP": "suspended",
    "INT": "interrupted",
    "1H": "live",
    "HT": "live",
    "2H": "live",
    "ET": "live",
    "BT": "live",
    "P": "live",
    "FT": "completed",
    "AET": "completed",
    "PEN": "completed",
    "ABD": "abandoned",
    "AWAR": "awarded",
    "WO": "walkover",
}


def parse_utc(value: object) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def normalize_fixture(row: dict[str, Any], retrieved_at_utc: str) -> dict[str, Any]:
    fixture = row.get("fixture") or {}
    league = row.get("league") or {}
    teams = row.get("teams") or {}
    home = teams.get("home") or {}
    away = teams.get("away") or {}
    status = fixture.get("status") or {}
    raw_status = str(status.get("short") or "UNKNOWN").upper()
    kickoff = parse_utc(fixture.get("date"))
    goals = row.get("goals") or {}
    venue = fixture.get("venue") or {}
    return {
        "source_id": SOURCE_ID,
        "provider_fixture_id": str(fixture["id"]) if fixture.get("id") is not None else None,
        "provider_competition_id": str(league["id"]) if league.get("id") is not None else None,
        "competition_name": league.get("name"),
        "competition_country": league.get("country"),
        "provider_season": league.get("season"),
        "competition_round": league.get("round"),
        "home_team_id": str(home["id"]) if home.get("id") is not None else None,
        "home_team": home.get("name"),
        "away_team_id": str(away["id"]) if away.get("id") is not None else None,
        "away_team": away.get("name"),
        "kickoff_raw": fixture.get("date"),
        "kickoff_utc": kickoff,
        "time_valid": kickoff is not None,
        "status_raw": raw_status,
        "status_long": status.get("long"),
        "status_normalized": STATUS_MAP.get(raw_status, "unknown"),
        "status_elapsed": status.get("elapsed"),
        "home_score": goals.get("home"),
        "away_score": goals.get("away"),
        "venue": venue.get("name"),
        "venue_city": venue.get("city"),
        "identity_valid": bool(
            fixture.get("id") is not None and home.get("id") is not None and home.get("name")
            and away.get("id") is not None and away.get("name")
        ),
        "source_url": "https://v3.football.api-sports.io/fixtures",
        "retrieved_at_utc": retrieved_at_utc,
        "parser_version": PARSER_VERSION,
    }


def collect_window(
    *,
    start_date: date,
    days: int,
    client: APIFootballClient,
    targets: list[dict[str, str]],
    output_dir: Path,
) -> dict[str, Any]:
    if days < 1 or days > MAX_DAYS:
        raise ValueError(f"days must be between 1 and {MAX_DAYS}")
    quota_before = client.status()
    client.ensure_free_tier_budget(days)
    retrieved_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    fixtures: list[dict[str, Any]] = []
    raw_hashes: dict[str, str | None] = {}
    request_dates: list[str] = []
    for offset in range(days):
        day = start_date + timedelta(days=offset)
        request_dates.append(day.isoformat())
        rows = client.fixtures_by_date(day.isoformat(), timezone="UTC")
        raw_hashes[day.isoformat()] = client.last_raw_sha256
        for item in rows:
            fixture = normalize_fixture(item, retrieved_at)
            fixture["target_competition"] = target_for_competition(
                fixture["competition_name"],
                targets,
                country=fixture["competition_country"],
                provider="api_football",
            )
            fixtures.append(fixture)

    ids = [row["provider_fixture_id"] for row in fixtures if row["provider_fixture_id"]]
    duplicates = sorted(value for value, count in Counter(ids).items() if count > 1)
    date_counts: Counter[str] = Counter()
    status_counts: Counter[str] = Counter()
    competition_counts: Counter[str] = Counter()
    target_counts: Counter[str] = Counter()
    invalid_identity = 0
    invalid_time = 0
    for fixture in fixtures:
        status_counts[fixture["status_normalized"]] += 1
        if fixture["competition_name"]:
            competition_counts[fixture["competition_name"]] += 1
        if fixture["target_competition"]:
            target_counts[fixture["target_competition"]] += 1
        if fixture["kickoff_utc"]:
            date_counts[fixture["kickoff_utc"][:10]] += 1
        else:
            invalid_time += 1
        if not fixture["identity_valid"]:
            invalid_identity += 1

    target_names = sorted({item["name"] for item in targets})
    covered = sorted(target_counts)
    missing = sorted(set(target_names) - set(covered))
    quota_after = dict(client.last_quota)
    report = {
        "report_version": PARSER_VERSION,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_id": SOURCE_ID,
        "collection_status": "QUARANTINE_ONLY",
        "source_control": source_permission_snapshot(SOURCE_ID),
        "account_plan": quota_before.get("plan"),
        "quota_before": quota_before,
        "quota_after": quota_after,
        "request_budget": {
            "date_requests_planned": days,
            "data_requests_sent": client.data_request_count,
            "total_requests_sent": client.request_count,
            "max_data_requests_per_run": client.max_requests_per_run,
            "minimum_gap_seconds": client.request_gap_seconds,
            "free_plan_daily_limit": 100,
            "free_plan_per_minute_limit": 10,
        },
        "window": {"start_utc_date": start_date.isoformat(), "days": days, "requested_dates": request_dates},
        "summary": {
            "all_competition_fixture_count": len(fixtures),
            "target_competition_fixture_count": sum(target_counts.values()),
            "target_competitions_covered": len(covered),
            "target_competitions_total": len(target_names),
            "missing_target_competitions": missing,
            "unique_fixture_ids": len(set(ids)),
            "duplicate_fixture_ids": duplicates,
            "invalid_identity_count": invalid_identity,
            "invalid_time_count": invalid_time,
            "fixtures_by_utc_date": dict(sorted(date_counts.items())),
            "normalized_status_counts": dict(sorted(status_counts.items())),
            "competition_counts": dict(sorted(competition_counts.items())),
            "target_competition_counts": dict(sorted(target_counts.items())),
        },
        "raw_response_sha256_by_date": raw_hashes,
        "coverage_counted": False,
        "independent_confirmation_eligible": False,
        "canonical_ingestion": False,
        "training_use": False,
        "prediction_use": False,
        "fixtures": fixtures,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "api_football_future_fixtures.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return report


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# API-Football free-tier fixture quarantine",
        "",
        f"- Generated: {report['generated_at_utc']}",
        f"- Account plan: {report['account_plan']}",
        f"- Window: {report['window']['start_utc_date']} ({report['window']['days']} UTC dates)",
        f"- Collection status: {report['collection_status']}",
        "",
        "## Summary",
        "",
        "| Measure | Value |",
        "|---|---:|",
    ]
    for key in (
        "all_competition_fixture_count", "target_competition_fixture_count",
        "target_competitions_covered", "target_competitions_total",
        "invalid_identity_count", "invalid_time_count",
    ):
        lines.append(f"| {key} | {summary[key]} |")
    lines.extend(["", "## Target competition coverage", ""])
    lines.extend(f"- {name}: {summary['target_competition_counts'].get(name, 0)} fixtures" for name in sorted(summary["target_competition_counts"]))
    lines.extend(["", "## Missing target competitions", ""])
    lines.extend(f"- {name}" for name in summary["missing_target_competitions"])
    lines.extend(["", "## Safeguards", "", "- Free plan only; 100 requests/day and 10 requests/minute.", "- Seven date requests maximum per run, spaced by at least 6.2 seconds.", "- HTTP 429 stops the run; no automatic retry.", "- Quarantine only; no canonical ingestion, training, prediction or coverage credit.", ""])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect a seven-day API-Football fixture snapshot on the Free plan only.")
    parser.add_argument("--start-date", type=date.fromisoformat, default=datetime.now(timezone.utc).date())
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/api-football"))
    args = parser.parse_args()
    try:
        with APIFootballClient(max_requests_per_run=DEFAULT_MAX_REQUESTS_PER_RUN) as client:
            report = collect_window(
                start_date=args.start_date,
                days=args.days,
                client=client,
                targets=load_target_definitions(),
                output_dir=args.output_dir,
            )
        (args.output_dir / "api_football_future_fixtures.md").write_text(
            render_markdown(report), encoding="utf-8"
        )
    except Exception as exc:  # noqa: BLE001
        args.output_dir.mkdir(parents=True, exist_ok=True)
        (args.output_dir / "run_status.json").write_text(
            json.dumps({"status": "FAILED", "source_id": SOURCE_ID, "error_type": type(exc).__name__, "error": str(exc)}, indent=2) + "\\n",
            encoding="utf-8",
        )
        raise
    print(json.dumps(report["summary"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
