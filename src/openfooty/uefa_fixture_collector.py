"""Paginated, read-only collection of UEFA first-party 2026/27 fixtures."""
from __future__ import annotations

import hashlib
from collections import Counter
import unicodedata
from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

import json
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .source_control import require_source_operation, source_permission_snapshot

SOURCE_ID = "uefa"
API_ROOT = "https://match.uefa.com/v5/matches"
DEFAULT_COMPETITIONS = [
    {"competition_id": 1, "slug": "uefa.champions", "name": "UEFA Champions League"},
    {"competition_id": 2, "slug": "uefa.europa", "name": "UEFA Europa League"},
    {"competition_id": 2019, "slug": "uefa.europa.conf", "name": "UEFA Conference League"},
]
SEASON_YEAR = 2027
DEFAULT_LIMIT = 10
DEFAULT_MAX_PAGES = 16
MAX_REQUESTS_PER_RUN = 48


class _UrllibResponse:
    def __init__(self, content: bytes, status_code: int, url: str):
        self.content = content
        self.status_code = status_code
        self.url = url

    def json(self):
        return json.loads(self.content.decode("utf-8"))

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"UEFA API returned HTTP {self.status_code}")


class _UrllibSession:
    def get(self, url: str, *, params: dict[str, Any], headers: dict[str, str], timeout: Any):
        request_url = f"{url}?{urlencode(params)}"
        request = Request(request_url, headers=headers)
        timeout_seconds = timeout[-1] if isinstance(timeout, tuple) else timeout
        try:
            with urlopen(request, timeout=timeout_seconds) as response:
                return _UrllibResponse(response.read(), response.status, response.geturl())
        except HTTPError as error:
            return _UrllibResponse(error.read(), error.code, error.geturl())


def _team_key(value: str) -> str:
    folded = unicodedata.normalize("NFKD", value).casefold()
    return "".join(ch for ch in folded if ch.isalnum())


def _kickoff(value: Any) -> tuple[str | None, bool]:
    if not isinstance(value, str) or not value.strip():
        return None, False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None, False
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None, False
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"), True


def _normalise_match(
    row: dict[str, Any],
    *,
    expected_competition_id: int,
    competition_name: str,
    source_url: str,
    page_sha256: str,
) -> dict[str, Any]:
    competition = row.get("competition") or {}
    home = row.get("homeTeam") or {}
    away = row.get("awayTeam") or {}
    kickoff_obj = row.get("kickOffTime") or {}
    kickoff_utc, time_valid = _kickoff(kickoff_obj.get("dateTime"))
    actual_competition_id = competition.get("id")
    try:
        actual_competition_id = int(actual_competition_id)
    except (TypeError, ValueError):
        actual_competition_id = None
    try:
        season_year = int(row.get("seasonYear"))
    except (TypeError, ValueError):
        season_year = None
    return {
        "source_event_id": str(row.get("id") or ""),
        "competition_id": actual_competition_id,
        "competition_id_matches": actual_competition_id == expected_competition_id,
        "competition_name": competition_name,
        "season_year": season_year,
        "home_team_id": str(home.get("id") or ""),
        "home_team": str(home.get("internationalName") or home.get("name") or ""),
        "away_team_id": str(away.get("id") or ""),
        "away_team": str(away.get("internationalName") or away.get("name") or ""),
        "kickoff_utc": kickoff_utc,
        "time_valid": time_valid,
        "status": row.get("status"),
        "matchday": row.get("matchday"),
        "round": row.get("round"),
        "group": row.get("group"),
        "lineup_status": row.get("lineupStatus"),
        "source_url": source_url,
        "raw_page_sha256": page_sha256,
    }


