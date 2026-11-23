"""Quarantine-only fixture snapshots from the open-matchday public GitHub dataset."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Callable
from urllib.request import Request, urlopen

from . import source_control

SOURCE_ID = "open-matchday"
SEASON = "2026/27"
USER_AGENT = (
    "OpenFooty-Data-Engine/0.1 "
    "(+https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine)"
)
TIMEOUT_SECONDS = 25
MAX_RESPONSE_BYTES = 2_000_000
LEAGUE_INDEX_URL = (
    "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/LEAGUE_INDEX.md"
)
DISCLAIMER_URL = (
    "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/DISCLAIMER.md"
)
EXPECTED_FIELDS = ["gw", "date", "time", "home", "away"]
TIME_CONVENTION_NOTE = (
    "Publisher documents a fixed CET-1 convention; daylight-saving changes may make "
    "summer kickoff times one hour inaccurate. No UTC conversion is performed."
)

SOURCE_FILES = (
    {
        "competition_id": "esp-segunda",
        "target_competition_id": "esp-segunda-division",
        "collection_approved": True,
        "competition_name": "Spanish Segunda División",
        "folder": "ESP_2_segunda-division", "index_league_name": "Segunda División",
        "country": "Spain", "fixture_spine": "current round",
        "path": "data/ESP_2_segunda-division/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/ESP_2_segunda-division/fixtures_2627.csv"
        ),
        "upstream_sources": ["ESPN"],
    },
    {
        "competition_id": "ita-serie-b",
        "target_competition_id": "it-serie-b",
        "collection_approved": True,
        "competition_name": "Italian Serie B",
        "folder": "ITA_2_serie-b", "index_league_name": "Serie B",
        "country": "Italy", "fixture_spine": "current round",
        "path": "data/ITA_2_serie-b/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/ITA_2_serie-b/fixtures_2627.csv"
        ),
        "upstream_sources": ["ESPN"],
    },
    {
        "competition_id": "fra-ligue-2",
        "target_competition_id": "fr-ligue-2",
        "collection_approved": True,
        "competition_name": "French Ligue 2",
        "folder": "FRA_2_ligue-2", "index_league_name": "Ligue 2",
        "country": "France", "fixture_spine": "full season",
        "path": "data/FRA_2_ligue-2/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/FRA_2_ligue-2/fixtures_2627.csv"
        ),
        "upstream_sources": ["fixturedownload", "ESPN"],
    },
    {
        "competition_id": "eng-premier-league",
        "target_competition_id": "eng-premier-league",
        "collection_approved": False,
        "competition_name": "Premier League",
        "folder": "ENG_1_premier-league", "index_league_name": "Premier League",
        "country": "England", "fixture_spine": "full season",
        "path": "data/ENG_1_premier-league/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/ENG_1_premier-league/fixtures_2627.csv"
        ),
        "upstream_sources": ["fixturedownload", "ESPN", "fd.co.uk"],
    },
    {
        "competition_id": "esp-la-liga",
        "target_competition_id": "esp-la-liga",
        "collection_approved": False,
        "competition_name": "La Liga",
        "folder": "ESP_1_la-liga", "index_league_name": "La Liga",
        "country": "Spain", "fixture_spine": "full season",
        "path": "data/ESP_1_la-liga/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/ESP_1_la-liga/fixtures_2627.csv"
        ),
        "upstream_sources": ["fixturedownload", "ESPN", "fd.co.uk"],
    },
    {
        "competition_id": "ger-bundesliga",
        "target_competition_id": "de-bundesliga",
        "collection_approved": False,
        "competition_name": "Bundesliga",
        "folder": "GER_1_bundesliga", "index_league_name": "Bundesliga",
        "country": "Germany", "fixture_spine": "full season",
        "path": "data/GER_1_bundesliga/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/GER_1_bundesliga/fixtures_2627.csv"
        ),
        "upstream_sources": ["OpenLigaDB", "fixturedownload", "ESPN", "fd.co.uk"],
    },
    {
        "competition_id": "ita-serie-a",
        "target_competition_id": "it-serie-a",
        "collection_approved": False,
        "competition_name": "Serie A",
        "folder": "ITA_1_serie-a", "index_league_name": "Serie A",
        "country": "Italy", "fixture_spine": "full season",
        "path": "data/ITA_1_serie-a/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/ITA_1_serie-a/fixtures_2627.csv"
        ),
        "upstream_sources": ["fixturedownload", "ESPN", "fd.co.uk"],
    },
    {
        "competition_id": "fra-ligue-1",
        "target_competition_id": "fr-ligue-1",
        "collection_approved": False,
        "competition_name": "Ligue 1",
        "folder": "FRA_1_ligue-1", "index_league_name": "Ligue 1",
        "country": "France", "fixture_spine": "full season",
        "path": "data/FRA_1_ligue-1/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/FRA_1_ligue-1/fixtures_2627.csv"
        ),
        "upstream_sources": ["fixturedownload", "ESPN", "fd.co.uk"],
    },
    {
        "competition_id": "uefa-champions-league",
        "target_competition_id": "uefa-champions-league",
        "collection_approved": False,
        "competition_name": "UEFA Champions League",
        "folder": "UEFA_1_champions-league",
        "index_league_name": "UEFA Champions League",
        "country": "UEFA", "fixture_spine": "full season",
        "path": "data/UEFA_1_champions-league/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/UEFA_1_champions-league/fixtures_2627.csv"
        ),
        "upstream_sources": ["fixturedownload", "ESPN", "Soccerway"],
        "include_round_in_fixture_id": True,
    },
    {
        "competition_id": "uefa-europa-league",
        "target_competition_id": "uefa-europa-league",
        "collection_approved": False,
        "competition_name": "UEFA Europa League",
        "folder": "UEFA_1_europa-league",
        "index_league_name": "UEFA Europa League",
        "country": "UEFA", "fixture_spine": "full season",
        "path": "data/UEFA_1_europa-league/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/UEFA_1_europa-league/fixtures_2627.csv"
        ),
        "upstream_sources": ["fixturedownload", "ESPN", "Soccerway"],
        "include_round_in_fixture_id": True,
    },
    {
        "competition_id": "uefa-conference-league",
        "target_competition_id": "uefa-conference-league",
        "collection_approved": False,
        "competition_name": "UEFA Conference League",
        "folder": "UEFA_1_conference-league",
        "index_league_name": "UEFA Conference League",
        "country": "UEFA", "fixture_spine": "full season",
        "path": "data/UEFA_1_conference-league/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/UEFA_1_conference-league/fixtures_2627.csv"
        ),
        "upstream_sources": ["fixturedownload", "ESPN", "Soccerway"],
        "include_round_in_fixture_id": True,
    },
    {
        "competition_id": "eng-championship",
        "target_competition_id": "eng-championship",
        "collection_approved": False,
        "competition_name": "EFL Championship",
        "folder": "ENG_2_championship", "index_league_name": "EFL Championship",
        "country": "England", "fixture_spine": "full season",
        "path": "data/ENG_2_championship/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/ENG_2_championship/fixtures_2627.csv"
        ),
        "upstream_sources": ["fixturedownload", "ESPN", "fd.co.uk"],
    },
    {
        "competition_id": "sco-premiership",
        "target_competition_id": "sco-premiership",
        "collection_approved": False,
        "competition_name": "Scottish Premiership",
        "folder": "SCO_1_premiership", "index_league_name": "Scottish Premiership",
        "country": "Scotland", "fixture_spine": "full season",
        "path": "data/SCO_1_premiership/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/SCO_1_premiership/fixtures_2627.csv"
        ),
        "upstream_sources": ["fixturedownload", "ESPN", "fd.co.uk"],
    },
    {
        "competition_id": "ger-2-bundesliga",
        "target_competition_id": "de-2-bundesliga",
        "collection_approved": False,
        "competition_name": "2. Bundesliga",
        "folder": "GER_2_2-bundesliga", "index_league_name": "2. Bundesliga",
        "country": "Germany", "fixture_spine": "full season",
        "path": "data/GER_2_2-bundesliga/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/GER_2_2-bundesliga/fixtures_2627.csv"
        ),
        "upstream_sources": ["OpenLigaDB", "ESPN", "fd.co.uk"],
    },
    {
        "competition_id": "pt-primeira-liga",
        "target_competition_id": "pt-primeira-liga",
        "collection_approved": False,
        "competition_name": "Primeira Liga",
        "folder": "POR_1_primeira-liga", "index_league_name": "Primeira Liga",
        "country": "Portugal", "fixture_spine": "full season",
        "path": "data/POR_1_primeira-liga/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/POR_1_primeira-liga/fixtures_2627.csv"
        ),
        "upstream_sources": ["fixturedownload", "ESPN", "fd.co.uk"],
    },
    {
        "competition_id": "ned-eredivisie",
        "target_competition_id": "nl-eredivisie",
        "collection_approved": False,
        "competition_name": "Eredivisie",
        "folder": "NED_1_eredivisie", "index_league_name": "Eredivisie",
        "country": "Netherlands", "fixture_spine": "full season",
        "path": "data/NED_1_eredivisie/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/NED_1_eredivisie/fixtures_2627.csv"
        ),
        "upstream_sources": ["fixturedownload", "ESPN", "fd.co.uk"],
    },
    {
        "competition_id": "tur-super-lig",
        "target_competition_id": "tr-super-lig",
        "collection_approved": False,
        "competition_name": "Süper Lig",
        "folder": "TUR_1_super-lig", "index_league_name": "Süper Lig",
        "country": "Turkey", "fixture_spine": "full season",
        "path": "data/TUR_1_super-lig/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/TUR_1_super-lig/fixtures_2627.csv"
        ),
        "upstream_sources": ["fixturedownload", "ESPN", "fd.co.uk"],
    },
)


def _parse_source_date(value: str) -> date:
    value = value.strip()
    try:
        return date.fromisoformat(value)
    except ValueError:
        for pattern in ("%d/%m/%Y", "%d/%m/%y"):
            try:
                return datetime.strptime(value, pattern).date()
            except ValueError:
                continue
    raise ValueError(f"unsupported fixture date: {value!r}")


def _fixture_id(
    competition_id: str,
    home: str,
    away: str,
    *,
    round_value: str | None = None,
    include_round: bool = False,
) -> str:
    identity_fields = [competition_id, SEASON]
    if include_round:
        identity_fields.append(" ".join((round_value or "").casefold().split()))
    identity_fields.extend(
        (" ".join(home.casefold().split()), " ".join(away.casefold().split()))
    )
    return hashlib.sha256("|".join(identity_fields).encode("utf-8")).hexdigest()


def parse_fixture_csv(
    body: bytes,
    *,
    source_file: dict,
    retrieved_at: datetime,
    payload_sha256: str,
) -> tuple[list[dict], dict]:
    """Parse a fixtures-only CSV without inventing status, IDs or timezone."""
    text = body.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if reader.fieldnames != EXPECTED_FIELDS:
        raise ValueError(
            f"{source_file['competition_id']} CSV header mismatch: "
            f"{reader.fieldnames!r}"
        )

    fixtures: list[dict] = []
    seen_fixture_ids: set[str] = set()
    times_present = 0
    unverified_zero_times = 0
    missing_times = 0
    today = retrieved_at.date()

    for row_number, raw in enumerate(reader, start=2):
        if not any((value or "").strip() for value in raw.values()):
            continue
        values = {key: (raw.get(key) or "").strip() for key in EXPECTED_FIELDS}
        if not values["home"] or not values["away"]:
            raise ValueError(f"row {row_number} has an empty home or away team")
        if values["home"].casefold() == values["away"].casefold():
            raise ValueError(f"row {row_number} has identical home and away teams")

        source_date = _parse_source_date(values["date"])
        source_time = values["time"]
        if source_time == "":
            kickoff_local_time = None
            kickoff_time_quality = "missing"
            missing_times += 1
        elif source_time == "00:00":
            kickoff_local_time = None
            kickoff_time_quality = "unverified_00_00"
            unverified_zero_times += 1
        else:
            try:
                datetime.strptime(source_time, "%H:%M")
            except ValueError as error:
                raise ValueError(
                    f"row {row_number} has invalid kickoff time {source_time!r}"
                ) from error
            kickoff_local_time = source_time
            kickoff_time_quality = "time_present_timezone_unverified"
            times_present += 1

        include_round = bool(source_file.get("include_round_in_fixture_id", False))
        fixture_id = _fixture_id(
            source_file["competition_id"],
            values["home"],
            values["away"],
            round_value=values["gw"],
            include_round=include_round,
        )
        if fixture_id in seen_fixture_ids:
            raise ValueError(
                f"{source_file['competition_id']} has duplicate generated "
                "fixture identity "
                f"for {values['home']} v {values['away']}"
            )
        seen_fixture_ids.add(fixture_id)

        source_row = {key: values[key] for key in EXPECTED_FIELDS}
        record_hash = hashlib.sha256(
            json.dumps(
                source_row, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
        ).hexdigest()
        fixtures.append(
            {
                "source_id": SOURCE_ID,
                "competition_id": source_file["competition_id"],
                "target_competition_id": source_file["target_competition_id"],
                "collection_approved": True,
                "competition": source_file["competition_name"],
                "season": SEASON,
                "round": values["gw"] or None,
                "source_date": source_date.isoformat(),
                "source_time": source_time or None,
                "kickoff_local_time": kickoff_local_time,
                "kickoff_timezone_id": None,
                "kickoff_utc": None,
                "kickoff_time_quality": kickoff_time_quality,
                "time_convention_note": TIME_CONVENTION_NOTE,
                "home_team": values["home"],
                "away_team": values["away"],
                "source_record_id": None,
                "source_record_id_status": "not_provided_by_source",
                "fixture_id": fixture_id,
                "fixture_id_basis": (
                    "generated_competition_season_round_home_away_hash"
                    if include_round else "generated_competition_season_home_away_hash"
                ),
                "record_hash": record_hash,
                "source_row_number": row_number,
                "status": "unknown",
                "status_basis": "source_file_has_no_status_field",
                "future_date_candidate": source_date > today,
                "same_day_date_candidate": source_date == today,
                "past_date_candidate": source_date < today,
                "source_url": source_file["url"],
                "upstream_sources": source_file["upstream_sources"],
                "retrieved_at_utc": (
                    retrieved_at.astimezone(timezone.utc)
                    .isoformat()
                    .replace("+00:00", "Z")
                ),
                "source_payload_sha256": payload_sha256,
            }
        )

    if not fixtures:
        raise ValueError(
            f"{source_file['competition_id']} fixture file contains no rows"
        )

    dates = [item["source_date"] for item in fixtures]
    summary = {
        "competition_id": source_file["competition_id"],
        "target_competition_id": source_file["target_competition_id"],
        "collection_approved": True,
        "competition": source_file["competition_name"],
        "source_file_path": source_file["path"],
        "source_url": source_file["url"],
        "upstream_sources": source_file["upstream_sources"],
        "row_count": len(fixtures),
        "unique_generated_fixture_ids": len(seen_fixture_ids),
        "duplicate_generated_fixture_ids": len(fixtures) - len(seen_fixture_ids),
        "source_record_ids_missing": len(fixtures),
        "unknown_status_count": len(fixtures),
        "future_date_candidate_count": sum(
            item["future_date_candidate"] for item in fixtures
        ),
        "same_day_date_candidate_count": sum(
            item["same_day_date_candidate"] for item in fixtures
        ),
        "past_date_candidate_count": sum(
            item["past_date_candidate"] for item in fixtures
        ),
        "time_present_count": times_present,
        "unverified_00_00_count": unverified_zero_times,
        "missing_time_count": missing_times,
        "date_min": min(dates),
        "date_max": max(dates),
        "payload_sha256": payload_sha256,
        "fixture_id_round_included": bool(
            source_file.get("include_round_in_fixture_id", False)
        ),
    }
    return fixtures, summary


def _fetch(url: str, *, opener: Callable = urlopen) -> tuple[int, bytes, dict]:
    request = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/csv, text/plain;q=0.9, */*;q=0.8",
        },
    )
    with opener(request, timeout=TIMEOUT_SECONDS) as response:
        status = getattr(response, "status", response.getcode())
        body = response.read(MAX_RESPONSE_BYTES + 1)
        headers = dict(response.headers.items())
    if len(body) > MAX_RESPONSE_BYTES:
        raise ValueError(f"source response exceeded {MAX_RESPONSE_BYTES} bytes")
    content_type = next(
        (value for key, value in headers.items() if key.casefold() == "content-type"),
        "",
    )
    if "text/html" in content_type.casefold():
        raise ValueError("source returned HTML instead of the expected text payload")
    return status, body, headers



def parse_league_index(markdown: str) -> dict[str, dict]:
    """Parse the publisher's generated league table without executing upstream code."""
    entries: dict[str, dict] = {}
    backtick = chr(96)
    for line in markdown.splitlines():
        line = line.strip()
        if not line.startswith("| " + backtick):
            continue
        parts = [part.strip() for part in line.strip("|").split("|")]
        if len(parts) < 6:
            continue
        folder = parts[0].strip(backtick)
        if not folder:
            continue
        entries[folder] = {
            "folder": folder,
            "league": parts[1],
            "country": parts[2],
            "sources": [
                value.strip() for value in parts[3].split("+") if value.strip()
            ],
            "fixture_spine": parts[5],
        }
    return entries


