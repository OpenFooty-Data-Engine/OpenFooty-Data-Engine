"""Collect TheSportsDB fixtures, results and tables with the shared free key.

The shared key is rate-limited and does not provide an SLA. Collection is
bounded, raw responses are retained, and canonical promotion is separate.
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
    score,
)
from ..source_control import require_source_operation, source_permission_snapshot

SOURCE_ID = "thesportsdb"
API_ROOT = "https://www.thesportsdb.com/api/v1/json"
CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "thesportsdb_competitions.json"
PARSER_VERSION = "thesportsdb-fixture-export-v1"
USER_AGENT = "OpenFooty-Data-Engine/0.1 TheSportsDB collector"
DEFAULT_MAX_REQUESTS = 20
MIN_REQUEST_INTERVAL_SECONDS = 3.0
TIMEOUT_SECONDS = 45


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _read_config(path: str | Path = CONFIG_PATH) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("source_id") != SOURCE_ID:
        raise ValueError(f"{path} is not a TheSportsDB configuration")
    competitions = payload.get("competitions")
    if not isinstance(competitions, list) or not competitions:
        raise ValueError(f"{path} has no competitions")
    seen: set[str] = set()
    for row in competitions:
        if not isinstance(row, dict):
            raise ValueError("TheSportsDB competition entry must be an object")
        for field in ("league_id", "competition_id", "name"):
            if not clean(row.get(field)):
                raise ValueError(f"TheSportsDB competition entry is missing {field}")
        if row["league_id"] in seen:
            raise ValueError(f"Duplicate TheSportsDB league ID: {row['league_id']}")
        seen.add(row["league_id"])
    return payload


class RequestBudget:
    def __init__(
        self,
        *,
        maximum: int,
        api_key: str,
        opener: Callable[..., Any] = urllib.request.urlopen,
        sleeper: Callable[[float], None] = time.sleep,
        gap: float = MIN_REQUEST_INTERVAL_SECONDS,
    ):
        self.maximum = maximum
        self.api_key = api_key
        self.opener = opener
        self.sleeper = sleeper
        self.gap = gap
        self.requests = 0
        self.last_request_at: float | None = None
        self.responses: list[dict[str, Any]] = []
        self.stop_reason = ""

    def get(self, name: str, url: str, raw_dir: Path) -> dict[str, Any]:
        if self.requests >= self.maximum:
            raise RuntimeError(f"TheSportsDB local request cap reached: {self.maximum}")
        if self.last_request_at is not None and self.gap:
            delay = self.gap - (time.monotonic() - self.last_request_at)
            if delay > 0:
                self.sleeper(delay)
        self.last_request_at = time.monotonic()
        self.requests += 1
        request = urllib.request.Request(url, headers={
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        })
        status_code = None
        body = b""
        try:
            with self.opener(request, timeout=TIMEOUT_SECONDS) as response:
                status_code = getattr(response, "status", None) or response.getcode()
                body = response.read()
        except urllib.error.HTTPError as exc:
            status_code = exc.code
            body = exc.read()
            raw_path = raw_dir / f"{name}.error.json"
            raw_path.parent.mkdir(parents=True, exist_ok=True)
            raw_path.write_bytes(body)
            if status_code in {401, 402, 403, 429}:
                self.stop_reason = f"STOPPED_HTTP_{status_code}"
            raise RuntimeError(f"TheSportsDB returned HTTP {exc.code} for {name}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise RuntimeError(f"TheSportsDB request failed for {name}: {exc}") from exc
        if status_code != 200:
            raise RuntimeError(f"TheSportsDB returned HTTP {status_code} for {name}")
        raw_path = raw_dir / f"{name}.json"
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        raw_path.write_bytes(body)
        entry = {
            "name": name,
            "url": url,
            "http_status": status_code,
            "retrieved_at_utc": iso_now(),
            "body_bytes": len(body),
            "sha256": _sha256(body),
            "raw_file": str(raw_path),
        }
        self.responses.append(entry)
        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"TheSportsDB returned invalid JSON for {name}") from exc
        if not isinstance(payload, dict):
            raise RuntimeError(f"TheSportsDB response must be an object for {name}")
        return payload


def _event_url(league_id: str, season: str, api_key: str) -> str:
    return f"{API_ROOT}/{api_key}/eventsseason.php?" + urllib.parse.urlencode({
        "id": league_id,
        "s": season,
    })


def _table_url(league_id: str, season: str, api_key: str) -> str:
    return f"{API_ROOT}/{api_key}/lookuptable.php?" + urllib.parse.urlencode({
        "l": league_id,
        "s": season,
    })


def normalize_event(
    row: dict[str, Any],
    *,
    competition: dict[str, Any],
    season_suffix: str,
    season_name: str,
    source_url: str,
    retrieved_at_utc: str,
) -> dict[str, Any]:
    date = clean(row.get("dateEvent"))
    if len(date) < 10:
        raise ValueError(f"TheSportsDB event {row.get('idEvent')} has no dateEvent")
    raw_timestamp = clean(row.get("strTimestamp"))
    timestamp = parse_utc(raw_timestamp)
    if timestamp:
        kickoff_date = timestamp[:10]
        kickoff_time = timestamp[11:16]
    elif raw_timestamp:
        # TheSportsDB documents strTimestamp as UTC even when it omits the offset.
        kickoff_date = raw_timestamp[:10]
        kickoff_time = raw_timestamp[11:16]
    else:
        kickoff_date = date[:10]
        kickoff_time = clean(row.get("strTime"))[:5]
    home_score = score(row.get("intHomeScore"))
    away_score = score(row.get("intAwayScore"))
    round_value = clean(row.get("intRound"))
    return {
        "source_record_id": clean(row.get("idEvent")),
        "competition_id": clean(competition.get("competition_id")),
        "season_id": f"{clean(competition.get('competition_id'))}:{season_suffix}",
        "competition_name": clean(competition.get("name")),
        "country": clean(competition.get("country")),
        "season_name": season_name,
        "season_start_date": "",
        "season_end_date": "",
        "kickoff_date": kickoff_date,
        "kickoff_time_local": kickoff_time,
        "kickoff_timezone": "UTC" if (timestamp or raw_timestamp) else "",
        "home_team_id": clean(row.get("idHomeTeam")),
        "home_team": clean(row.get("strHomeTeam")),
        "away_team_id": clean(row.get("idAwayTeam")),
        "away_team": clean(row.get("strAwayTeam")),
        "status": canonical_status(row.get("strStatus")),
        "home_score": home_score,
        "away_score": away_score,
        "half_time_home_score": None,
        "half_time_away_score": None,
        "venue": clean(row.get("strVenue")),
        "round": f"Round {round_value}" if round_value else "",
        "source_url": source_url,
        "retrieved_at_utc": retrieved_at_utc,
    }


def normalize_table(
    payload: dict[str, Any],
    *,
    competition: dict[str, Any],
    season_suffix: str,
    season_name: str,
    source_url: str,
    retrieved_at_utc: str,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for entry in payload.get("table") or []:
        if not isinstance(entry, dict):
            continue
        rows.append({
            "source_record_id": f"{competition['league_id']}:{clean(entry.get('idTeam'))}",
            "competition_id": clean(competition.get("competition_id")),
            "season_id": f"{clean(competition.get('competition_id'))}:{season_suffix}",
            "season_name": season_name,
            "team_id": clean(entry.get("idTeam")),
            "team_name": clean(entry.get("strTeam")),
            "position": entry.get("intPosition") or entry.get("intRank"),
            "played": entry.get("intPlayed"),
            "won": entry.get("intWin"),
            "drawn": entry.get("intDraw"),
            "lost": entry.get("intLoss"),
            "goals_for": entry.get("intGoalsFor"),
            "goals_against": entry.get("intGoalsAgainst"),
            "goal_difference": entry.get("intGoalDifference"),
            "points": entry.get("intPoints"),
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
    api_key: str | None = None,
    opener: Callable[..., Any] = urllib.request.urlopen,
    sleeper: Callable[[float], None] = time.sleep,
    config_path: str | Path = CONFIG_PATH,
) -> dict[str, Any]:
    require_source_operation(SOURCE_ID, "collection")
    config = _read_config(config_path)
    key = (api_key or os.environ.get("THESPORTSDB_API_KEY") or clean(config.get("api_key")) or "123").strip()
    season = clean(config.get("season")) or "2026-2027"
    season_suffix = clean(config.get("season_id")) or "2026-27"
    season_name = clean(config.get("season_name")) or "2026/27"
    archive = Path(archive_dir)
    raw_dir = archive / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    budget = RequestBudget(maximum=max_requests, api_key=key, opener=opener, sleeper=sleeper)
    observations: list[dict[str, Any]] = []
    standings: list[dict[str, Any]] = []
    competitions_seen: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []

    for competition in config["competitions"]:
        league_id = clean(competition.get("league_id"))
        try:
            events_url = _event_url(league_id, season, key)
            events_payload = budget.get(f"events_{league_id}", events_url, raw_dir)
            events = events_payload.get("events") or []
            if not isinstance(events, list):
                raise ValueError("events payload is not a list")
            retrieved_at = budget.responses[-1]["retrieved_at_utc"]
            for event in events:
                if isinstance(event, dict):
                    observations.append(normalize_event(
                        event,
                        competition=competition,
                        season_suffix=season_suffix,
                        season_name=season_name,
                        source_url=events_url,
                        retrieved_at_utc=retrieved_at,
                    ))
            competitions_seen.append({
                "league_id": league_id,
                "competition_id": competition.get("competition_id"),
                "events": len(events),
            })
            if budget.requests >= budget.maximum:
                errors.append({"competition": league_id, "error": "LOCAL_REQUEST_CAP_REACHED_BEFORE_TABLE"})
                continue
            table_url = _table_url(league_id, season, key)
            table_payload = budget.get(f"table_{league_id}", table_url, raw_dir)
            table_retrieved = budget.responses[-1]["retrieved_at_utc"]
            standings.extend(normalize_table(
                table_payload,
                competition=competition,
                season_suffix=season_suffix,
                season_name=season_name,
                source_url=table_url,
                retrieved_at_utc=table_retrieved,
            ))
        except Exception as exc:
            errors.append({"competition": league_id, "error": str(exc)})
            if budget.stop_reason or budget.requests >= budget.maximum:
                break

    export = {
        "export_version": EXPORT_VERSION,
        "source_id": SOURCE_ID,
        "generated_at_utc": iso_now(),
        "parser_version": PARSER_VERSION,
        "season_id": season_suffix,
        "season_name": season_name,
        # The free key returns only a bounded event window, not a complete
        # schedule. Never let it create a partial canonical season.
        "create_missing_fixtures": False,
        "observations": observations,
        "standings": standings,
        "competitions": competitions_seen,
        "source_permission": source_permission_snapshot(SOURCE_ID),
        "lineage_warning": "TheSportsDB shared free key is not an SLA-backed feed; independently verify identity and lifecycle.",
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
    parser.add_argument("--archive-dir", default="data/quarantine/thesportsdb")
    parser.add_argument("--export-path", default="data/quarantine/thesportsdb/thesportsdb_fixture_export.json")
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
    return 0 if report.get("status") in {"COMPLETED", "PARTIAL"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
