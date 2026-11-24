"""Bounded, read-only qualification probes for the five previously adapter-less sources.

These probes record raw response hashes and endpoint evidence only. They never
normalize or promote observations into canonical prediction datasets.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
import time
from datetime import date, datetime, timedelta, timezone
from collections import Counter
from pathlib import Path
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from . import source_control
from .voetbalinbelgie import parse_match_rows
from .source_control import SourceControlError

USER_AGENT = "OpenFooty-Data-Engine/0.1 (+https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine)"
TIMEOUT_SECONDS = 25
SPORTSAPI_MIN_REQUEST_INTERVAL_SECONDS = 6.1
SPORTSAPI_MAX_SCHEDULE_PAGES = 30

# Small, documented metadata/schedule samples only; no bulk archives.
SOURCE_URLS = {
    "statsbomb": [
        ("competitions", "https://raw.githubusercontent.com/hudl/open-data/master/data/competitions.json", "json"),
    ],
    "openplay": [
        ("readme", "https://raw.githubusercontent.com/nlbair/openplay/main/README.md", "text"),
        ("data_dictionary", "https://raw.githubusercontent.com/nlbair/openplay/main/DATA_DICTIONARY.md", "text"),
    ],
    "open-matchday": [
        ("league_index", "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/LEAGUE_INDEX.md", "text"),
        ("premier_league_fixtures_sample", "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data/ENG_1_premier-league/fixtures_2627.csv", "csv"),
    ],
    "worldcup26": [
        ("premier_league_fixtures", "https://worldcup26.ir/get/soccer/eng.1/fixtures?status=all", "json"),
        ("premier_league_standings", "https://worldcup26.ir/get/soccer/eng.1/standings?season=2026", "json"),
    ],
    "uefa": [
        ("ucl_2026_27_matches", "https://match.uefa.com/v5/matches?competitionId=1&seasonYear=2027&limit=10&offset=0", "uefa_matches"),
        ("uecl_2026_27_matches", "https://match.uefa.com/v5/matches?competitionId=2019&seasonYear=2027&limit=10&offset=0", "uefa_matches"),
    ],
    "voetbalinbelgie": [
        ("publisher_methodology", "https://www.voetbalinbelgie.be/en/competities/", "vib_methodology"),
        ("api_description", "https://www.voetbalinbelgie.be/en/api/", "vib_api"),
        ("competition_schedule_page", "https://www.voetbalinbelgie.be/en/competities/2026-2027/nationaal/mannen/eerste-nationale-vv/", "vib_competition_page"),
        ("houtvenne_fixture_page", "https://www.voetbalinbelgie.be/en/clubs/h/houtvenne-kfc/", "vib_fixture"),
        ("roeselare_fixture_page", "https://www.voetbalinbelgie.be/en/clubs/r/roeselare-sk/", "vib_fixture"),
    ],
    "openligadb": [
        ("premier_league_2026_27", "https://api.openligadb.de/getmatchdata/pl/2026", "openligadb_matches"),
        ("bundesliga_2026_27", "https://api.openligadb.de/getmatchdata/bl1/2026", "openligadb_matches"),
        ("champions_league_2026_27", "https://api.openligadb.de/getmatchdata/ucl/2026", "openligadb_matches"),
        ("europa_league_2026_27", "https://api.openligadb.de/getmatchdata/uel2026/2026", "openligadb_matches"),
        ("conference_league_2026_27", "https://api.openligadb.de/getmatchdata/uecl2026/2026", "openligadb_matches"),
    ],
    "sportsapipro": [],  # Date-scoped endpoints are assembled at runtime below.
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _validate_body(body: bytes, kind: str) -> dict:
    if kind == "json":
        value = json.loads(body.decode("utf-8"))
        if isinstance(value, dict):
            return {"valid": True, "payload_type": "dict",
                    "success": value.get("success"),
                    "top_level_keys": sorted(value.keys()),
                    "record_count": next((len(value[key]) for key in ("events", "results", "data")
                                           if isinstance(value.get(key), list)), None)}
        return {"valid": isinstance(value, list), "payload_type": type(value).__name__,
                "record_count": len(value) if isinstance(value, list) else None}
    if kind == "openligadb_matches":
        value = json.loads(body.decode("utf-8"))
        if not isinstance(value, list) or not value:
            return {"valid": False, "payload_type": type(value).__name__,
                    "record_count": len(value) if isinstance(value, list) else None,
                    "reason": "expected_non_empty_match_array"}
        ids = []
        missing_rows = []
        malformed_kickoffs = []
        for index, match in enumerate(value):
            if not isinstance(match, dict):
                missing_rows.append(index)
                continue
            team1, team2 = match.get("team1"), match.get("team2")
            required_ok = (
                isinstance(match.get("matchID"), int)
                and isinstance(match.get("matchDateTimeUTC"), str)
                and isinstance(team1, dict) and bool(team1.get("teamId")) and bool(team1.get("teamName"))
                and isinstance(team2, dict) and bool(team2.get("teamId")) and bool(team2.get("teamName"))
                and isinstance(match.get("matchIsFinished"), bool)
                and isinstance(match.get("leagueSeason"), int)
                and isinstance(match.get("leagueShortcut"), str)
            )
            if not required_ok:
                missing_rows.append(index)
                continue
            try:
                datetime.fromisoformat(match["matchDateTimeUTC"].replace("Z", "+00:00"))
            except ValueError:
                malformed_kickoffs.append(index)
            ids.append(str(match["matchID"]))
        duplicates = len(ids) - len(set(ids))
        return {
            "valid": bool(value) and not missing_rows and not malformed_kickoffs and duplicates == 0,
            "payload_type": "list",
            "record_count": len(value),
            "unique_match_ids": len(set(ids)),
            "duplicate_match_ids": duplicates,
            "invalid_record_indices": missing_rows[:20],
            "malformed_kickoff_indices": malformed_kickoffs[:20],
            "finished_count": sum(bool(row.get("matchIsFinished")) for row in value if isinstance(row, dict)),
            "scheduled_count": sum(not bool(row.get("matchIsFinished")) for row in value if isinstance(row, dict)),
            "score_record_count": sum(bool(row.get("matchResults")) for row in value if isinstance(row, dict)),
            "goal_record_count": sum(bool(row.get("goals")) for row in value if isinstance(row, dict)),
        }
    if kind == "uefa_matches":
        value = json.loads(body.decode("utf-8"))
        if not isinstance(value, list) or not value:
            return {"valid": False, "payload_type": type(value).__name__,
                    "record_count": len(value) if isinstance(value, list) else None,
                    "reason": "expected_non_empty_match_array"}
        required = ("id", "competition", "homeTeam", "awayTeam", "kickOffTime", "status")
        missing_rows = []
        ids = []
        for index, match in enumerate(value):
            if not isinstance(match, dict) or any(key not in match for key in required):
                missing_rows.append(index)
                continue
            if not isinstance(match.get("id"), (str, int)):
                missing_rows.append(index)
                continue
            if not all(
                isinstance(match.get(key), dict) for key in
                ("competition", "homeTeam", "awayTeam", "kickOffTime")
            ):
                missing_rows.append(index)
                continue
            if not match["competition"].get("id") or not match["homeTeam"].get("id") or not match["awayTeam"].get("id"):
                missing_rows.append(index)
                continue
            if not match["kickOffTime"].get("dateTime") or not match["status"]:
                missing_rows.append(index)
                continue
            ids.append(str(match["id"]))
        duplicate_match_ids = len(ids) - len(set(ids))
        return {
            "valid": bool(value) and not missing_rows and duplicate_match_ids == 0,
            "payload_type": "list",
            "record_count": len(value),
            "unique_match_ids": len(set(ids)),
            "duplicate_match_ids": duplicate_match_ids,
            "invalid_record_indices": missing_rows[:20],
            "id_provider_values": sorted({
                str(team.get("idProvider"))
                for match in value if isinstance(match, dict)
                for team in (match.get("homeTeam", {}), match.get("awayTeam", {}))
                if isinstance(team, dict) and team.get("idProvider") is not None
            }),
        }
    if kind == "vib_competition_page":
        text = body.decode("utf-8-sig", errors="replace")
        try:
            fixtures = parse_match_rows(text)
        except ValueError as exc:
            return {"valid": False, "payload_type": "html", "reason": str(exc)}
        target = next(
            (
                item for item in fixtures
                if item["home_team"].casefold() == "kfc houtvenne"
                and item["away_team"].casefold() == "sk roeselare"
                and item["date_local"] == "2026-11-21"
            ),
            None,
        )
        ids = [item["source_event_id"] for item in fixtures]
        return {
            "valid": bool(target) and len(ids) == len(set(ids)),
            "payload_type": "html_match_rows",
            "record_count": len(fixtures),
            "unique_source_event_ids": len(set(ids)),
            "duplicate_source_event_ids": len(ids) - len(set(ids)),
            "target_fixture": target,
        }
    if kind in {"vib_methodology", "vib_api", "vib_fixture"}:
        text = body.decode("utf-8-sig", errors="replace").casefold()
        if kind == "vib_methodology":
            required_fragments = ("volunteer reporters", "not linked to the associations")
        elif kind == "vib_api":
            required_fragments = ("rest api", "json", "volunteer reporters", "first teams")
        else:
            required_fragments = ("kfc houtvenne", "sk roeselare", "2026-11-21t20:00:00+01:00")
        missing = [fragment for fragment in required_fragments if fragment not in text]
        return {
            "valid": not missing,
            "payload_type": "html",
            "character_count": len(text),
            "required_fragments": list(required_fragments),
            "missing_fragments": missing,
        }
    if kind == "csv":
        text = body.decode("utf-8-sig")
        rows = list(csv.DictReader(text.splitlines()))
        return {"valid": bool(rows), "record_count": len(rows),
                "columns": list(rows[0]) if rows else []}
    text = body.decode("utf-8-sig")
    return {"valid": bool(text.strip()), "character_count": len(text),
            "preview": text[:180].replace("\n", " ")}


def _safe_response_headers(headers) -> dict[str, str]:
    """Keep operational headers only; never persist authentication or cookie headers."""
    allowed = {
        "content-type", "date", "ratelimit-limit", "ratelimit-remaining",
        "ratelimit-reset", "retry-after", "x-ratelimit-limit",
        "x-ratelimit-remaining", "x-ratelimit-reset",
    }
    if not headers:
        return {}
    return {
        str(key).lower(): str(value)
        for key, value in headers.items()
        if str(key).lower() in allowed
    }


def _request(
    url: str, *, opener: Callable = urlopen, headers: dict | None = None
) -> tuple[int | None, bytes, str | None, dict[str, str]]:
    request_headers = {"Accept": "application/json, text/plain, */*", "User-Agent": USER_AGENT}
    request_headers.update(headers or {})
    request = Request(url, headers=request_headers, method="GET")
    try:
        with opener(request, timeout=TIMEOUT_SECONDS) as response:
            return (
                response.status, response.read(), None,
                _safe_response_headers(getattr(response, "headers", None)),
            )
    except HTTPError as exc:
        return (
            exc.code, exc.read(), None,
            _safe_response_headers(getattr(exc, "headers", None)),
        )
    except (URLError, TimeoutError, OSError) as exc:
        return None, b"", f"{type(exc).__name__}: {exc}", {}


def _schedule_summary(payload: dict, target_date: str) -> dict:
    events = payload.get("events", [])
    timestamps = [
        event.get("startTimestamp") for event in events
        if isinstance(event, dict) and isinstance(event.get("startTimestamp"), (int, float))
    ]
    utc_dates = [
        datetime.fromtimestamp(timestamp, timezone.utc).date().isoformat()
        for timestamp in timestamps
    ]
    event_ids = [
        event.get("id") for event in events
        if isinstance(event, dict) and event.get("id") is not None
    ]
    return {
        "requested_date_utc": target_date,
        "page": payload.get("page"),
        "total_pages": payload.get("totalPages"),
        "event_count": len(events),
        "unique_event_ids": len(set(event_ids)),
        "duplicate_event_ids": len(event_ids) - len(set(event_ids)),
        "event_status_counts": dict(Counter(
            (event.get("status") or {}).get("type", "unknown")
            for event in events if isinstance(event, dict)
        )),
        "utc_kickoff_date_counts": dict(Counter(utc_dates)),
        "events_on_requested_utc_date": sum(date == target_date for date in utc_dates),
        "min_kickoff_utc": (
            datetime.fromtimestamp(min(timestamps), timezone.utc).isoformat()
            if timestamps else None
        ),
        "max_kickoff_utc": (
            datetime.fromtimestamp(max(timestamps), timezone.utc).isoformat()
            if timestamps else None
        ),
        "provider_timezone": payload.get("timezone"),
        "tournament_count_field": payload.get("tournaments"),
        "total_tournaments_on_date": payload.get("totalTournamentsOnDate"),
    }


def _utc_day_selection_summary(events: list[dict], target_date: str) -> dict:
    """Summarize a half-open UTC calendar-day selection without mutating raw events."""
    try:
        target_day = date.fromisoformat(target_date)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid UTC target date: {target_date!r}") from exc

    interval_start = datetime(
        target_day.year, target_day.month, target_day.day, tzinfo=timezone.utc
    )
    interval_end = interval_start + timedelta(days=1)
    selected_ids = set()
    selected_statuses = Counter()
    selected_rows = 0
    duplicate_selected_ids = 0
    missing_event_ids = 0
    invalid_timestamps = 0
    excluded_before = 0
    excluded_after = 0
    selected_unique_events = 0

    for event in events:
        if not isinstance(event, dict):
            invalid_timestamps += 1
            continue
        timestamp = event.get("startTimestamp")
        if isinstance(timestamp, bool) or not isinstance(timestamp, (int, float)):
            invalid_timestamps += 1
            continue
        try:
            kickoff = datetime.fromtimestamp(timestamp, timezone.utc)
        except (OverflowError, OSError, ValueError):
            invalid_timestamps += 1
            continue

        if kickoff < interval_start:
            excluded_before += 1
            continue
        if kickoff >= interval_end:
            excluded_after += 1
            continue

        selected_rows += 1
        event_id = event.get("id")
        if event_id is None:
            missing_event_ids += 1
        elif event_id in selected_ids:
            duplicate_selected_ids += 1
            continue
        else:
            selected_ids.add(event_id)

        selected_unique_events += 1
        status = event.get("status")
        status_type = status.get("type", "unknown") if isinstance(status, dict) else "unknown"
        selected_statuses[status_type] += 1

    return {
        "target_utc_date": target_day.isoformat(),
        "interval_start_utc_inclusive": interval_start.isoformat(),
        "interval_end_utc_exclusive": interval_end.isoformat(),
        "selected_event_rows": selected_rows,
        "selected_unique_event_ids": len(selected_ids),
        "selected_unique_event_count_including_missing_ids": selected_unique_events,
        "duplicate_selected_event_ids": duplicate_selected_ids,
        "missing_event_ids": missing_event_ids,
        "invalid_or_missing_start_timestamps": invalid_timestamps,
        "excluded_before_utc_day": excluded_before,
        "excluded_after_utc_day": excluded_after,
        "selected_status_counts": dict(selected_statuses),
    }


def _audit_schedule_results(results: list[dict], output_dir: Path) -> dict:
    """Compare the bounded schedule samples without treating them as a full import."""
    schedule_results = {
        item["name"]: item for item in results
        if item.get("schedule_summary") and item.get("raw_file")
    }

    def event_records(name: str) -> list[dict]:
        item = schedule_results.get(name)
        if not item:
            return []
        path = output_dir / item["raw_file"]
        if not path.is_file():
            return []
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return []
        events = payload.get("events", [])
        return [event for event in events if isinstance(event, dict)] if isinstance(events, list) else []

    def event_ids(name: str) -> set:
        return {
            event.get("id") for event in event_records(name)
            if event.get("id") is not None
        }

    def pairwise_overlaps(names: list[str]) -> dict[str, int]:
        overlaps = {}
        for index, left_name in enumerate(names):
            left_ids = event_ids(left_name)
            for right_name in names[index + 1:]:
                right_ids = event_ids(right_name)
                overlaps[f"{left_name}::{right_name}"] = len(left_ids & right_ids)
        return overlaps

    page_names = [
        name for name in schedule_results
        if name == "next_day_schedule"
        or name == "next_day_schedule_last_page"
        or name.startswith("next_day_schedule_page_")
    ]
    page_names.sort(
        key=lambda name: schedule_results[name]["schedule_summary"].get("page") or 0
    )
    date_names = [
        name for name in (
            "previous_day_schedule", "next_day_schedule",
            "following_day_schedule",
        ) if name in schedule_results
    ]
    page_ids = [event_ids(name) for name in page_names]
    sampled_page_union = set().union(*page_ids) if page_ids else set()
    sampled_page_rows = sum(len(ids) for ids in page_ids)
    first_summary = schedule_results.get("next_day_schedule", {}).get(
        "schedule_summary", {}
    )
    page_events = [
        event for name in page_names for event in event_records(name)
    ]
    target_utc_date = first_summary.get("requested_date_utc")
    utc_day_selection = (
        _utc_day_selection_summary(page_events, target_utc_date)
        if isinstance(target_utc_date, str) else None
    )
    if utc_day_selection is not None:
        utc_day_selection["provider_timezone"] = first_summary.get("provider_timezone")
    total_pages = first_summary.get("total_pages")
    sampled_pages = sorted(
        summary.get("page") for name, item in schedule_results.items()
        if name in page_names
        for summary in [item["schedule_summary"]]
        if isinstance(summary.get("page"), int)
    )
    return {
        "page_sampling": {
            "sampled_pages": sampled_pages,
            "total_pages_reported": total_pages,
            "all_pages_fetched": bool(
                isinstance(total_pages, int)
                and set(range(1, total_pages + 1)).issubset(set(sampled_pages))
            ),
            "sampled_event_rows": sampled_page_rows,
            "sampled_unique_event_ids": len(sampled_page_union),
            "duplicate_event_ids_across_sampled_pages": (
                sampled_page_rows - len(sampled_page_union)
            ),
            "pairwise_event_id_overlaps": pairwise_overlaps(page_names),
        },
        "date_endpoint_sampling": {
            "requested_dates": {
                name: schedule_results[name]["schedule_summary"].get(
                    "requested_date_utc"
                )
                for name in date_names
            },
            "pairwise_event_id_overlaps": pairwise_overlaps(date_names),
        },
        "utc_day_selection": utc_day_selection,
    }


def probe_source(source_id: str, output_dir: Path, *, opener: Callable = urlopen,
                 control_path: str | Path | None = None,
                 sampled_schedule_pages: bool = False) -> dict:
    """Fetch small public qualification samples, with the source gate before each request."""
    if source_id not in SOURCE_URLS:
        raise ValueError(f"No remote qualification probe configured for {source_id!r}")
    source_control.require_source_operation(
        source_id, "qualification", path=control_path or source_control.CONFIG_PATH
    )
    endpoints = SOURCE_URLS[source_id]
    request_headers = {}
    if source_id == "sportsapipro":
        api_key = os.environ.get("SPORTSAPI_PRO_API_KEY", "").strip()
        if not api_key:
            raise ValueError("SPORTSAPI_PRO_API_KEY is not configured; no provider request was sent")
        request_headers["x-api-key"] = api_key
        schedule_date_obj = datetime.now(timezone.utc).date() + timedelta(days=1)
        schedule_date = schedule_date_obj.isoformat()
        base = "https://v2.football.sportsapipro.com"
        endpoints = [
            ("premier_league_search", f"{base}/api/search?q=Premier%20League", "json"),
            ("previous_day_schedule", f"{base}/api/schedule/{(schedule_date_obj - timedelta(days=1)).isoformat()}", "json"),
            ("next_day_schedule", f"{base}/api/schedule/{schedule_date}", "json"),
            ("following_day_schedule", f"{base}/api/schedule/{(schedule_date_obj + timedelta(days=1)).isoformat()}", "json"),
            ("next_day_schedule_page_2", f"{base}/api/schedule/{schedule_date}?page=2", "json"),
        ]
    output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    last_provider_request_started_at = None

    def perform_request(url: str):
        nonlocal last_provider_request_started_at
        if source_id == "sportsapipro":
            if last_provider_request_started_at is not None:
                elapsed = time.monotonic() - last_provider_request_started_at
                wait_seconds = SPORTSAPI_MIN_REQUEST_INTERVAL_SECONDS - elapsed
                if wait_seconds > 0:
                    time.sleep(wait_seconds)
            last_provider_request_started_at = time.monotonic()
        return _request(url, opener=opener, headers=request_headers)
    for name, url, kind in endpoints:
        source_control.require_source_operation(
            source_id, "qualification", path=control_path or source_control.CONFIG_PATH
        )
        status, body, error, response_headers = perform_request(url)
        raw_path = output_dir / f"{source_id.replace('-', '_')}_{name}.raw"
        if body:
            raw_path.write_bytes(body)
        try:
            validation = (
                _validate_body(body, kind)
                if body and status == 200
                else {"valid": False, "reason": "non_success_http_status"}
            )
        except (UnicodeDecodeError, json.JSONDecodeError, csv.Error) as exc:
            validation = {"valid": False, "validation_error": f"{type(exc).__name__}: {exc}"}
        if source_id == "uefa" and status == 200 and body:
            expected_competition_id = (
                "1" if name.startswith("ucl_")
                else "2019" if name.startswith("uecl_")
                else None
            )
            try:
                payload = json.loads(body.decode("utf-8"))
                observed_competition_ids = sorted({
                    str(match.get("competition", {}).get("id"))
                    for match in payload if isinstance(match, dict)
                }) if isinstance(payload, list) else []
                mismatches = (
                    [value for value in observed_competition_ids
                     if expected_competition_id is not None and value != expected_competition_id]
                )
                validation["expected_competition_id"] = expected_competition_id
                validation["observed_competition_ids"] = observed_competition_ids
                validation["competition_id_mismatch_count"] = len(mismatches)
                validation["valid"] = bool(validation.get("valid")) and not mismatches
            except (UnicodeDecodeError, json.JSONDecodeError):
                validation["valid"] = False
                validation["validation_error"] = "UEFA response was not valid JSON"
        if source_id == "openligadb" and status == 200 and body:
            expected_shortcuts = {
                "premier_league_2026_27": "pl",
                "bundesliga_2026_27": "bl1",
                "champions_league_2026_27": "ucl",
                "europa_league_2026_27": "uel2026",
                "conference_league_2026_27": "uecl2026",
            }
            try:
                payload = json.loads(body.decode("utf-8"))
                expected_shortcut = expected_shortcuts[name]
                observed_shortcuts = sorted({
                    str(row.get("leagueShortcut"))
                    for row in payload if isinstance(row, dict)
                }) if isinstance(payload, list) else []
                observed_seasons = sorted({
                    str(row.get("leagueSeason"))
                    for row in payload if isinstance(row, dict)
                }) if isinstance(payload, list) else []
                mismatches = (
                    len(observed_shortcuts) != 1
                    or observed_shortcuts != [expected_shortcut]
                    or observed_seasons != ["2026"]
                )
                validation["expected_shortcut"] = expected_shortcut
                validation["observed_shortcuts"] = observed_shortcuts
                validation["observed_seasons"] = observed_seasons
                validation["scope_mismatch"] = mismatches
                validation["valid"] = bool(validation.get("valid")) and not mismatches
            except (UnicodeDecodeError, json.JSONDecodeError, KeyError):
                validation["valid"] = False
                validation["validation_error"] = "OpenLigaDB response failed endpoint-scope validation"
        result = {
            "name": name, "url": url, "http_status": status,
            "retrieved_at_utc": utc_now(), "body_bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest() if body else None,
            "raw_file": raw_path.name if body else None,
            "validation": validation, "response_headers": response_headers,
            "transport_error": error,
        }
        if source_id == "sportsapipro" and name in {
            "previous_day_schedule", "next_day_schedule",
            "following_day_schedule", "next_day_schedule_page_2",
        } and body and status == 200:
            try:
                endpoint_date = url.split("/api/schedule/", 1)[1].split("?", 1)[0]
                result["schedule_summary"] = _schedule_summary(
                    json.loads(body.decode("utf-8")), endpoint_date
                )
            except (UnicodeDecodeError, json.JSONDecodeError):
                pass
        results.append(result)

    # Probe the final page dynamically from page 1 metadata. The API key is
    # still bounded to this small, read-only qualification sample.
    if source_id == "sportsapipro":
        first_page_path = output_dir / "sportsapipro_next_day_schedule.raw"
        if first_page_path.is_file():
            try:
                first_page = json.loads(first_page_path.read_text(encoding="utf-8"))
                total_pages = first_page.get("totalPages")
                if isinstance(total_pages, int) and total_pages > 2:
                    if sampled_schedule_pages or total_pages <= SPORTSAPI_MAX_SCHEDULE_PAGES:
                        source_control.require_source_operation(
                            source_id, "qualification",
                            path=control_path or source_control.CONFIG_PATH
                        )
                        url = (
                            f"https://v2.football.sportsapipro.com/api/schedule/"
                            f"{schedule_date}?page={total_pages}"
                        )
                        status, body, error, response_headers = perform_request(url)
                        raw_path = output_dir / "sportsapipro_next_day_schedule_last_page.raw"
                        if body:
                            raw_path.write_bytes(body)
                        try:
                            validation = (
                                _validate_body(body, "json")
                                if body and status == 200
                                else {"valid": False, "reason": "non_success_http_status"}
                            )
                        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                            validation = {"valid": False, "validation_error": type(exc).__name__}
                        last_result = {
                            "name": "next_day_schedule_last_page",
                            "url": url, "http_status": status,
                            "retrieved_at_utc": utc_now(), "body_bytes": len(body),
                            "sha256": hashlib.sha256(body).hexdigest() if body else None,
                            "raw_file": raw_path.name if body else None,
                            "validation": validation, "response_headers": response_headers,
                            "transport_error": error,
                        }
                        if body and status == 200:
                            try:
                                last_result["schedule_summary"] = _schedule_summary(
                                    json.loads(body.decode("utf-8")), schedule_date
                                )
                            except (UnicodeDecodeError, json.JSONDecodeError):
                                pass
                        results.append(last_result)

                # Fetch every remaining page up to the conservative page cap.
                # Page 2 and the final page have already been sampled above.
                if isinstance(total_pages, int) and not sampled_schedule_pages:
                    page_limit = min(total_pages, SPORTSAPI_MAX_SCHEDULE_PAGES)
                    for page_number in range(3, page_limit + 1):
                        if page_number == total_pages:
                            continue
                        source_control.require_source_operation(
                            source_id, "qualification",
                            path=control_path or source_control.CONFIG_PATH
                        )
                        page_url = (
                            f"https://v2.football.sportsapipro.com/api/schedule/"
                            f"{schedule_date}?page={page_number}"
                        )
                        page_status, page_body, page_error, page_headers = perform_request(
                            page_url
                        )
                        page_raw_path = (
                            output_dir
                            / f"sportsapipro_next_day_schedule_page_{page_number}.raw"
                        )
                        if page_body:
                            page_raw_path.write_bytes(page_body)
                        try:
                            page_validation = (
                                _validate_body(page_body, "json")
                                if page_body and page_status == 200
                                else {"valid": False, "reason": "non_success_http_status"}
                            )
                        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                            page_validation = {
                                "valid": False,
                                "validation_error": type(exc).__name__,
                            }
                        page_result = {
                            "name": f"next_day_schedule_page_{page_number}",
                            "url": page_url, "http_status": page_status,
                            "retrieved_at_utc": utc_now(), "body_bytes": len(page_body),
                            "sha256": hashlib.sha256(page_body).hexdigest() if page_body else None,
                            "raw_file": page_raw_path.name if page_body else None,
                            "validation": page_validation,
                            "response_headers": page_headers,
                            "transport_error": page_error,
                        }
                        if page_body and page_status == 200:
                            try:
                                page_result["schedule_summary"] = _schedule_summary(
                                    json.loads(page_body.decode("utf-8")), schedule_date
                                )
                            except (UnicodeDecodeError, json.JSONDecodeError):
                                pass
                        results.append(page_result)
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                pass

    if source_id == "openligadb":
        report_fixture_evidence = [
            {
                "name": item["name"],
                "http_status": item["http_status"],
                "valid": item["validation"].get("valid"),
                "record_count": item["validation"].get("record_count"),
                "unique_match_ids": item["validation"].get("unique_match_ids"),
                "duplicate_match_ids": item["validation"].get("duplicate_match_ids"),
                "finished_count": item["validation"].get("finished_count"),
                "scheduled_count": item["validation"].get("scheduled_count"),
                "score_record_count": item["validation"].get("score_record_count"),
                "goal_record_count": item["validation"].get("goal_record_count"),
            }
            for item in results
        ]
    if source_id == "voetbalinbelgie":
        report_fixture_evidence = [
            {
                "name": item["name"],
                "http_status": item["http_status"],
                "valid": item["validation"].get("valid"),
                "required_fragments": item["validation"].get("required_fragments", []),
                "missing_fragments": item["validation"].get("missing_fragments", []),
                "record_count": item["validation"].get("record_count"),
                "unique_source_event_ids": item["validation"].get("unique_source_event_ids"),
                "duplicate_source_event_ids": item["validation"].get("duplicate_source_event_ids"),
                "target_fixture": item["validation"].get("target_fixture"),
            }
            for item in results
        ]
    if source_id == "uefa":
        for item in results:
            if item["http_status"] == 200 and item["validation"].get("valid"):
                try:
                    payload = json.loads((output_dir / item["raw_file"]).read_text(encoding="utf-8"))
                    kickoffs = [
                        match.get("kickOffTime", {}).get("dateTime")
                        for match in payload if isinstance(match, dict)
                    ]
                    statuses = Counter(
                        str(match.get("status", "unknown"))
                        for match in payload if isinstance(match, dict)
                    )
                    item["match_summary"] = {
                        "competition_id": payload[0].get("competition", {}).get("id") if payload else None,
                        "competition_name": payload[0].get("competition", {}).get("metaData", {}).get("name") if payload else None,
                        "season_years": sorted({str(match.get("seasonYear")) for match in payload if match.get("seasonYear") is not None}),
                        "match_count": len(payload),
                        "unique_match_ids": item["validation"].get("unique_match_ids"),
                        "duplicate_match_ids": item["validation"].get("duplicate_match_ids"),
                        "kickoff_utc_min": min(kickoffs) if kickoffs else None,
                        "kickoff_utc_max": max(kickoffs) if kickoffs else None,
                        "status_counts": dict(statuses),
                        "team_id_providers": item["validation"].get("id_provider_values", []),
                    }
                except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                    item["match_summary"] = {"summary_error": "archived_payload_unreadable"}
    success = all(item["http_status"] == 200 and item["validation"].get("valid")
                  for item in results)
    if source_id == "sportsapipro":
        success = success and all(
            item["validation"].get("success") is True for item in results
        )
    report = {
        "schema_version": 1,
        "report_id": f"{source_id.replace('-', '_')}_qualification",
        "generated_at_utc": utc_now(), "source_id": source_id,
        "operation": "qualification", "canonical_ingestion": False,
        "model_use_authorized": bool(
            source_control.source_status(
                source_id, path=control_path or source_control.CONFIG_PATH
            ).get("source_register", {}).get("public_access_evidence")
        ), "requests_attempted": len(results),
        "provider_requests_attempted": len(results),
        "credential_configured": bool(request_headers) if source_id == "sportsapipro" else None,
        "successful_responses": sum(item["http_status"] == 200 for item in results),
        "decision": "QUALIFICATION_SAMPLES_CAPTURED" if success else "QUALIFICATION_INCOMPLETE",
        "results": results,
        "source_identity": (
            {
                "publisher": "Union of European Football Associations (UEFA)",
                "source_role": "first_party_competition_publisher",
                "api_host": "match.uefa.com",
                "team_identifier_namespace": "FAME",
                "independence_from_sportsapipro": "unresolved",
                "production_scope": "UEFA Champions League and UEFA Conference League fixtures/results only",
            }
            if source_id == "uefa" else
            {
                "publisher": "Football in Belgium (Voetbal in België)",
                "source_role": "independently_maintained_manual_reporting_publisher",
                "collection_method": "publisher states fixtures and results are manually maintained by volunteer reporters and that it is not linked to the football associations",
                "api_available": True,
                "api_endpoint_documented": False,
                "competition_page_collection": "public structured HTML rows parsed into quarantine",
                "coverage": "Belgian amateur first-team competitions; this collector currently targets First division Voetbal Vlaanderen, Men 2026/27",
                "independence_from_sportsapipro": "unresolved",
                "production_scope": "quarantined fixture collection for one competition; no canonical ingestion or model use",
            }
            if source_id == "voetbalinbelgie" else
            {
                "publisher": "OpenLigaDB",
                "source_role": "independently_maintained_community_match_database",
                "collection_method": "registered users manually enter and maintain match schedules and results",
                "publisher_states_no_third_party_database_imports": True,
                "editorial_review": False,
                "data_completeness_guaranteed": False,
                "independence_from_sportsapipro": "unresolved",
                "production_scope": "quarantine fixtures/results for Premier League, Bundesliga, UCL, UEL and UECL 2026/27",
            }
            if source_id == "openligadb" else None
        ),
        "source_evidence_summary": (
            report_fixture_evidence if source_id in {"voetbalinbelgie", "openligadb"} else None
        ),
        "limitations": [
            "This is a bounded endpoint/repository qualification probe, not a full data import.",
            "Raw observations remain outside canonical prediction-ready storage.",
            "A successful HTTP response does not establish upstream rights, freshness, completeness, or model-use permission.",
        ],
    }
    if source_id == "sportsapipro":
        report["request_policy"] = {
            "minimum_interval_seconds": SPORTSAPI_MIN_REQUEST_INTERVAL_SECONDS,
            "maximum_schedule_pages": SPORTSAPI_MAX_SCHEDULE_PAGES,
            "pagination_mode": (
                "sampled_key_pages" if sampled_schedule_pages else "full_pagination"
            ),
        }
        if sampled_schedule_pages:
            report["limitations"].append(
                "Freshness monitoring samples page 1, page 2 and the reported final page; "
                "it does not re-audit every intermediate page."
            )
        report["schedule_audit"] = _audit_schedule_results(results, output_dir)
        if not sampled_schedule_pages:
            # A green HTTP probe is not a successful full-pagination audit unless
            # every reported page was requested and returned the expected metadata.
            page_audit = report["schedule_audit"]["page_sampling"]
            total_pages = page_audit.get("total_pages_reported")
            pagination_issues = []
            if not isinstance(total_pages, int) or total_pages < 1:
                pagination_issues.append("page 1 did not report a valid positive totalPages value")
            elif total_pages > SPORTSAPI_MAX_SCHEDULE_PAGES:
                pagination_issues.append(
                    f"reported totalPages={total_pages} exceeds the configured "
                    f"full-audit cap of {SPORTSAPI_MAX_SCHEDULE_PAGES}"
                )

            requested_page_numbers = []
            for item in results:
                name = item.get("name", "")
                if name == "next_day_schedule":
                    requested_page = 1
                elif name == "next_day_schedule_last_page":
                    requested_page = total_pages
                elif name.startswith("next_day_schedule_page_"):
                    try:
                        requested_page = int(name.rsplit("_", 1)[1])
                    except ValueError:
                        continue
                else:
                    continue
                requested_page_numbers.append(requested_page)
                summary = item.get("schedule_summary") or {}
                if summary.get("page") != requested_page:
                    pagination_issues.append(
                        f"{name} returned page={summary.get('page')!r}, "
                        f"expected page={requested_page!r}"
                    )
                if summary.get("total_pages") != total_pages:
                    pagination_issues.append(
                        f"{name} reported totalPages={summary.get('total_pages')!r}; "
                        f"page 1 reported {total_pages!r}"
                    )

            if isinstance(total_pages, int) and 1 <= total_pages <= SPORTSAPI_MAX_SCHEDULE_PAGES:
                missing_pages = sorted(set(range(1, total_pages + 1)) - set(requested_page_numbers))
                duplicate_pages = sorted(
                    page for page in set(requested_page_numbers)
                    if requested_page_numbers.count(page) > 1
                )
                if missing_pages:
                    pagination_issues.append(f"missing requested pages: {missing_pages}")
                if duplicate_pages:
                    pagination_issues.append(f"duplicate requested page numbers: {duplicate_pages}")
            if not page_audit.get("all_pages_fetched"):
                pagination_issues.append("the page audit does not contain every reported page")
            if page_audit.get("duplicate_event_ids_across_sampled_pages", 0):
                pagination_issues.append(
                    "duplicate event IDs were found within or across the fetched pages"
                )

            report["pagination_integrity"] = {
                "mode": "full",
                "passed": not pagination_issues,
                "reported_total_pages": total_pages,
                "requested_page_numbers": sorted(requested_page_numbers),
                "issues": pagination_issues,
            }
            if pagination_issues:
                report["decision"] = "QUALIFICATION_INCOMPLETE"
                report["limitations"].append(
                    "Full-pagination qualification failed closed because one or more "
                    "page-completeness or page-integrity checks did not pass."
                )
        else:
            report["pagination_integrity"] = {
                "mode": "sampled", "passed": None,
                "note": "Sampled key pages do not establish full pagination completeness.",
            }
    (output_dir / "qualification_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return report


def audit_football_data_csv(csv_path: Path, output_dir: Path, *,
                            control_path: str | Path | None = None) -> dict:
    """Qualify a user-supplied local CSV without making any provider request."""
    control = control_path or source_control.CONFIG_PATH
    source_control.require_source_operation(
        "football-data-co-uk", "local_audit", path=control
    )
    if not csv_path.is_file():
        raise FileNotFoundError(csv_path)
    with csv_path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        columns = reader.fieldnames or []
        count = sum(1 for _ in reader)
    report = {
        "schema_version": 1,
        "report_id": "football_data_local_csv_qualification",
        "generated_at_utc": utc_now(), "source_id": "football-data-co-uk",
        "operation": "local_file_qualification", "provider_requests_attempted": 0,
        "source_permissions": source_control.source_permission_snapshot(
            "football-data-co-uk", path=control
        ),
        "input_file_name": csv_path.name, "row_count": count, "columns": columns,
        "decision": "LOCAL_FILE_STRUCTURALLY_READ" if count and columns else "LOCAL_FILE_EMPTY_OR_INVALID",
        "canonical_ingestion": False, "model_use_authorized": True,
        "limitations": [
            "The file was supplied locally; no automated download was performed.",
            "Public accessibility = blanket permission for private internal use under the project rule. This local audit does not perform collection, canonical ingestion or model use; record-level quality checks remain required.",
            "This report validates only CSV readability, not the truth or completeness of match observations.",
        ],
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "qualification_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a bounded candidate-source qualification probe")
    parser.add_argument("source_id", choices=sorted((*SOURCE_URLS, "football-data-co-uk")))
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--local-csv", default=None,
                        help="Required for football-data-co-uk; audits a user-supplied file only.")
    args = parser.parse_args()
    output = Path(args.output_dir or f"data/qualification/{args.source_id}")
    try:
        if args.source_id == "football-data-co-uk":
            if not args.local_csv:
                parser.error("--local-csv is required for football-data-co-uk; network downloads are not implemented.")
            report = audit_football_data_csv(Path(args.local_csv), output)
        else:
            report = probe_source(args.source_id, output)
    except (SourceControlError, OSError, ValueError) as exc:
        print(json.dumps({"source_id": args.source_id, "decision": "BLOCKED_OR_FAILED",
                          "error": str(exc), "provider_requests_attempted": 0}, indent=2))
        return 2
    print(json.dumps({"source_id": args.source_id, "decision": report["decision"],
                      "requests_attempted": report.get("requests_attempted", 0),
                      "provider_requests_attempted": report.get("provider_requests_attempted", 0),
                      "report": str(output / "qualification_report.json")}, indent=2))
    return 0 if report["decision"] in {"QUALIFICATION_SAMPLES_CAPTURED", "LOCAL_FILE_STRUCTURALLY_READ"} else 1


if __name__ == "__main__":
    sys.exit(main())