def _fetch_publisher_metadata(
    name: str,
    url: str,
    output_dir: Path,
    *,
    opener: Callable,
    retrieved_at: datetime,
) -> dict:
    status, body, headers = _fetch(url, opener=opener)
    if status != 200:
        raise RuntimeError(f"publisher metadata {name} returned HTTP {status}")
    if not body:
        raise ValueError(f"publisher metadata {name} returned an empty payload")
    payload_hash = hashlib.sha256(body).hexdigest()
    raw_name = f"{name}_{payload_hash[:12]}.md"
    raw_path = output_dir / "metadata" / raw_name
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path.write_bytes(body)
    return {
        "name": name,
        "source_url": url,
        "retrieved_at_utc": retrieved_at.isoformat().replace("+00:00", "Z"),
        "bytes": len(body),
        "sha256": payload_hash,
        "raw_file": f"metadata/{raw_name}",
        "response_headers": headers,
    }


def _validate_source_registry(
    source_files: tuple[dict, ...], index: dict[str, dict]
) -> list[dict]:
    snapshot: list[dict] = []
    for source_file in source_files:
        entry = index.get(source_file["folder"])
        if entry is None:
            raise ValueError(
                f"{source_file['folder']} is absent from the current publisher "
                "league index"
            )
        expected = {
            "league": source_file["index_league_name"],
            "country": source_file["country"],
            "sources": source_file["upstream_sources"],
            "fixture_spine": source_file["fixture_spine"],
        }
        observed = {key: entry[key] for key in expected}
        if observed != expected:
            raise ValueError(
                f"{source_file['folder']} publisher source registry changed: "
                f"expected {expected!r}, observed {observed!r}"
            )
        snapshot.append({
            **entry,
            "source_competition_id": source_file["competition_id"],
            "target_competition_id": source_file["target_competition_id"],
            "collection_approved": source_file["collection_approved"],
            "registry_match": True,
        })
    return snapshot


