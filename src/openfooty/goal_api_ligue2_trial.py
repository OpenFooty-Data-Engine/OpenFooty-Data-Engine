"""Bounded GOAL API Ligue 2 future-fixture technical trial; quarantine only."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

BASE_URL = "https://api.goal-api.com/v1"
COMPETITION = "Ligue 2"
COUNTRY = "France"
DEFAULT_DAYS = 10
MAX_DAYS = 14
MAX_REQUESTS = 20
REQUEST_GAP_SECONDS = 0.25


def normalize(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.casefold()).split())


def resolve_ligue2_league(payload: dict[str, Any]) -> tuple[str | None, str]:
    data = payload.get("data")
    if not isinstance(data, list):
        return None, "INVALID_LEAGUE_RESPONSE_SHAPE"
    exact = [row for row in data if isinstance(row, dict) and normalize(row.get("name")) == "ligue 2"]
    def country(row: dict[str, Any]) -> str:
        value = row.get("country")
        if isinstance(value, dict):
            value = value.get("name")
        return normalize(row.get("countryName") or row.get("country_name") or value)
    french = [row for row in exact if country(row) == "france"]
    candidates = french if french else exact
    if len(candidates) != 1:
        return None, "NO_EXACT_LEAGUE_MATCH" if not candidates else "AMBIGUOUS_EXACT_LEAGUE_MATCH"
    league_id = str(candidates[0].get("id") or "").strip()
    return (league_id, "EXACT_NAME_AND_COUNTRY") if league_id else (None, "MISSING_LEAGUE_ID")


def parse_utc(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
        return None
    return parsed.astimezone(timezone.utc)


def _team_fields(value: Any) -> tuple[str | None, str | None]:
    if isinstance(value, dict):
        return (str(value.get("id")) if value.get("id") is not None else None,
                str(value.get("name")) if value.get("name") is not None else None)
    return None, str(value) if value is not None else None


def parse_fixture(row: dict[str, Any], query_date: str) -> dict[str, Any]:
    home = row.get("homeTeam") or row.get("home_team") or {
        "id": row.get("homeTeamId"), "name": row.get("homeTeamName")}
    away = row.get("awayTeam") or row.get("away_team") or {
        "id": row.get("awayTeamId"), "name": row.get("awayTeamName")}
    home_id, home_name = _team_fields(home)
    away_id, away_name = _team_fields(away)
    kickoff_raw = row.get("kickoffUtc") or row.get("kickoff_utc")
    kickoff = parse_utc(kickoff_raw)
    fixture_id = row.get("id") or row.get("matchId") or row.get("fixture_id")
    status = row.get("matchStatus") or row.get("status")
    missing = [name for name, value in (
        ("fixture_id", fixture_id), ("home_team_id", home_id), ("home_team_name", home_name),
        ("away_team_id", away_id), ("away_team_name", away_name), ("kickoffUtc", kickoff)
    ) if value is None or value == ""]
    status_norm = normalize(status)
    return {
        "provider_fixture_id": str(fixture_id) if fixture_id is not None else None,
        "home_team_id": home_id, "home_team_name": home_name,
        "away_team_id": away_id, "away_team_name": away_name,
        "kickoff_utc_raw": kickoff_raw,
        "kickoff_utc_valid": kickoff is not None,
        "kickoff_utc": kickoff.isoformat().replace("+00:00", "Z") if kickoff else None,
        "query_date_utc": query_date,
        "query_date_matches_kickoff_utc": bool(kickoff and kickoff.date().isoformat() == query_date),
        "status_raw": status,
        "active_scheduled_candidate": status_norm in {"scheduled", "not started", "notstarted", "not started yet"},
        "missing_required_fields": missing,
        "rodez_reims_pair_candidate": "rodez" in normalize(home_name) and "reims" in normalize(away_name),
    }


class TrialClient:
    def __init__(self, api_key: str, output_dir: Path, *, max_requests: int = MAX_REQUESTS,
                 opener: Callable[..., Any] | None = None, sleep: Callable[[float], None] = time.sleep,
                 gap_seconds: float = REQUEST_GAP_SECONDS):
        self.api_key, self.max_requests = api_key, max_requests
        self.opener, self.sleep, self.gap_seconds = opener or urllib.request.urlopen, sleep, gap_seconds
        self.requests, self.last_request_at = 0, 0.0
        self.raw_dir = output_dir / "raw"
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.manifest: list[dict[str, Any]] = []
        self.stopped, self.stop_reason = False, None

    def get_json(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any] | None:
        if self.requests >= self.max_requests:
            self.stopped, self.stop_reason = True, "LOCAL_REQUEST_CAP"
            return None
        wait = self.gap_seconds - (time.monotonic() - self.last_request_at)
        if self.requests and wait > 0:
            self.sleep(wait)
        query = urllib.parse.urlencode(params or {})
        url = f"{BASE_URL}{path}" + (f"?{query}" if query else "")
        request = urllib.request.Request(url, headers={
            "Authorization": f"Bearer {self.api_key}", "Accept": "application/json"})
        self.requests += 1
        self.last_request_at = time.monotonic()
        try:
            response = self.opener(request, timeout=20)
            status = getattr(response, "status", 200)
            headers = {str(k).lower(): v for k, v in dict(getattr(response, "headers", {})).items()}
            body = response.read()
        except urllib.error.HTTPError as exc:
            status = exc.code
            headers = {str(k).lower(): v for k, v in dict(exc.headers or {}).items()}
            body = exc.read()
        except Exception as exc:
            self.manifest.append({"request_number": self.requests, "path": path,
                                  "error_type": type(exc).__name__, "error": str(exc)[:300]})
            self.stopped, self.stop_reason = True, "NETWORK_ERROR"
            return None
        digest = hashlib.sha256(body).hexdigest()
        raw_name = f"{self.requests:03d}_{digest[:12]}.json"
        (self.raw_dir / raw_name).write_bytes(body)
        self.manifest.append({
            "request_number": self.requests, "path": path, "http_status": status,
            "raw_file": f"raw/{raw_name}", "response_sha256": digest,
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "rate_limit_limit": headers.get("x-ratelimit-limit"),
            "rate_limit_remaining": headers.get("x-ratelimit-remaining"),
            "rate_limit_reset": headers.get("x-ratelimit-reset"),
        })
        if status in {401, 403, 429} or not 200 <= status < 300:
            self.stopped, self.stop_reason = True, f"HTTP_{status}"
            return None
        try:
            return json.loads(body)
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.stopped, self.stop_reason = True, "INVALID_JSON"
            return None


def run_trial(api_key: str | None, output_dir: str | Path, *, start_date: date | None = None,
              days: int = DEFAULT_DAYS, opener: Callable[..., Any] | None = None,
              sleep: Callable[[float], None] = time.sleep, max_requests: int = MAX_REQUESTS) -> dict[str, Any]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    start = start_date or datetime.now(timezone.utc).date()
    if not 1 <= days <= MAX_DAYS:
        raise ValueError(f"days must be between 1 and {MAX_DAYS}")
    report: dict[str, Any] = {
        "schema_version": 1, "provider": "GOAL API", "competition": COMPETITION, "country": COUNTRY,
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "window_start_date_utc": start.isoformat(),
        "window_end_date_utc_exclusive": (start + timedelta(days=days)).isoformat(),
        "status": "SKIPPED_MISSING_API_KEY" if not api_key else "RUNNING",
        "requests_attempted": 0, "request_cap": max_requests,
        "league_resolution_status": "NOT_ATTEMPTED", "provider_league_id": None,
        "fixture_observations": [], "request_manifest": [], "stop_reason": None,
        "promotion": {"canonical_ingestion": False, "provider_priority_change": False,
                      "independent_corroboration_credit": False, "prediction_use": False},
    }
    if not api_key:
        report["limitations"] = ["GOAL_API_KEY is not configured; no live API requests were made."]
        return report

    client = TrialClient(api_key, output, max_requests=max_requests, opener=opener, sleep=sleep)
    league_payload = client.get_json("/leagues", {"search": COMPETITION})
    if league_payload is None:
        report["status"], report["stop_reason"] = "STOPPED", client.stop_reason
    else:
        league_id, resolution = resolve_ligue2_league(league_payload)
        report["league_resolution_status"], report["provider_league_id"] = resolution, league_id
        if not league_id:
            report["status"] = "UNRESOLVED_LEAGUE"
        else:
            seen_ids = set()
            for day_offset in range(days):
                query_date = (start + timedelta(days=day_offset)).isoformat()
                page_offset = 0
                while True:
                    payload = client.get_json(f"/fixtures/date/{query_date}",
                                              {"leagueId": league_id, "limit": 100, "offset": page_offset})
                    if payload is None:
                        break
                    rows = payload.get("data")
                    if not isinstance(rows, list):
                        client.stopped, client.stop_reason = True, "INVALID_FIXTURE_RESPONSE_SHAPE"
                        break
                    for row in rows:
                        if not isinstance(row, dict):
                            continue
                        parsed = parse_fixture(row, query_date)
                        fixture_id = parsed["provider_fixture_id"]
                        parsed["duplicate_provider_fixture_id"] = bool(fixture_id and fixture_id in seen_ids)
                        if fixture_id:
                            seen_ids.add(fixture_id)
                        report["fixture_observations"].append(parsed)
                    pagination = payload.get("pagination") or {}
                    if not pagination.get("hasMore"):
                        break
                    page_offset = int(pagination.get("offset", page_offset)) + int(pagination.get("limit", 100))
                if client.stopped:
                    break
            report["status"], report["stop_reason"] = ("STOPPED" if client.stopped else "COMPLETED"), client.stop_reason

    report["requests_attempted"], report["request_manifest"] = client.requests, client.manifest
    observations = report["fixture_observations"]
    report["summary"] = {
        "fixture_observations": len(observations),
        "unique_provider_fixture_ids": len({x["provider_fixture_id"] for x in observations if x["provider_fixture_id"]}),
        "duplicate_provider_fixture_id_observations": sum(x["duplicate_provider_fixture_id"] for x in observations),
        "missing_required_field_observations": sum(bool(x["missing_required_fields"]) for x in observations),
        "invalid_or_non_utc_kickoff_observations": sum(not x["kickoff_utc_valid"] for x in observations),
        "query_date_mismatch_observations": sum(not x["query_date_matches_kickoff_utc"] for x in observations),
        "rodez_reims_pair_candidate_observed": any(x["rodez_reims_pair_candidate"] for x in observations),
        "status_counts": dict(sorted(Counter(str(x["status_raw"]) for x in observations).items())),
    }
    report["limitations"] = [
        "One competition only: Ligue 2, France. This does not qualify GOAL API across all 20 targets.",
        "Provider team and fixture IDs remain provider-native; no canonical mapping is assigned.",
        "Rodez–Reims detection is a candidate name-pair observation only, not canonical fixture identity approval.",
        "Upstream data lineage and independence from existing providers are not established.",
        "No canonical ingestion, provider promotion, training or prediction use is authorized.",
    ]
    return report


def render_markdown(report: dict[str, Any]) -> str:
    summary = report.get("summary", {})
    lines = [
        "# GOAL API Ligue 2 fixture trial", "",
        f"- Status: {report['status']}",
        f"- Window: {report['window_start_date_utc']} to {report['window_end_date_utc_exclusive']} (end-exclusive)",
        f"- Requests: {report['requests_attempted']}/{report['request_cap']}",
        f"- League resolution: {report['league_resolution_status']}",
        f"- Fixture observations: {summary.get('fixture_observations', 0)}",
        f"- Unique provider fixture IDs: {summary.get('unique_provider_fixture_ids', 0)}",
        f"- Rodez–Reims candidate observed: {summary.get('rodez_reims_pair_candidate_observed', False)}",
        "", "This is a single-competition technical trial. No canonical IDs, source promotion, "
        "independent-corroboration credit or prediction use is granted.", "",
    ]
    for limitation in report.get("limitations", []):
        lines.append(f"- {limitation}")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="data/goal_api_trials/ligue2")
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS)
    parser.add_argument("--start-date", help="UTC YYYY-MM-DD; defaults to today's UTC date")
    args = parser.parse_args()
    start = date.fromisoformat(args.start_date) if args.start_date else None
    report = run_trial(os.environ.get("GOAL_API_KEY"), args.output_dir, start_date=start, days=args.days)
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "report.md").write_text(render_markdown(report), encoding="utf-8")
    print(json.dumps({"status": report["status"], "requests_attempted": report["requests_attempted"],
                      "summary": report.get("summary"), "stop_reason": report.get("stop_reason")}, indent=2))


if __name__ == "__main__":
    main()
