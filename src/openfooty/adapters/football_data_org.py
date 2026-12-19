"""Collect football-data.org fixtures, results and standings.

The free tier is request-limited, so collection is bounded by a local cap and
a documented inter-request gap. Raw responses and the normalized export are
retained before canonical promotion runs in a separate step.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

from ..provider_fixture_contract import (
    EXPORT_VERSION,
    canonical_status,
    clean,
    iso_now,
    parse_utc,
)
from ..source_control import require_source_operation, source_permission_snapshot

SOURCE_ID = "football-data-org"
API_ROOT = "https://api.football-data.org/v4"
CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "football_data_org_competitions.json"
PARSER_VERSION = "football-data-org-fixture-export-v1"
USER_AGENT = "OpenFooty-Data-Engine/0.1 football-data.org collector"
DEFAULT_MAX_REQUESTS = 18
MIN_REQUEST_INTERVAL_SECONDS = 6.1
TIMEOUT_SECONDS = 45


def _now() -> str:
    return iso_now()


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _read_config(path: str | Path = CONFIG_PATH) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("source_id") != SOURCE_ID:
        raise ValueError(f"{path} is not a football-data.org competition map")
    competitions = payload.get("competitions")
    if not isinstance(competitions, list) or not competitions:
        raise ValueError(f"{path} has no competitions")
    seen: set[str] = set()
    for row in competitions:
        if not isinstance(row, dict):
            raise ValueError("football-data.org competition entry must be an object")
        for field in ("code", "competition_id", "name"):
            if not clean(row.get(field)):
                raise ValueError(f"football-data.org competition entry is missing {field}")
        if row["code"] in seen:
            raise ValueError(f"Duplicate football-data.org competition code: {row['code']}")
        seen.add(row["code"])
    return payload


class RequestBudget:
    def __init__(
        self,
        *,
        maximum: int,
        token: str,
        opener: Callable[..., Any] = urllib.request.urlopen,
        sleeper: Callable[[float], None] = time.sleep,
        gap: float = MIN_REQUEST_INTERVAL_SECONDS,
    ):
        self.maximum = maximum
        self.token = token
        self.opener = opener
        self.sleeper = sleeper
        self.gap = gap
        self.requests = 0
        self.last_request_at: float | None = None
        self.responses: list[dict[str, Any]] = []
        self.stop_reason = ""

    def get(self, name: str, url: str, raw_dir: Path) -> dict[str, Any]:
        if self.requests >= self.maximum:
            raise RuntimeError(f"football-data.org local request cap reached: {self.maximum}")
        if self.last_request_at is not None and self.gap:
            delay = self.gap - (time.monotonic() - self.last_request_at)
            if delay > 0:
                self.sleeper(delay)
        self.last_request_at = time.monotonic()
        self.requests += 1
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/json",
                "User-Agent": USER_AGENT,
                "X-Auth-Token": self.token,
            },
        )
        status_code = None
        body = b""
        error = ""
        try:
            with self.opener(request, timeout=TIMEOUT_SECONDS) as response:
                status_code = getattr(response, "status", None) or response.getcode()
                body = response.read()
        except urllib.error.HTTPError as exc:
            status_code = exc.code
            body = exc.read()
            error = f"HTTP_{exc.code}"
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            error = type(exc).__name__
        raw_path = raw_dir / f"{name}.json"
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        raw_path.write_bytes(body)
        entry = {
            "name": name,
            "url": url,
            "http_status": status_code,
            "retrieved_at_utc": _now(),
            "body_bytes": len(body),
            "sha256": _sha256(body) if body else "",
            "raw_file": str(raw_path),
            "transport_error": error,
        }
        self.responses.append(entry)
        if status_code in {401, 402, 403, 429}:
            self.stop_reason = f"STOPPED_HTTP_{status_code}"
        if status_code != 200:
            raise RuntimeError(f"football-data.org returned HTTP {status_code} for {url}")
        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"football-data.org returned invalid JSON for {url}") from exc
        if not isinstance(payload, dict):
            raise RuntimeError(f"football-data.org response must be an object for {url}")
        return payload


def _season_id(competition_id: str, season_suffix: str) -> str:
    return f"{competition_id}:{season_suffix}"


def _match_source_url(competition_code: str, season_start_year: int) -> str:
    query = urllib.parse.urlencode({"season": season_start_year})
    return f"{API_ROOT}/competitions/{competition_code}/matches?{query}"


def _standings_source_url(competition_code: str, season_start_year: int) -> str:
    query = urllib.parse.urlencode({"season": season_start_year})
    return f"{API_ROOT}/competitions/{competition_code}/standings?{query}"


def normalize_match(
    row: dict[str, Any],
    *,
    competition: dict[str, Any],
    season_suffix: str,
    season_name: str,
    source_url: str,
    retrieved_at_utc: str,
) -> dict[str, Any]:
    utc = parse_utc(row.get("utcDate"))
    if not utc:
        raise ValueError(f"Match {row.get('id')} has no valid UTC kickoff")
    season = row.get("season") or {}
    home = row.get("homeTeam") or {}
    away = row.get("awayTeam") or {}
    full_time = ((row.get("score") or {}).get("fullTime") or {})
    half_time = ((row.get("score") or {}).get("halfTime") or {})
    matchday = row.get("matchday")
    return {
        "source_record_id": clean(row.get("id")),
        "competition_id": clean(competition.get("competition_id")),
        "season_id": _season_id(clean(competition.get("competition_id")), season_suffix),
        "competition_name": clean(competition.get("name")),
        "country": clean(competition.get("country")),
        "season_name": season_name,
        "season_start_date": clean(season.get("startDate"))[:10],
        "season_end_date": clean(season.get("endDate"))[:10],
        "kickoff_date": utc[:10],
        "kickoff_time_local": utc[11:16],
        "kickoff_timezone": "UTC",
        "home_team_id": clean(home.get("id")),
        "home_team": clean(home.get("name")),
        "away_team_id": clean(away.get("id")),
        "away_team": clean(away.get("name")),
        "status": canonical_status(row.get("status")),
        "home_score": full_time.get("home"),
        "away_score": full_time.get("away"),
        "half_time_home_score": half_time.get("home"),
        "half_time_away_score": half_time.get("away"),
        "venue": clean(row.get("venue")),
        "round": f"Matchday {matchday}" if matchday is not None else "",
        "source_url": source_url,
        "retrieved_at_utc": retrieved_at_utc,
    }


def normalize_standings(
    payload: dict[str, Any],
    *,
    competition: dict[str, Any],
    season_suffix: str,
    season_name: str,
    source_url: str,
    retrieved_at_utc: str,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for standing in payload.get("standings") or []:
        if not isinstance(standing, dict) or clean(standing.get("type")).upper() != "TOTAL":
            continue
        for entry in standing.get("table") or []:
            if not isinstance(entry, dict):
                continue
            team = entry.get("team") or {}
            rows.append({
                "source_record_id": f"{competition['code']}:{clean(team.get('id'))}",
                "competition_id": clean(competition.get("competition_id")),
                "season_id": _season_id(clean(competition.get("competition_id")), season_suffix),
                "season_name": season_name,
                "team_id": clean(team.get("id")),
                "team_name": clean(team.get("name")),
                "position": entry.get("position"),
                "played": entry.get("playedGames"),
                "won": entry.get("won"),
                "drawn": entry.get("draw"),
                "lost": entry.get("lost"),
                "goals_for": entry.get("goalsFor"),
                "goals_against": entry.get("goalsAgainst"),
                "goal_difference": entry.get("goalDifference"),
                "points": entry.get("points"),
                "ranking_method": "provider_table",
                "source_url": source_url,
                "retrieved_at_utc": retrieved_at_utc,
            })
    return rows


def collect(
    *,
    archive_dir: str | Path,
    export_path: str | Path,
    max_requests: int = DEFAULT_MAX_REQUESTS,
    token: str | None = None,
    opener: Callable[..., Any] = urllib.request.urlopen,
    sleeper: Callable[[float], None] = time.sleep,
    config_path: str | Path = CONFIG_PATH,
) -> dict[str, Any]:
    require_source_operation(SOURCE_ID, "collection")
    token = (token if token is not None else os.environ.get("FOOTBALL_DATA_API_TOKEN", "")).strip()
    if not token:
        report = {
            "source_id": SOURCE_ID,
            "status": "SKIPPED_SECRET_MISSING",
            "requests_attempted": 0,
            "errors": [{"error": "FOOTBALL_DATA_API_TOKEN is not configured"}],
        }
        archive = Path(archive_dir)
        archive.mkdir(parents=True, exist_ok=True)
        (archive / "collection_report.json").write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        return report
    config = _read_config(config_path)
    archive = Path(archive_dir)
    raw_dir = archive / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    budget = RequestBudget(maximum=max_requests, token=token, opener=opener, sleeper=sleeper)
    season_year = int(config.get("season_start_year") or 2026)
    season_suffix = clean(config.get("season_id")) or "2026-27"
    season_name = clean(config.get("season_name")) or "2026/27"
    observations: list[dict[str, Any]] = []
    standings: list[dict[str, Any]] = []
    competitions_seen: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    for competition in config["competitions"]:
        code = clean(competition.get("code"))
        try:
            match_url = _match_source_url(code, season_year)
            match_payload = budget.get(f"matches_{code}", match_url, raw_dir)
            matches = match_payload.get("matches") or []
            if not isinstance(matches, list):
                raise ValueError("matches payload is not a list")
            retrieved = budget.responses[-1]["retrieved_at_utc"]
            for match in matches:
                if isinstance(match, dict):
                    observations.append(normalize_match(
                        match,
                        competition=competition,
                        season_suffix=season_suffix,
                        season_name=season_name,
                        source_url=match_url,
                        retrieved_at_utc=retrieved,
                    ))
            competitions_seen.append({
                "code": code,
                "competition_id": competition.get("competition_id"),
                "matches": len(matches),
            })
            if budget.requests >= budget.maximum:
                errors.append({"competition": code, "error": "LOCAL_REQUEST_CAP_REACHED_BEFORE_STANDINGS"})
                continue
            standings_url = _standings_source_url(code, season_year)
            standings_payload = budget.get(f"standings_{code}", standings_url, raw_dir)
            standings_retrieved = budget.responses[-1]["retrieved_at_utc"]
            standings.extend(normalize_standings(
                standings_payload,
                competition=competition,
                season_suffix=season_suffix,
                season_name=season_name,
                source_url=standings_url,
                retrieved_at_utc=standings_retrieved,
            ))
        except Exception as exc:
            errors.append({"competition": code, "error": str(exc)})
            if budget.stop_reason or budget.requests >= budget.maximum:
                break
    export = {
        "export_version": EXPORT_VERSION,
        "source_id": SOURCE_ID,
        "generated_at_utc": _now(),
        "parser_version": PARSER_VERSION,
        "season_id": season_suffix,
        "season_name": season_name,
        "create_missing_fixtures": True,
        "observations": observations,
        "standings": standings,
        "competitions": competitions_seen,
        "source_permission": source_permission_snapshot(SOURCE_ID),
    }
    export_file = Path(export_path)
    export_file.parent.mkdir(parents=True, exist_ok=True)
    export_file.write_text(json.dumps(export, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    report = {
        "source_id": SOURCE_ID,
        "status": "COMPLETED" if observations and not errors else "PARTIAL" if observations else "FAILED",
        "requests_attempted": budget.requests,
        "request_cap": max_requests,
        "fixture_observations": len(observations),
        "standing_observations": len(standings),
        "competitions": competitions_seen,
        "errors": errors,
        "stop_reason": budget.stop_reason,
        "responses": budget.responses,
        "export": str(export_file),
        "export_sha256": _sha256(export_file.read_bytes()),
        "source_permission": source_permission_snapshot(SOURCE_ID),
    }
    (archive / "collection_report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-dir", default="data/quarantine/football-data-org")
    parser.add_argument("--export-path", default="data/quarantine/football-data-org/football_data_org_fixture_export.json")
    parser.add_argument("--max-requests", type=int, default=DEFAULT_MAX_REQUESTS)
    parser.add_argument("--config", default=str(CONFIG_PATH))
    args = parser.parse_args()
    report = collect(
        archive_dir=args.archive_dir,
        export_path=args.export_path,
        max_requests=args.max_requests,
        config_path=args.config,
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report.get("status") in {"COMPLETED", "PARTIAL", "SKIPPED_SECRET_MISSING"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
