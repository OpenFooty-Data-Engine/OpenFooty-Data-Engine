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
USER_AGENT = "OpenFooty-Data-Engine/0.1 (+https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine)"
TIMEOUT_SECONDS = 25
MAX_RESPONSE_BYTES = 2_000_000
EXPECTED_FIELDS = ["gw", "date", "time", "home", "away"]
TIME_CONVENTION_NOTE = (
    "Publisher documents a fixed CET-1 convention; daylight-saving changes may make "
    "summer kickoff times one hour inaccurate. No UTC conversion is performed."
)

SOURCE_FILES = (
    {
        "competition_id": "esp-segunda",
        "competition_name": "Spanish Segunda División",
        "path": "data/ESP_2_segunda-division/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/ESP_2_segunda-division/fixtures_2627.csv"
        ),
        "upstream_sources": ["ESPN"],
    },
    {
        "competition_id": "ita-serie-b",
        "competition_name": "Italian Serie B",
        "path": "data/ITA_2_serie-b/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/ITA_2_serie-b/fixtures_2627.csv"
        ),
        "upstream_sources": ["ESPN"],
    },
    {
        "competition_id": "fra-ligue-2",
        "competition_name": "French Ligue 2",
        "path": "data/FRA_2_ligue-2/fixtures_2627.csv",
        "url": (
            "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/"
            "data/FRA_2_ligue-2/fixtures_2627.csv"
        ),
        "upstream_sources": ["fixturedownload", "ESPN"],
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


def _fixture_id(competition_id: str, home: str, away: str) -> str:
    identity = "|".join(
        (competition_id, SEASON, " ".join(home.casefold().split()), " ".join(away.casefold().split()))
    )
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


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
            f"{source_file['competition_id']} CSV header mismatch: {reader.fieldnames!r}"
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
                raise ValueError(f"row {row_number} has invalid kickoff time {source_time!r}") from error
            kickoff_local_time = source_time
            kickoff_time_quality = "time_present_timezone_unverified"
            times_present += 1

        fixture_id = _fixture_id(source_file["competition_id"], values["home"], values["away"])
        if fixture_id in seen_fixture_ids:
            raise ValueError(
                f"{source_file['competition_id']} has duplicate generated fixture identity "
                f"for {values['home']} v {values['away']}"
            )
        seen_fixture_ids.add(fixture_id)

        source_row = {key: values[key] for key in EXPECTED_FIELDS}
        record_hash = hashlib.sha256(
            json.dumps(source_row, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        fixtures.append(
            {
                "source_id": SOURCE_ID,
                "competition_id": source_file["competition_id"],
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
                "fixture_id_basis": "generated_competition_season_home_away_hash",
                "record_hash": record_hash,
                "source_row_number": row_number,
                "status": "unknown",
                "status_basis": "source_file_has_no_status_field",
                "future_date_candidate": source_date > today,
                "same_day_date_candidate": source_date == today,
                "past_date_candidate": source_date < today,
                "source_url": source_file["url"],
                "upstream_sources": source_file["upstream_sources"],
                "retrieved_at_utc": retrieved_at.astimezone(timezone.utc).isoformat().replace(
                    "+00:00", "Z"
                ),
                "source_payload_sha256": payload_sha256,
            }
        )

    if not fixtures:
        raise ValueError(f"{source_file['competition_id']} fixture file contains no rows")

    dates = [item["source_date"] for item in fixtures]
    summary = {
        "competition_id": source_file["competition_id"],
        "competition": source_file["competition_name"],
        "source_file_path": source_file["path"],
        "source_url": source_file["url"],
        "upstream_sources": source_file["upstream_sources"],
        "row_count": len(fixtures),
        "unique_generated_fixture_ids": len(seen_fixture_ids),
        "duplicate_generated_fixture_ids": len(fixtures) - len(seen_fixture_ids),
        "source_record_ids_missing": len(fixtures),
        "unknown_status_count": len(fixtures),
        "future_date_candidate_count": sum(item["future_date_candidate"] for item in fixtures),
        "same_day_date_candidate_count": sum(item["same_day_date_candidate"] for item in fixtures),
        "past_date_candidate_count": sum(item["past_date_candidate"] for item in fixtures),
        "time_present_count": times_present,
        "unverified_00_00_count": unverified_zero_times,
        "missing_time_count": missing_times,
        "date_min": min(dates),
        "date_max": max(dates),
        "payload_sha256": payload_sha256,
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
        raise ValueError("source returned HTML instead of the allowlisted CSV")
    return status, body, headers


def collect_quarantine(
    output_dir: str | Path,
    *,
    control_path: str | Path | None = None,
    opener: Callable = urlopen,
    retrieved_at: datetime | None = None,
) -> dict:
    """Collect three allowlisted fixture CSVs to quarantine; never canonical storage."""
    control = control_path or source_control.CONFIG_PATH
    source_control.require_source_operation(SOURCE_ID, "quarantine_collection", path=control)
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

    for source_file in SOURCE_FILES:
        source_control.require_source_operation(SOURCE_ID, "quarantine_collection", path=control)
        status, body, headers = _fetch(source_file["url"], opener=opener)
        if status != 200:
            raise RuntimeError(
                f"{source_file['competition_id']} source returned HTTP {status}"
            )
        if not body:
            raise ValueError(f"{source_file['competition_id']} source returned an empty payload")
        payload_hash = hashlib.sha256(body).hexdigest()
        fixtures, summary = parse_fixture_csv(
            body,
            source_file=source_file,
            retrieved_at=retrieved_at,
            payload_sha256=payload_hash,
        )
        raw_name = f"{source_file['competition_id']}_fixtures_2627_{payload_hash[:12]}.csv"
        raw_path = raw_dir / raw_name
        raw_path.write_bytes(body)
        summary["raw_file"] = f"raw/{raw_name}"
        summary["response_headers"] = headers
        summaries.append(summary)
        raw_files.append(
            {
                "competition_id": source_file["competition_id"],
                "path": f"raw/{raw_name}",
                "bytes": len(body),
                "sha256": payload_hash,
            }
        )
        all_fixtures.extend(fixtures)

    report = {
        "report_id": "open_matchday_quarantine_collection",
        "generated_at_utc": retrieved_at.isoformat().replace("+00:00", "Z"),
        "source_id": SOURCE_ID,
        "season": SEASON,
        "source_status": "QUARANTINE_ONLY",
        "operation": "quarantine_collection",
        "publisher": "oladeeayo/open-matchday",
        "publisher_url": "https://github.com/oladeeayo/open-matchday",
        "publisher_attribution_required": True,
        "license_scope": "informational non-commercial use with attribution; upstream provider terms remain applicable",
        "collection_policy": {
            "max_runs_per_iso_week": 2,
            "direct_upstream_provider_requests": False,
            "allowlisted_competition_files_only": True,
        },
        "publisher_requests_attempted": len(SOURCE_FILES),
        "upstream_provider_requests_attempted": 0,
        "raw_files": raw_files,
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
        json.dumps({key: value for key, value in report.items() if key != "fixtures"}, indent=2)
        + "\n",
        encoding="utf-8",
    )
    return {
        "source_id": SOURCE_ID,
        "decision": "QUARANTINE_COLLECTION_CAPTURED",
        "publisher_requests_attempted": len(SOURCE_FILES),
        "upstream_provider_requests_attempted": 0,
        "fixture_count": len(all_fixtures),
        "raw_files": raw_files,
        "output_dir": str(output),
        "canonical_ingestion": False,
        "prediction_use_authorized": False,
        "training_use_authorized": False,
        "storage_boundary": "quarantine_only",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="data/quarantine/open-matchday")
    parser.add_argument("--control-path")
    args = parser.parse_args()
    result = collect_quarantine(args.output_dir, control_path=args.control_path)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