def collect_quarantine(
    output_dir: str | Path,
    *,
    control_path: str | Path | None = None,
    opener: Callable = urlopen,
    retrieved_at: datetime | None = None,
) -> dict:
    """Collect 18 allowlisted fixture CSVs and publisher metadata to quarantine."""
    control = control_path or source_control.CONFIG_PATH
    source_control.require_source_operation(
        SOURCE_ID, "quarantine_collection", path=control
    )
    retrieved_at = retrieved_at or datetime.now(timezone.utc)
    if retrieved_at.tzinfo is None or retrieved_at.utcoffset() is None:
        raise ValueError("retrieved_at must be timezone-aware")
    retrieved_at = retrieved_at.astimezone(timezone.utc)

    output = Path(output_dir)
    raw_dir = output / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    all_fixtures: list[dict] = []
    summaries: list[dict] = []
    raw_files: list[dict] = []

    metadata_files = [
        _fetch_publisher_metadata(
            "league_index",
            LEAGUE_INDEX_URL,
            output,
            opener=opener,
            retrieved_at=retrieved_at,
        ),
        _fetch_publisher_metadata(
            "disclaimer",
            DISCLAIMER_URL,
            output,
            opener=opener,
            retrieved_at=retrieved_at,
        ),
    ]
    index_path = output / metadata_files[0]["raw_file"]
    index_entries = parse_league_index(index_path.read_text(encoding="utf-8-sig"))
    source_registry_snapshot = _validate_source_registry(SOURCE_FILES, index_entries)
    collection_files = tuple(
        item for item in SOURCE_FILES if item["collection_approved"]
    )
    not_collected_competitions = [
        {
            "source_competition_id": item["competition_id"],
            "target_competition_id": item["target_competition_id"],
            "competition": item["competition_name"],
            "reason": "UPSTREAM_RIGHTS_REVIEW_REQUIRED",
        }
        for item in SOURCE_FILES
        if not item["collection_approved"]
    ]

    failed_competitions: list[dict] = []
    error_files: list[dict] = []

    for source_file in collection_files:
        source_control.require_source_operation(
            SOURCE_ID, "quarantine_collection", path=control
        )
        competition_id = source_file["competition_id"]
        try:
            status, body, headers = _fetch(source_file["url"], opener=opener)
        except Exception as error:
            failed_competitions.append({
                "competition_id": competition_id,
                "source_url": source_file["url"],
                "failure_type": "transport_or_response_error",
                "http_status": None,
                "error": f"{type(error).__name__}: {error}",
            })
            continue

        payload_hash = hashlib.sha256(body).hexdigest()
        if status != 200:
            error_file = None
            if body:
                error_name = f"{competition_id}_http_{status}_{payload_hash[:12]}.body"
                error_path = output / "errors" / error_name
                error_path.parent.mkdir(parents=True, exist_ok=True)
                error_path.write_bytes(body)
                error_file = f"errors/{error_name}"
                error_files.append({
                    "competition_id": competition_id,
                    "path": error_file,
                    "bytes": len(body),
                    "sha256": payload_hash,
                })
            failed_competitions.append({
                "competition_id": competition_id,
                "source_url": source_file["url"],
                "failure_type": "http_error",
                "http_status": status,
                "body_bytes": len(body),
                "body_sha256": payload_hash,
                "raw_error_file": error_file,
            })
            continue
        if not body:
            failed_competitions.append({
                "competition_id": competition_id,
                "source_url": source_file["url"],
                "failure_type": "empty_payload",
                "http_status": status,
            })
            continue

        raw_name = (
            f"{competition_id}_fixtures_2627_{payload_hash[:12]}.csv"
        )
        raw_path = raw_dir / raw_name
        raw_path.write_bytes(body)
        raw_file_record = {
            "competition_id": competition_id,
            "path": f"raw/{raw_name}",
            "bytes": len(body),
            "sha256": payload_hash,
        }
        raw_files.append(raw_file_record)

        try:
            fixtures, summary = parse_fixture_csv(
                body,
                source_file=source_file,
                retrieved_at=retrieved_at,
                payload_sha256=payload_hash,
            )
        except Exception as error:
            failed_competitions.append({
                "competition_id": competition_id,
                "source_url": source_file["url"],
                "failure_type": "parse_error",
                "http_status": status,
                "body_bytes": len(body),
                "body_sha256": payload_hash,
                "raw_file": raw_file_record["path"],
                "error": f"{type(error).__name__}: {error}",
            })
            continue

        summary["raw_file"] = f"raw/{raw_name}"
        summary["response_headers"] = headers
        summaries.append(summary)
        all_fixtures.extend(fixtures)

    report = {
        "report_id": "open_matchday_quarantine_collection",
        "collection_status": (
            "complete_for_approved_scope"
            if not failed_competitions and len(summaries) == len(collection_files)
            else "partial_for_approved_scope"
        ),
        "generated_at_utc": retrieved_at.isoformat().replace("+00:00", "Z"),
        "source_id": SOURCE_ID,
        "season": SEASON,
        "source_status": "QUARANTINE_ONLY",
        "operation": "quarantine_collection",
        "publisher": "oladeeayo/open-matchday",
        "publisher_url": "https://github.com/oladeeayo/open-matchday",
        "publisher_attribution_required": True,
        "license_scope": (
            "informational non-commercial use with attribution; "
            "upstream provider terms remain applicable"
        ),
        "collection_policy": {
            "max_runs_per_iso_week": 2,
            "direct_upstream_provider_requests": False,
            "allowlisted_competition_files_only": True,
            "publisher_metadata_snapshots_required": True,
            "source_registry_must_match_allowlist": True,
            "collection_approved_scope_only": True,
            "unapproved_target_competitions_skipped": True,
        },
        "publisher_requests_attempted": len(collection_files) + len(metadata_files),
        "upstream_provider_requests_attempted": 0,
        "competition_files_expected": len(collection_files),
        "competition_files_collected": len(summaries),
        "competition_files_failed": len(failed_competitions),
        "publisher_metadata_files": metadata_files,
        "source_registry_snapshot": source_registry_snapshot,
        "target_competition_ids": [
            item["target_competition_id"] for item in SOURCE_FILES
        ],
        "collection_approved_target_competition_ids": [
            item["target_competition_id"] for item in collection_files
        ],
        "not_collected_competitions": not_collected_competitions,
        "raw_files": raw_files,
        "error_files": error_files,
        "failed_competitions": failed_competitions,
        "competitions": summaries,
        "fixture_count": len(all_fixtures),
        "fixtures": all_fixtures,
        "canonical_ingestion": False,
        "redistribution_authorized": False,
        "training_use_authorized": False,
        "prediction_use_authorized": False,
        "storage_boundary": "quarantine_only",
    }
    (output / "fixtures.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (output / "collection_report.json").write_text(
        json.dumps(
            {key: value for key, value in report.items() if key != "fixtures"},
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return {
        "source_id": SOURCE_ID,
        "decision": (
            "QUARANTINE_COLLECTION_CAPTURED"
            if not failed_competitions and len(summaries) == len(collection_files)
            else "QUARANTINE_COLLECTION_PARTIAL"
        ),
        "collection_status": (
            "complete_for_approved_scope"
            if not failed_competitions and len(summaries) == len(collection_files)
            else "partial_for_approved_scope"
        ),
        "publisher_requests_attempted": len(collection_files) + len(metadata_files),
        "upstream_provider_requests_attempted": 0,
        "competition_files_expected": len(collection_files),
        "competition_files_collected": len(summaries),
        "competition_files_failed": len(failed_competitions),
        "fixture_count": len(all_fixtures),
        "publisher_metadata_files": metadata_files,
        "source_registry_snapshot": source_registry_snapshot,
        "target_competition_ids": [
            item["target_competition_id"] for item in SOURCE_FILES
        ],
        "collection_approved_target_competition_ids": [
            item["target_competition_id"] for item in collection_files
        ],
        "not_collected_competitions": not_collected_competitions,
        "raw_files": raw_files,
        "error_files": error_files,
        "failed_competitions": failed_competitions,
        "output_dir": str(output),
        "canonical_ingestion": False,
        "prediction_use_authorized": False,
        "training_use_authorized": False,
        "storage_boundary": "quarantine_only",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="data/quarantine/open-matchday")
    parser.add_argument("--control-path")
    args = parser.parse_args()
    result = collect_quarantine(args.output_dir, control_path=args.control_path)
    print(json.dumps(result, indent=2))
    return 0 if result["decision"] == "QUARANTINE_COLLECTION_CAPTURED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
