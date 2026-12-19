"""Daily GOAL API multi-competition fixture capture; quarantine only."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import re
import time
import tomllib
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from . import source_control

BASE_URL = "https://api.goal-api.com/v1"
DEFAULT_DAYS = 7
MAX_DAYS = 7
DEFAULT_REQUEST_CAP = 220
REQUEST_GAP_SECONDS = 0.25
PAGE_SIZE = 100

def name_key(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.casefold()).split())

def search_text(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    return "".join(ch for ch in text if not unicodedata.combining(ch))

def load_target_definitions(path: str | Path | None = None) -> list[dict[str, str]]:
    target_path = Path(path) if path else Path(__file__).resolve().parents[2] / "config" / "target_competitions.toml"
    with target_path.open("rb") as handle:
        rows = tomllib.load(handle).get("competitions", [])
    return [{"competition_id": str(r["competition_id"]), "name": str(r["name"]),
             "region": str(r["region"]), "season_id": str(r["season_id"]),
             "aliases": [str(a) for a in r.get("aliases", [])],
             "region_aliases": [str(a) for a in r.get("region_aliases", [])]} for r in rows]

def _country(row: dict[str, Any]) -> str:
    country = row.get("country")
    if isinstance(country, dict):
        country = country.get("name")
    return str(row.get("countryName") or row.get("country_name") or country or "")

def resolve_league(payload: dict[str, Any], target: dict[str, str]) -> tuple[str | None, str]:
    rows = payload.get("data")
    if not isinstance(rows, list):
        return None, "INVALID_LEAGUE_RESPONSE_SHAPE"
    names = {name_key(target["name"]), *(name_key(a) for a in target.get("aliases", []))}
    exact = [r for r in rows if isinstance(r, dict) and name_key(r.get("name")) in names]
    if not exact:
        return None, "NO_EXACT_COMPETITION_NAME"
    regions = {name_key(target["region"]), *(name_key(a) for a in target.get("region_aliases", []))}
    matching = [r for r in exact if name_key(_country(r)) in regions]
    if len(matching) == 1:
        league_id = str(matching[0].get("id") or "").strip()
        return (league_id, "EXACT_NAME_AND_REGION") if league_id else (None, "MISSING_PROVIDER_LEAGUE_ID")
    if len(matching) > 1:
        return None, "AMBIGUOUS_EXACT_NAME_AND_REGION"
    return None, "REGION_NOT_CONFIRMED" if len(exact) == 1 else "AMBIGUOUS_EXACT_COMPETITION_NAME"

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

def _team(value: Any, fallback_id: Any = None, fallback_name: Any = None) -> tuple[str | None, str | None]:
    if isinstance(value, dict):
        team_id, name = value.get("id"), value.get("name")
    else:
        team_id, name = fallback_id, fallback_name if value is None else value
    return (str(team_id) if team_id is not None else None, str(name) if name is not None else None)

def normalize_fixture(
    row: dict[str, Any],
    target: dict[str, str],
    league_id: str,
    query_date: str,
    *,
    source_url: str = "",
    retrieved_at_utc: str = "",
) -> dict[str, Any]:
    home_id, home_name = _team(row.get("homeTeam") or row.get("home_team"), row.get("homeTeamId"), row.get("homeTeamName"))
    away_id, away_name = _team(row.get("awayTeam") or row.get("away_team"), row.get("awayTeamId"), row.get("awayTeamName"))
    kickoff_raw = row.get("kickoffUtc") or row.get("kickoff_utc")
    kickoff = parse_utc(kickoff_raw)
    fixture_id = row.get("id") or row.get("matchId") or row.get("fixture_id")
    status = row.get("matchStatus") or row.get("status")
    missing = [k for k, v in (("provider_fixture_id", fixture_id), ("home_team_id", home_id),
        ("home_team_name", home_name), ("away_team_id", away_id), ("away_team_name", away_name),
        ("kickoffUtc", kickoff), ("status", status)) if v is None or v == ""]
    return {"provider": "goal_api", "target_competition_id": target["competition_id"],
        "target_competition_name": target["name"], "target_region": target["region"],
        "target_season_id": target["season_id"], "provider_league_id": league_id,
        "provider_fixture_id": str(fixture_id) if fixture_id is not None else None,
        "home_team_id": home_id, "home_team_name": home_name, "away_team_id": away_id,
        "away_team_name": away_name, "kickoff_utc_raw": kickoff_raw,
        "kickoff_utc_valid": kickoff is not None,
        "kickoff_utc": kickoff.isoformat().replace("+00:00", "Z") if kickoff else None,
        "query_date_utc": query_date,
        "query_date_matches_kickoff_utc": bool(kickoff and kickoff.date().isoformat() == query_date),
        "status_raw": status, "active_scheduled_candidate": name_key(status) in
        {"scheduled", "not started", "notstarted", "not started yet"},
        "missing_required_fields": missing, "provider_season_id": row.get("seasonId") or row.get("season_id"),
        "source_url": source_url, "retrieved_at_utc": retrieved_at_utc}

class GoalClient:
    def __init__(self, api_key: str, output: Path, cap: int, opener: Callable[..., Any] | None = None,
                 sleep: Callable[[float], None] = time.sleep, gap: float = REQUEST_GAP_SECONDS):
        self.api_key, self.cap, self.opener, self.sleep, self.gap = api_key, cap, opener or urllib.request.urlopen, sleep, gap
        self.requests, self.last_request_at, self.stopped, self.stop_reason = 0, 0.0, False, None
        self.raw_dir = output / "raw"
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.manifest: list[dict[str, Any]] = []

    def get_json(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any] | None:
        if self.requests >= self.cap:
            self.stopped, self.stop_reason = True, "LOCAL_REQUEST_CAP"
            return None
        wait = self.gap - (time.monotonic() - self.last_request_at)
        if self.requests and wait > 0:
            self.sleep(wait)
        query = urllib.parse.urlencode(params or {})
        url = f"{BASE_URL}{path}" + (f"?{query}" if query else "")
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json", "User-Agent": "OpenFooty-Data-Engine/0.1"})
        self.requests += 1
        self.last_request_at = time.monotonic()
        try:
            response = self.opener(req, timeout=25)
            status = getattr(response, "status", 200)
            headers = {str(k).lower(): v for k, v in dict(getattr(response, "headers", {})).items()}
            body = response.read()
        except urllib.error.HTTPError as exc:
            status, headers, body = exc.code, {str(k).lower(): v for k, v in dict(exc.headers or {}).items()}, exc.read()
        except Exception as exc:
            self.manifest.append({"request_number": self.requests, "path": path,
                "error_type": type(exc).__name__, "error": str(exc)[:250]})
            self.stopped, self.stop_reason = True, "NETWORK_ERROR"
            return None
        digest = hashlib.sha256(body).hexdigest()
        filename = f"{self.requests:03d}_{digest[:12]}.json"
        (self.raw_dir / filename).write_bytes(body)
        self.manifest.append({"request_number": self.requests, "path": path, "http_status": status,
            "raw_file": f"raw/{filename}", "response_sha256": digest,
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "rate_limit_limit": headers.get("x-ratelimit-limit"),
            "rate_limit_remaining": headers.get("x-ratelimit-remaining"),
            "rate_limit_reset": headers.get("x-ratelimit-reset")})
        if status in {401, 403, 429} or not 200 <= status < 300:
            self.stopped, self.stop_reason = True, f"HTTP_{status}"
            return None
        try:
            result = json.loads(body)
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.stopped, self.stop_reason = True, "INVALID_JSON"
            return None
        if not isinstance(result, dict):
            self.stopped, self.stop_reason = True, "INVALID_JSON_OBJECT"
            return None
        return result

def collect(api_key: str | None, output_dir: str | Path, *, start_date: date | None = None,
            days: int = DEFAULT_DAYS, request_cap: int = DEFAULT_REQUEST_CAP,
            targets_path: str | Path | None = None, opener: Callable[..., Any] | None = None,
            sleep: Callable[[float], None] = time.sleep) -> dict[str, Any]:
    if not 1 <= days <= MAX_DAYS:
        raise ValueError(f"days must be between 1 and {MAX_DAYS}")
    if not 1 <= request_cap <= 250:
        raise ValueError("request_cap must be between 1 and 250")
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    targets = load_target_definitions(targets_path)
    start = start_date or datetime.now(timezone.utc).date()
    report = {"schema_version": 1, "provider": "GOAL API",
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "window_start_date_utc": start.isoformat(),
        "window_end_date_utc_inclusive": (start + timedelta(days=days)).isoformat(),
        "lookahead_days_after_start": days, "configured_target_competitions": len(targets),
        "status": "SKIPPED_MISSING_API_KEY" if not api_key else "RUNNING",
        "request_cap": request_cap, "requests_attempted": 0, "competitions": [],
        "fixture_observations": [], "request_manifest": [], "stop_reason": None,
        "decision": {"storage": "QUARANTINE_ONLY", "canonical_ingestion": False,
            "provider_promotion": False, "training": False, "prediction_use": False}}
    if not api_key:
        report["limitations"] = ["GOAL_API_KEY is not configured; no network requests were made."]
        return report
    try:
        source_control.require_source_operation("goal-api", "technical_evaluation")
    except source_control.SourceControlError as exc:
        report["status"] = getattr(exc, "status", "SKIPPED_SOURCE_CONTROL") or "SKIPPED_SOURCE_CONTROL"
        report["stop_reason"] = str(exc)
        report["limitations"] = [
            "GOAL API is not approved for quarantine technical evaluation in the authoritative source registry."
        ]
        return report
    client = GoalClient(api_key, output, request_cap, opener=opener, sleep=sleep)
    seen_ids: set[str] = set()
    for target in targets:
        if client.stopped:
            break
        payload = client.get_json("/leagues", {"search": search_text(target["name"])})
        if payload is None:
            break
        league_id, resolution = resolve_league(payload, target)
        comp = {**target, "provider_league_id": league_id, "league_resolution_status": resolution,
            "date_coverage": [], "fixture_observations": 0}
        report["competitions"].append(comp)
        if not league_id:
            comp["status"] = "UNRESOLVED"
            continue
        comp["status"] = "COLLECTING"
        for offset in range(days + 1):
            if client.stopped:
                break
            day = (start + timedelta(days=offset)).isoformat()
            page_offset, complete = 0, False
            while not client.stopped:
                page = client.get_json(f"/fixtures/date/{day}",
                    {"leagueId": league_id, "limit": PAGE_SIZE, "offset": page_offset})
                if page is None:
                    break
                rows = page.get("data")
                if not isinstance(rows, list):
                    client.stopped, client.stop_reason = True, "INVALID_FIXTURE_RESPONSE_SHAPE"
                    break
                for row in rows:
                    if not isinstance(row, dict):
                        continue
                    item = normalize_fixture(
                        row,
                        target,
                        league_id,
                        day,
                        source_url=(
                            f"{BASE_URL}/fixtures/date/{day}?leagueId={league_id}"
                            f"&limit={PAGE_SIZE}&offset={page_offset}"
                        ),
                        retrieved_at_utc=str(client.manifest[-1].get("retrieved_at_utc") or ""),
                    )
                    fid = item["provider_fixture_id"]
                    item["duplicate_provider_fixture_id"] = bool(fid and fid in seen_ids)
                    if fid:
                        seen_ids.add(fid)
                    report["fixture_observations"].append(item)
                    comp["fixture_observations"] += 1
                pagination = page.get("pagination")
                if not isinstance(pagination, dict) or not isinstance(pagination.get("hasMore"), bool):
                    client.stopped, client.stop_reason = True, "PAGINATION_METADATA_MISSING"
                    break
                if not pagination["hasMore"]:
                    complete = True
                    break
                limit = pagination.get("limit")
                limit = limit if isinstance(limit, int) and limit > 0 else PAGE_SIZE
                current = pagination.get("offset")
                current = current if isinstance(current, int) else page_offset
                next_offset = current + limit
                if next_offset <= page_offset:
                    client.stopped, client.stop_reason = True, "INVALID_PAGINATION_PROGRESS"
                    break
                page_offset = next_offset
            comp["date_coverage"].append({"date_utc": day,
                "status": "COMPLETE" if complete else "INCOMPLETE",
                "pages": page_offset // PAGE_SIZE + 1})
        if client.stopped:
            comp["status"] = "PARTIAL"
        elif all(x["status"] == "COMPLETE" for x in comp["date_coverage"]):
            comp["status"] = "COMPLETE"
    report["requests_attempted"], report["request_manifest"] = client.requests, client.manifest
    report["stop_reason"] = client.stop_reason
    rows = report["fixture_observations"]
    report["summary"] = {
        "resolved_competitions": sum(bool(x.get("provider_league_id")) for x in report["competitions"]),
        "unresolved_competitions": sum(not x.get("provider_league_id") for x in report["competitions"]),
        "complete_competitions": sum(x.get("status") == "COMPLETE" for x in report["competitions"]),
        "partial_competitions": sum(x.get("status") == "PARTIAL" for x in report["competitions"]),
        "fixture_observations": len(rows),
        "unique_provider_fixture_ids": len({x["provider_fixture_id"] for x in rows if x.get("provider_fixture_id")}),
        "duplicate_provider_fixture_id_observations": sum(bool(x.get("duplicate_provider_fixture_id")) for x in rows),
        "missing_required_field_observations": sum(bool(x.get("missing_required_fields")) for x in rows),
        "invalid_or_non_utc_kickoff_observations": sum(not x.get("kickoff_utc_valid") for x in rows),
        "query_date_mismatch_observations": sum(not x.get("query_date_matches_kickoff_utc") for x in rows),
        "scheduled_status_observations": sum(bool(x.get("active_scheduled_candidate")) for x in rows),
        "status_counts": dict(sorted(Counter(str(x.get("status_raw")) for x in rows).items())),
        "incomplete_date_queries": sum(y["status"] != "COMPLETE" for x in report["competitions"] for y in x.get("date_coverage", []))}
    credential_status = {
        "HTTP_401": "BLOCKED_INVALID_CREDENTIAL",
        "HTTP_403": "BLOCKED_ACCESS_DENIED",
        "HTTP_429": "BLOCKED_QUOTA_EXHAUSTED",
    }.get(str(client.stop_reason or ""))
    if credential_status:
        report["status"] = credential_status
    elif client.stopped:
        report["status"] = "STOPPED"
    elif report["summary"]["unresolved_competitions"] or report["summary"]["incomplete_date_queries"]:
        report["status"] = "PARTIAL"
    else:
        report["status"] = "COMPLETED"
    report["limitations"] = [
        "All observations are technical source evidence and remain quarantined.",
        "Provider-native league, fixture, team and season IDs are preserved; no canonical mapping is assigned.",
        "An unresolved competition or incomplete date query is not evidence that no fixtures exist.",
        "Scheduled status is a provider observation, not proof of official fixture confirmation.",
        "This collector makes no legal, rights, publication, accuracy or source-independence determination.",
        "No canonical ingestion, provider promotion, training or prediction use occurs."]
    return report

def render_markdown(report: dict[str, Any]) -> str:
    s = report.get("summary", {})
    lines = ["# GOAL API multi-competition fixture capture", "",
        f"- Status: **{report['status']}**",
        f"- Window: {report['window_start_date_utc']} through {report['window_end_date_utc_inclusive']} UTC",
        f"- Requests: {report['requests_attempted']}/{report['request_cap']}",
        f"- Configured competitions: {report['configured_target_competitions']}",
        f"- Resolved competitions: {s.get('resolved_competitions', 0)}",
        f"- Fixture observations: {s.get('fixture_observations', 0)}",
        f"- Duplicate provider fixture IDs: {s.get('duplicate_provider_fixture_id_observations', 0)}",
        f"- Invalid/non-UTC kickoffs: {s.get('invalid_or_non_utc_kickoff_observations', 0)}",
        f"- Incomplete date queries: {s.get('incomplete_date_queries', 0)}", "",
        "| Target competition | Region | Resolution | Collection | Fixtures |",
        "|---|---|---|---|---:|"]
    for x in report.get("competitions", []):
        lines.append(f"| {x['name']} | {x['region']} | {x['league_resolution_status']} | {x.get('status', 'NOT_ATTEMPTED')} | {x.get('fixture_observations', 0)} |")
    lines += ["", "Raw response bodies and SHA-256 hashes are retained in the workflow artifact.",
        "All observations remain quarantine-only; this capture does not promote the provider or activate predictions.", ""]
    lines.extend(f"- {x}" for x in report.get("limitations", []))
    return "\n".join(lines) + "\n"

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="data/goal_api_trials/multi_competition")
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS)
    parser.add_argument("--request-cap", type=int, default=DEFAULT_REQUEST_CAP)
    parser.add_argument("--start-date", help="UTC YYYY-MM-DD; defaults to today's UTC date")
    parser.add_argument("--targets")
    args = parser.parse_args()
    start = date.fromisoformat(args.start_date) if args.start_date else None
    report = collect(os.environ.get("GOAL_API_KEY"), args.output_dir, start_date=start,
        days=args.days, request_cap=args.request_cap, targets_path=args.targets)
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "report.md").write_text(render_markdown(report), encoding="utf-8")
    print(json.dumps({"status": report["status"], "requests_attempted": report["requests_attempted"],
        "summary": report.get("summary"), "stop_reason": report.get("stop_reason")}, indent=2))

if __name__ == "__main__":
    main()