def _reference_comparison(events: list[dict[str, Any]], reference: dict[str, Any] | None) -> dict[str, Any]:
    if not reference:
        return {"official_fixtures_expected": 0, "pairings_matched": 0, "kickoff_matches": 0, "comparisons": []}
    slug_to_id = {"uefa.europa": 2, "uefa.europa.conf": 2019}
    zone = ZoneInfo(reference["timezone"])
    comparisons = []
    for competition in reference["competitions"]:
        competition_id = slug_to_id.get(competition["slug"])
        if competition_id is None:
            continue
        for matchday in competition["matchdays"]:
            for fixture in matchday["fixtures"]:
                expected_local = datetime.fromisoformat(
                    f"{fixture['date']}T{fixture['kickoff_local']}"
                ).replace(tzinfo=zone)
                expected_utc = expected_local.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
                found = [
                    event for event in events
                    if event["competition_id"] == competition_id
                    and _team_key(event["home_team"]) == _team_key(fixture["home"])
                    and _team_key(event["away_team"]) == _team_key(fixture["away"])
                ]
                unique = len(found) == 1
                event = found[0] if unique else None
                comparisons.append({
                    "competition_slug": competition["slug"],
                    "matchday": matchday["matchday"],
                    "date": fixture["date"],
                    "home": fixture["home"],
                    "away": fixture["away"],
                    "official_kickoff_utc": expected_utc,
                    "match_found_unique": unique,
                    "provider_event_id": event["source_event_id"] if event else None,
                    "provider_kickoff_utc": event["kickoff_utc"] if event else None,
                    "kickoff_agrees": bool(event and event["kickoff_utc"] == expected_utc),
                })
    return {
        "official_fixtures_expected": len(comparisons),
        "pairings_matched": sum(row["match_found_unique"] for row in comparisons),
        "kickoff_matches": sum(row["kickoff_agrees"] for row in comparisons),
        "comparisons": comparisons,
    }


