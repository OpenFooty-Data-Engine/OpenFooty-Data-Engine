"""Collect a bounded, quarantine-only Football Charts upcoming-fixture snapshot."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from openfooty.source_control import (
    SourceControlError,
    require_source_operation,
    source_status,
)

SOURCE_ID = "football-charts-free-api"
BASE_URL = "https://api.football-charts.com/api/v1"
USER_AGENT = "OpenFooty-Data-Engine-private-research/1.0"

DOMESTIC_LEAGUES = (
    {"code": "premier", "target": "Premier League", "country": "England"},
    {"code": "cha", "target": "Championship", "country": "England"},
    {"code": "spain1", "target": "La Liga", "country": "Spain"},
    {"code": "spain2", "target": "Segunda División", "country": "Spain"},
    {"code": "germany1", "target": "Bundesliga", "country": "Germany"},
    {"code": "germany2", "target": "2. Bundesliga", "country": "Germany"},
    {"code": "italy1", "target": "Serie A", "country": "Italy"},
    {"code": "italy2", "target": "Serie B", "country": "Italy"},
    {"code": "france1", "target": "Ligue 1", "country": "France"},
    {"code": "france2", "target": "Ligue 2", "country": "France"},
    {"code": "holland1", "target": "Eredivisie", "country": "Netherlands"},
    {"code": "portugal1", "target": "Primeira Liga", "country": "Portugal"},
    {"code": "scot-premier", "target": "Scottish Premiership", "country": "Scotland"},
    {"code": "turkey1", "target": "Süper Lig", "country": "Turkey"},
    {"code": "saudi1", "target": "Saudi Pro League", "country": "Saudi Arabia"},
)


class _NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _response_meta(
    *,
    league_code: str,
    url: str,
    status: int | None,
    headers: dict[str, str],
    body: bytes,
    retrieved_at: str,
    raw_path: Path,
    headers_path: Path,
) -> dict[str, Any]:
    raw_path.write_bytes(body)
    headers_payload = {
        "http_status": status,
        "headers": headers,
        "request_url": url,
        "retrieved_at_utc": retrieved_at,
    }
    headers_path.write_text(json.dumps(headers_payload, indent=2) + "\n", encoding="utf-8")
    return {
        "league_code": league_code,
        "request_url": url,
        "http_status": status,
        "size_bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "content_type": headers.get("Content-Type") or headers.get("content-type"),
        "etag": headers.get("ETag") or headers.get("etag"),
        "last_modified": headers.get("Last-Modified") or headers.get("last-modified"),
        "http_date": headers.get("Date") or headers.get("date"),
        "retry_after": headers.get("Retry-After") or headers.get("retry-after"),
        "raw_file": raw_path.name,
        "headers_file": headers_path.name,
        "retrieved_at_utc": retrieved_at,
    }


def _derive_kickoff_utc(match_date_value: Any, time_value: Any) -> str | None:
    """Derive UTC only under Football Charts' documented API-wide UTC contract.

    The original source fields remain untouched in the raw payload. This normalized
    value is an interpretation of the provider's published contract, not a
    provider-supplied kickoff_utc field.
    """
    if not isinstance(match_date_value, str) or not isinstance(time_value, str):
        return None
    try:
        match_day = date.fromisoformat(match_date_value)
        if len(time_value) == 5:
            match_time = datetime.strptime(time_value, "%H:%M").time()
        elif len(time_value) == 8:
            match_time = datetime.strptime(time_value, "%H:%M:%S").time()
        else:
            return None
    except ValueError:
        return None
    return datetime.combine(match_day, match_time, tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")


def _match_summary(
    match: dict[str, Any],
    *,
    league_code: str,
    retrieval_date: date,
) -> dict[str, Any]:
    match_date_value = match.get("match_date")
    match_date = None
    days_ahead = None
    if isinstance(match_date_value, str):
        try:
            match_date = date.fromisoformat(match_date_value)
            days_ahead = (match_date - retrieval_date).days
        except ValueError:
            pass

    status = match.get("status")
    status_value = status.strip().casefold() if isinstance(status, str) else ""
    slug = match.get("slug")
    home = match.get("home_team")
    away = match.get("away_team")
    time_value = match.get("time")
    derived_kickoff_utc = _derive_kickoff_utc(match_date_value, time_value)
    key = (
        str(slug).strip()
        if isinstance(slug, str) and slug.strip()
        else "|".join(
            [
                league_code,
                str(match_date_value or ""),
                str(home or "").strip().casefold(),
                str(away or "").strip().casefold(),
            ]
        )
    )
    missing_fields = [
        field
        for field in ("slug", "home_team", "away_team", "match_date", "time", "status", "league", "country")
        if match.get(field) in (None, "")
    ]
    return {
        "fixture_key": key,
        "match_date": match_date_value if isinstance(match_date_value, str) else None,
        "days_ahead_by_source_calendar_date": days_ahead,
        "status": status_value or "unknown",
        "is_scheduled": status_value == "scheduled",
        "home_team_present": isinstance(home, str) and bool(home.strip()),
        "away_team_present": isinstance(away, str) and bool(away.strip()),
        "time_present": isinstance(time_value, str) and bool(time_value.strip()),
        "kickoff_utc_present": bool(match.get("kickoff_utc")),
        "kickoff_utc_derived_from_documented_contract": derived_kickoff_utc,
        "model_predictions_present": bool(match.get("model_predictions")),
        "missing_fields": missing_fields,
    }


def probe_fixtures(
    output_dir: str | Path,
    *,
    run_id: str | None = None,
    leagues: tuple[dict[str, str], ...] = DOMESTIC_LEAGUES,
    now: datetime | None = None,
    opener: Any | None = None,
    sleep_fn: Any = time.sleep,
    delay_seconds: int = 4,
    source_controls_path: str | Path | None = None,
) -> dict[str, Any]:
    output = Path(output_dir)
    raw_dir = output / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    retrieved = now or datetime.now(timezone.utc)
    if retrieved.tzinfo is None:
        retrieved = retrieved.replace(tzinfo=timezone.utc)
    retrieved = retrieved.astimezone(timezone.utc)
    retrieval_date = retrieved.date()
    date_end = retrieval_date + timedelta(days=6)

    try:
        switch_state = source_status(SOURCE_ID, path=source_controls_path)
        require_source_operation(
            SOURCE_ID,
            "quarantine_collection",
            path=source_controls_path,
        )
    except SourceControlError as error:
        return {
            "schema_version": 1,
            "report_type": "football_charts_fixture_quarantine_probe",
            "retrieved_at_utc": retrieved.isoformat(),
            "run_id": run_id,
            "source_switch": {"enabled": False, "status": error.status, "message": str(error)},
            "source": {
                "source_id": SOURCE_ID,
                "api_key_used": False,
                "request_count": 0,
                "planned_requests_per_run": len(leagues),
                "requests_attempted": 0,
                "requests_succeeded": 0,
                "retry_count": 0,
            },
            "summary": {
                "league_count_requested": len(leagues),
                "league_count_successful": 0,
                "league_count_failed": 0,
                "league_count_not_attempted": len(leagues),
                "total_fixtures": 0,
                "fixtures_within_7_calendar_days": 0,
                "fixtures_within_30_calendar_days": 0,
                "scheduled_fixtures": 0,
                "duplicate_fixture_rows": 0,
                "kickoff_utc_present_count": 0,
                "kickoff_utc_derived_from_documented_contract_count": 0,
                "kickoff_utc_derived_unavailable_count": 0,
                "model_predictions_present_count": 0,
                "peak_single_day_count": 0,
                "per_day_counts_next_7": {},
            },
            "league_results": {},
            "qualification": {
                "status": error.status,
                "canonical_ingestion": False,
                "training_enabled": False,
                "prediction_enabled": False,
                "timezone_verified": False,
                "timezone_contract_documented": True,
                "timezone_empirically_verified_for_all_rows": False,
                "reason": "Source switch/preflight prevented network retrieval; no request was sent.",
            },
        }

    if opener is None:
        opener = build_opener(_NoRedirectHandler())

    response_records: dict[str, Any] = {}
    league_results: dict[str, Any] = {}
    request_attempts = 0
    requests_succeeded = 0
    stopped_reason = None
    errors: list[dict[str, Any]] = []
    all_fixture_keys: set[tuple[str, str]] = set()
    duplicate_fixture_rows = 0
    total_fixtures = 0
    scheduled_fixtures = 0
    within_7_days = 0
    within_30_days = 0
    kickoff_utc_present = 0
    kickoff_utc_derived_count = 0
    model_predictions_present = 0
    global_missing_fields: Counter[str] = Counter()
    per_day_counts: Counter[str] = Counter()

    for index, league in enumerate(leagues):
        code = league["code"]
        url = f"{BASE_URL}/leagues/{code}/fixtures/"
        request_time = datetime.now(timezone.utc).isoformat()
        request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        request_attempts += 1

        status: int | None = None
        headers: dict[str, str] = {}
        body = b""
        network_error = None
        try:
            with opener.open(request, timeout=30) as response:
                status = getattr(response, "status", response.getcode())
                headers = dict(response.headers.items())
                body = response.read()
        except HTTPError as error:
            status = error.code
            headers = dict(error.headers.items()) if error.headers else {}
            body = error.read()
        except (URLError, TimeoutError, OSError) as error:
            network_error = str(error)

        raw_path = raw_dir / f"{code}.json"
        headers_path = raw_dir / f"{code}.headers.json"
        meta = _response_meta(
            league_code=code,
            url=url,
            status=status,
            headers=headers,
            body=body,
            retrieved_at=request_time,
            raw_path=raw_path,
            headers_path=headers_path,
        )
        response_records[code] = meta

        if network_error is not None:
            errors.append({"league_code": code, "type": "NETWORK_ERROR", "message": network_error})
            league_results[code] = {
                "target": league["target"],
                "country": league["country"],
                "request_status": "NETWORK_ERROR",
                "response": meta,
                "matches_received": 0,
            }
            stopped_reason = "NETWORK_ERROR"
            break

        if status != 200:
            error_type = (
                "RATE_LIMITED" if status == 429 else
                "ACCESS_RESTRICTED" if status in (401, 403) else
                "REDIRECT_NOT_FOLLOWED" if status is not None and 300 <= status < 400 else
                "UPSTREAM_ERROR" if status is not None and status >= 500 else
                "HTTP_ERROR"
            )
            errors.append(
                {
                    "league_code": code,
                    "type": error_type,
                    "http_status": status,
                    "retry_after": meta["retry_after"],
                }
            )
            league_results[code] = {
                "target": league["target"],
                "country": league["country"],
                "request_status": error_type,
                "response": meta,
                "matches_received": 0,
            }
            if status in (429, 401, 403) or (status is not None and (status >= 500 or 300 <= status < 400)):
                stopped_reason = error_type
                break
            if index < len(leagues) - 1:
                sleep_fn(delay_seconds)
            continue

        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            errors.append({"league_code": code, "type": "INVALID_JSON", "message": str(error)})
            league_results[code] = {
                "target": league["target"],
                "country": league["country"],
                "request_status": "INVALID_JSON",
                "response": meta,
                "matches_received": 0,
            }
            stopped_reason = "INVALID_JSON"
            break

        matches = payload.get("matches") if isinstance(payload, dict) else None
        if not isinstance(matches, list):
            errors.append({"league_code": code, "type": "INVALID_RESPONSE_SCHEMA"})
            league_results[code] = {
                "target": league["target"],
                "country": league["country"],
                "request_status": "INVALID_RESPONSE_SCHEMA",
                "response": meta,
                "matches_received": 0,
            }
            stopped_reason = "INVALID_RESPONSE_SCHEMA"
            break

        requests_succeeded += 1
        total_fixtures += len(matches)
        status_counts: Counter[str] = Counter()
        league_days: Counter[str] = Counter()
        league_within_7 = 0
        league_within_30 = 0
        league_scheduled = 0
        league_kickoff_utc = 0
        league_kickoff_utc_derived = 0
        league_predictions = 0
        league_missing_fields: Counter[str] = Counter()
        league_keys: set[str] = set()
        league_duplicate_rows = 0
        match_dates: list[str] = []

        for match in matches:
            if not isinstance(match, dict):
                errors.append({"league_code": code, "type": "NON_OBJECT_MATCH_ROW"})
                continue
            summary = _match_summary(match, league_code=code, retrieval_date=retrieval_date)
            status_counts[summary["status"]] += 1
            if summary["is_scheduled"]:
                league_scheduled += 1
                scheduled_fixtures += 1
            if summary["match_date"]:
                match_dates.append(summary["match_date"])
                league_days[summary["match_date"]] += 1
                per_day_counts[summary["match_date"]] += 1
            days_ahead = summary["days_ahead_by_source_calendar_date"]
            if days_ahead is not None and 0 <= days_ahead <= 6:
                league_within_7 += 1
                within_7_days += 1
            if days_ahead is not None and 0 <= days_ahead <= 29:
                league_within_30 += 1
                within_30_days += 1
            if summary["kickoff_utc_present"]:
                league_kickoff_utc += 1
                kickoff_utc_present += 1
            if summary["kickoff_utc_derived_from_documented_contract"]:
                league_kickoff_utc_derived += 1
                kickoff_utc_derived_count += 1
            if summary["model_predictions_present"]:
                league_predictions += 1
                model_predictions_present += 1
            for field in summary["missing_fields"]:
                league_missing_fields[field] += 1
                global_missing_fields[field] += 1

            key = summary["fixture_key"]
            if key in league_keys:
                league_duplicate_rows += 1
                duplicate_fixture_rows += 1
            else:
                league_keys.add(key)
            all_fixture_keys.add((code, key))

        league_results[code] = {
            "target": league["target"],
            "country": league["country"],
            "request_status": "OK",
            "reported_count": payload.get("count"),
            "matches_received": len(matches),
            "scheduled_fixtures": league_scheduled,
            "status_counts": dict(sorted(status_counts.items())),
            "fixtures_within_7_calendar_days": league_within_7,
            "fixtures_within_30_calendar_days": league_within_30,
            "date_range": {
                "first": min(match_dates) if match_dates else None,
                "last": max(match_dates) if match_dates else None,
            },
            "per_day_counts": dict(sorted(league_days.items())),
            "duplicate_fixture_rows": league_duplicate_rows,
            "missing_field_counts": dict(sorted(league_missing_fields.items())),
            "kickoff_utc_present_count": league_kickoff_utc,
            "kickoff_utc_derived_from_documented_contract_count": league_kickoff_utc_derived,
            "timezone_contract": "DOCUMENTED_UTC",
            "timezone_empirical_validation": "PENDING_CROSS_COMPETITION_CHECKS",
            "model_predictions_present_count": league_predictions,
            "provider_model_predictions_used": False,
            "timezone_unresolved": False,
            "source_url": payload.get("source_url"),
            "attribution": payload.get("attribution"),
            "response": meta,
        }

        if index < len(leagues) - 1:
            sleep_fn(delay_seconds)

    failed = request_attempts - requests_succeeded
    not_attempted = len(leagues) - request_attempts
    seven_day_counts = {
        (retrieval_date + timedelta(days=offset)).isoformat(): per_day_counts.get(
            (retrieval_date + timedelta(days=offset)).isoformat(), 0
        )
        for offset in range(7)
    }
    peak_single_day_count = max(seven_day_counts.values(), default=0)
    if stopped_reason == "RATE_LIMITED":
        qualification_status = "RATE_LIMITED"
    elif stopped_reason:
        qualification_status = "PARTIAL"
    elif requests_succeeded == len(leagues) and total_fixtures > 0:
        qualification_status = "CANDIDATE_ONLY"
    elif requests_succeeded == len(leagues):
        qualification_status = "NO_FIXTURES"
    else:
        qualification_status = "PARTIAL"

    report = {
        "schema_version": 1,
        "report_type": "football_charts_fixture_quarantine_probe",
        "retrieved_at_utc": retrieved.isoformat(),
        "run_id": run_id,
        "source_switch": {
            "enabled": switch_state["enabled"],
            "global_enabled": switch_state["global_enabled"],
            "status": switch_state["status"],
        },
        "source": {
            "source_id": SOURCE_ID,
            "publisher": "Football Charts / Damir Devetak",
            "base_url": BASE_URL,
            "api_key_used": False,
            "free_tier_use": "Personal/research only; not for public apps/sites/bots/channels.",
            "attribution": "Data by football-charts.com",
            "daily_refresh": "Approximately 06:00 UTC",
            "no_key_daily_limit_per_ip": 25,
            "per_minute_limit": 20,
            "planned_requests_per_run": len(leagues),
            "requests_attempted": request_attempts,
            "requests_succeeded": requests_succeeded,
            "delay_between_requests_seconds": delay_seconds,
            "retry_count": 0,
            "stop_reason": stopped_reason,
            "fixture_endpoint": f"{BASE_URL}/leagues/{{league}}/fixtures/",
            "catalogue_report": "diagnostics/football-charts/api_discovery_2026-11-26_run_45752628502.json",
            "competitions_covered_by_probe": [league["target"] for league in leagues],
            "competitions_missing_from_catalogue": [
                "UEFA Champions League",
                "UEFA Europa League",
                "UEFA Conference League",
                "FIFA World Cup",
                "Africa Cup of Nations",
            ],
        },
        "date_window": {
            "from_source_calendar_date": retrieval_date.isoformat(),
            "through_source_calendar_date": date_end.isoformat(),
            "days_in_window": 7,
            "timezone": "UTC per provider OpenAPI contract; original match_date/time values remain preserved.",
        },
        "summary": {
            "league_count_requested": len(leagues),
            "league_count_successful": requests_succeeded,
            "league_count_failed": failed,
            "league_count_not_attempted": not_attempted,
            "total_fixtures": total_fixtures,
            "unique_fixture_keys": len(all_fixture_keys),
            "duplicate_fixture_rows": duplicate_fixture_rows,
            "scheduled_fixtures": scheduled_fixtures,
            "fixtures_within_7_calendar_days": within_7_days,
            "fixtures_within_30_calendar_days": within_30_days,
            "per_day_counts": dict(sorted(per_day_counts.items())),
            "per_day_counts_next_7": seven_day_counts,
            "peak_single_day_count": peak_single_day_count,
            "kickoff_utc_present_count": kickoff_utc_present,
            "kickoff_utc_missing_count": total_fixtures - kickoff_utc_present,
            "kickoff_utc_derived_from_documented_contract_count": kickoff_utc_derived_count,
            "kickoff_utc_derived_unavailable_count": total_fixtures - kickoff_utc_derived_count,
            "model_predictions_present_count": model_predictions_present,
            "provider_model_predictions_used": False,
            "missing_field_counts": dict(sorted(global_missing_fields.items())),
        },
        "raw_responses": response_records,
        "league_results": league_results,
        "qualification": {
            "status": qualification_status,
            "canonical_ingestion": False,
            "training_enabled": False,
            "prediction_enabled": False,
            "timezone_verified": False,
            "timezone_contract_documented": True,
            "timezone_empirically_verified_for_all_rows": False,
            "provider_model_predictions_used": False,
            "reason": (
                "Candidate fixture discovery only. The provider OpenAPI documents API dates and times as UTC; "
                "cross-competition and date-boundary empirical checks remain incomplete. The source covers 15 "
                "domestic targets but not five cup/international targets. Provider model "
                "probabilities are excluded. Official schedule reconciliation and lifecycle/freshness checks are "
                "required before any canonical fixture use."
            ),
        },
        "known_limits": [
            "No-key API allowance is 25 requests/day per IP and 20/minute; this collector uses at most 15 calls with four-second spacing and no retries.",
            "The 25/day limit is per shared IP; other callers may reduce available headroom.",
            "The fixture payload exposes match_date and time but no provider-supplied kickoff_utc; normalized UTC is derived only under the documented API-wide UTC contract, while original values are preserved.",
            "The provider refreshes daily and does not provide live scores.",
            "The free tier is personal/research only; a public app/site/bot/channel requires the commercial plan.",
            "No player data or free per-match xG/shots/passes/possession/cards are provided.",
            "The provider's model_predictions values are preserved only in private raw responses and are never imported into model features.",
            "Five project targets are absent from the catalogue: three UEFA competitions, FIFA World Cup and AFCON.",
        ],
    }
    return report


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Football Charts fixture quarantine probe",
        "",
        f"- Retrieved: {report['retrieved_at_utc']}",
        f"- Status: **{report['qualification']['status']}**",
        f"- API key used: {report['source']['api_key_used']}",
        f"- Requests: {report['source']['requests_attempted']}/{report['source']['planned_requests_per_run']}",
        f"- Successful league responses: {summary['league_count_successful']}/{summary['league_count_requested']}",
        f"- Total fixtures: {summary['total_fixtures']}",
        f"- Fixtures in next seven source-calendar dates: {summary['fixtures_within_7_calendar_days']}",
        f"- Peak single-day count in the seven-date window: {summary['peak_single_day_count']}",
        f"- Dates with published fixtures in the seven-date window: {sum(count > 0 for count in summary['per_day_counts_next_7'].values())}/7",
        f"- Scheduled fixtures: {summary['scheduled_fixtures']}",
        f"- Duplicate fixture rows: {summary['duplicate_fixture_rows']}",
        f"- Provider-supplied kickoff_utc present: {summary['kickoff_utc_present_count']}",
        f"- Kickoff UTC derived under documented contract: {summary['kickoff_utc_derived_from_documented_contract_count']}",
        f"- Provider model predictions present (not used): {summary['model_predictions_present_count']}",
        "",
        "## Per-competition results",
        "",
        "| Target | API status | Fixtures | Scheduled | Next 7 dates | First date | Last date |",
        "|---|---|---:|---:|---:|---|---|",
    ]
    for code, result in report["league_results"].items():
        date_range = result.get("date_range", {})
        lines.append(
            f"| {result['target']} ({code}) | {result['request_status']} | "
            f"{result.get('matches_received', 0)} | {result.get('scheduled_fixtures', 0)} | "
            f"{result.get('fixtures_within_7_calendar_days', 0)} | "
            f"{date_range.get('first') or '—'} | {date_range.get('last') or '—'} |"
        )
    lines.extend(
        [
            "",
            "## Quality and operating boundary",
            "",
            "- Source match_date/time are retained unchanged; normalized kickoff UTC is derived under the provider's published UTC contract. Cross-competition empirical checks remain pending.",
            "- Provider model probabilities are not imported.",
            "- This is private quarantine collection only; no canonical ingestion, training or prediction.",
            "- The free tier is personal/research only, not for public apps/sites/bots/channels.",
            "- Fixture volume is descriptive only; no minimum daily or weekly fixture count is required.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--run-id")
    parser.add_argument("--source-controls")
    args = parser.parse_args()
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    report = probe_fixtures(
        output,
        run_id=args.run_id,
        source_controls_path=args.source_controls,
    )
    (output / "probe_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (output / "probe_report.md").write_text(render_markdown(report), encoding="utf-8")
    print(
        json.dumps(
            {
                "status": report["qualification"]["status"],
                "requests_attempted": report["source"]["request_count"]
                if "request_count" in report["source"]
                else report["source"].get("requests_attempted", 0),
                "fixtures": report["summary"]["total_fixtures"],
                "fixtures_within_7_calendar_days": report["summary"]["fixtures_within_7_calendar_days"],
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