def collect_uefa_fixtures(
    *,
    session: Any | None = None,
    retrieved_at_utc: str | None = None,
    competitions: list[dict[str, Any]] | None = None,
    reference: dict[str, Any] | None = None,
    limit: int = DEFAULT_LIMIT,
    max_pages: int = DEFAULT_MAX_PAGES,
) -> dict[str, Any]:
    """Fetch bounded pages until an empty page proves pagination completion."""
    require_source_operation(SOURCE_ID, "quarantine_collection")
    permissions = source_permission_snapshot(SOURCE_ID)
    if limit < 1 or max_pages < 1:
        raise ValueError("limit and max_pages must be positive")
    competition_rows = competitions or DEFAULT_COMPETITIONS
    if len(competition_rows) * max_pages > MAX_REQUESTS_PER_RUN:
        raise ValueError("Configured pagination exceeds the 48-request run budget")
    client = session or _UrllibSession()
    retrieved = retrieved_at_utc or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    all_events: list[dict[str, Any]] = []
    pages: list[dict[str, Any]] = []
    coverage: dict[str, Any] = {}
    errors: list[str] = []

    for competition in competition_rows:
        comp_id = int(competition["competition_id"])
        offset = 0
        complete = False
        page_count = 0
        comp_events: list[dict[str, Any]] = []
        page_hashes: set[str] = set()
        for _ in range(max_pages):
            params = {
                "competitionId": comp_id,
                "seasonYear": SEASON_YEAR,
                "limit": limit,
                "offset": offset,
            }
            response = client.get(
                API_ROOT,
                params=params,
                headers={"Accept": "application/json", "User-Agent": "OpenFooty-Data-Engine/1.0"},
                timeout=(10, 30),
            )
            response.raise_for_status()
            raw = response.content
            page_sha = hashlib.sha256(raw).hexdigest()
            if page_sha in page_hashes:
                errors.append(f"Repeated page payload for competition {comp_id} at offset {offset}")
                break
            page_hashes.add(page_sha)
            payload = response.json()
            if not isinstance(payload, list):
                errors.append(f"Unexpected UEFA response type for competition {comp_id} at offset {offset}")
                break
            page_count += 1
            pages.append({
                "competition_id": comp_id,
                "competition_slug": competition["slug"],
                "offset": offset,
                "limit": limit,
                "http_status": response.status_code,
                "returned": len(payload),
                "sha256": page_sha,
                "url": getattr(response, "url", None) or f"{API_ROOT}?competitionId={comp_id}&seasonYear={SEASON_YEAR}&limit={limit}&offset={offset}",
            })
            if not payload:
                complete = True
                break
            page_url = pages[-1]["url"]
            comp_events.extend(
                _normalise_match(
                    row,
                    expected_competition_id=comp_id,
                    competition_name=competition["name"],
                    source_url=page_url,
                    page_sha256=page_sha,
                )
                for row in payload
            )
            offset += len(payload)
        if not complete:
            errors.append(f"Pagination did not reach an empty page for competition {comp_id}")
        coverage[competition["slug"]] = {
            "competition_id": comp_id,
            "events": len(comp_events),
            "pages": page_count,
            "pagination_complete": complete,
        }
        all_events.extend(comp_events)

    event_id_counts = Counter(row["source_event_id"] for row in all_events if row["source_event_id"])
    duplicate_id_counts = {
        event_id: count for event_id, count in sorted(event_id_counts.items()) if count > 1
    }
    natural_keys = [
        (row["competition_id"], row["kickoff_utc"], row["home_team_id"], row["away_team_id"])
        for row in all_events
    ]
    natural_key_counts = Counter(key for key in natural_keys if key[1] and key[2] and key[3])
    duplicate_key_counts = {
        key: count for key, count in sorted(natural_key_counts.items(), key=lambda item: repr(item[0]))
        if count > 1
    }
    duplicate_ids = sorted(duplicate_id_counts)
    duplicate_keys = sorted(duplicate_key_counts)
    duplicate_events = [
        row for row in all_events
        if row["source_event_id"] in duplicate_id_counts
        or (row["competition_id"], row["kickoff_utc"], row["home_team_id"], row["away_team_id"])
        in duplicate_key_counts
    ]
    eligible_events = [
        row for row in all_events
        if row not in duplicate_events
    ]
    invalid_rows = [
        row for row in all_events
        if not row["source_event_id"] or not row["home_team_id"] or not row["away_team_id"]
        or not row["home_team"] or not row["away_team"] or not row["time_valid"]
        or not row["competition_id_matches"] or row["season_year"] != SEASON_YEAR or not row["status"]
    ]
    reference_check = _reference_comparison(eligible_events, reference)
    all_pages_complete = bool(coverage) and all(row["pagination_complete"] for row in coverage.values())
    all_competitions_present = bool(coverage) and all(row["events"] > 0 for row in coverage.values())
    overall_pass = (
        all_pages_complete and all_competitions_present and not errors
        and not duplicate_ids and not duplicate_keys and not invalid_rows
        and reference_check["pairings_matched"] == reference_check["official_fixtures_expected"]
        and reference_check["kickoff_matches"] == reference_check["official_fixtures_expected"]
    )
    return {
        "schema_version": 1,
        "report_type": "uefa_first_party_paginated_fixture_collection",
        "retrieved_at_utc": retrieved,
        "source": {
            "source_id": SOURCE_ID,
            "api_root": API_ROOT,
            "season_year": SEASON_YEAR,
            "source_permissions": permissions,
            "request_count": len(pages),
            "pages": pages,
            "competitions": competition_rows,
        },
        "summary": {
            "fixture_count": len(eligible_events),
            "retrieved_event_count": len(all_events),
            "duplicate_event_id_counts": duplicate_id_counts,
            "duplicate_natural_key_counts": [
                {"key": list(key), "count": count} for key, count in duplicate_key_counts.items()
            ],
            "duplicate_rows_quarantined": len(duplicate_events),
            "page_count": len(pages),
            "request_count": len(pages),
            "pagination_complete": all_pages_complete,
            "all_competitions_present": all_competitions_present,
            "duplicate_event_ids": len(duplicate_ids),
            "duplicate_natural_keys": len(duplicate_keys),
            "invalid_or_incomplete_events": len(invalid_rows),
            "reference_fixtures_expected": reference_check["official_fixtures_expected"],
            "reference_pairings_matched": reference_check["pairings_matched"],
            "reference_kickoff_matches": reference_check["kickoff_matches"],
            "coverage_by_competition": coverage,
            "overall_pass": overall_pass,
        },
        "reference_comparisons": reference_check["comparisons"],
        "duplicate_event_ids": duplicate_ids,
        "duplicate_event_id_counts": duplicate_id_counts,
        "duplicate_natural_key_counts": [
            {"key": list(key), "count": count} for key, count in duplicate_key_counts.items()
        ],
        "duplicate_events": duplicate_events,
        "duplicate_natural_keys": [list(key) for key in duplicate_keys],
        "invalid_events": invalid_rows,
        "errors": errors,
        "events": sorted(eligible_events, key=lambda row: (row["kickoff_utc"] or "", row["source_event_id"])),
        "production_use": {
            "canonical_ingestion": False,
            "training": False,
            "prediction": False,
            "ledger_writes": False,
        },
        "qualification": {
            "status": "QUARANTINE_ONLY",
            "reason": "First-party season fixture archive; full pagination and reference checks are diagnostic evidence only until competition-level identity, lifecycle, freshness and source-independence gates pass.",
        },
    }
