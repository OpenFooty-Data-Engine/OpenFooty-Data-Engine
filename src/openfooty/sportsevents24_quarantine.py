"""Quarantine-only Saudi Pro League fixtures from the public SportsEvents24 API."""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Callable
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from . import source_control

SOURCE_ID = "sportsevents24"
COMPETITION_ID = "saudi-pro-league"
SEASON = "2026/27"
TOURNAMENT_ID = 5473
TOURNAMENT_NAME = "Roshn Saudi League 2026/27"
API_URL = "https://sportsevents24.com/api/v1/events"
USER_AGENT = "OpenFooty-Data-Engine/0.1 (+https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine)"
TIMEOUT_SECONDS = 25
MAX_RESPONSE_BYTES = 2_000_000
PAGE_SIZE = 100
MAX_PAGES = 5
MAX_TRANSIENT_RETRIES = 2
TRANSIENT_HTTP_STATUSES = {500, 502, 503, 504}
MIN_REQUEST_INTERVAL_SECONDS = 6.1
MAX_FUTURE_DAYS = 30


def _request(url: str, *, opener: Callable = urlopen) -> tuple[int, bytes, dict[str, str]]:
    request = Request(
        url,
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
        method="GET",
    )
    try:
        with opener(request, timeout=TIMEOUT_SECONDS) as response:
            status = int(getattr(response, "status", 200))
            body = response.read(MAX_RESPONSE_BYTES + 1)
            headers = dict(response.headers.items())
    except HTTPError as error:
        status = int(error.code)
        body = error.read(MAX_RESPONSE_BYTES + 1)
        headers = dict(error.headers.items()) if error.headers else {}
    if len(body) > MAX_RESPONSE_BYTES:
        raise ValueError("SportsEvents24 response exceeded the 2 MB safety limit")
    return status, body, headers


def _retry_delay_seconds(headers: dict[str, str], retry_index: int) -> float:
    """Return a bounded-backoff delay that never violates Retry-After."""
    delay = MIN_REQUEST_INTERVAL_SECONDS * (2 ** retry_index)
    retry_after = next(
        (value for key, value in headers.items() if key.casefold() == "retry-after"),
        None,
    )
    if retry_after:
        try:
            delay = max(delay, float(retry_after))
        except (TypeError, ValueError):
            try:
                retry_at = parsedate_to_datetime(retry_after)
                if retry_at.tzinfo is None:
                    retry_at = retry_at.replace(tzinfo=timezone.utc)
                delay = max(
                    delay,
                    (retry_at.astimezone(timezone.utc) - datetime.now(timezone.utc)).total_seconds(),
                )
            except (TypeError, ValueError, OverflowError):
                pass
    return max(0.0, delay)


def _window(
    retrieved_at: datetime,
    from_date: str | None,
    to_date: str | None,
) -> tuple[date, date]:
    if retrieved_at.tzinfo is None or retrieved_at.utcoffset() is None:
        raise ValueError("retrieved_at must be timezone-aware")
    today = retrieved_at.astimezone(timezone.utc).date()
    start = date.fromisoformat(from_date) if from_date else today
    end = date.fromisoformat(to_date) if to_date else today + timedelta(days=7)
    if start < today - timedelta(days=7):
        raise ValueError("from_date cannot be more than seven days in the past")
    if end > today + timedelta(days=MAX_FUTURE_DAYS):
        raise ValueError("to_date cannot be more than 30 days in the future")
    if end <= start:
        raise ValueError("to_date must be later than from_date")
    return start, end


def _normalize_event(event: dict, *, page_sha256: str, retrieved_at: str) -> dict:
    return {
        "source_id": SOURCE_ID,
        "competition_id": COMPETITION_ID,
        "season": SEASON,
        "provider_event_id": str(event["id"]) if event.get("id") is not None else None,
        "provider_tournament_id": event.get("tournamentId"),
        "provider_tournament_name": event.get("tournament"),
        "home_team": event.get("teamHome"),
        "away_team": event.get("teamAway"),
        "kickoff_utc": event.get("startsAt"),
        "local_kickoff": event.get("localStartsAt"),
        "timezone": event.get("timeZone"),
        "timezone_confidence": event.get("timeZoneConfidence"),
        "venue": event.get("location"),
        "result_text": event.get("result"),
        "provider_category": event.get("category"),
        "lifecycle_status": "unknown",
        "updated_at_utc": event.get("updatedAt"),
        "raw_page_sha256": page_sha256,
        "retrieved_at_utc": retrieved_at,
    }


def collect_quarantine(
    output_dir: str | Path,
    *,
    control_path: str | Path | None = None,
    opener: Callable = urlopen,
    retrieved_at: datetime | None = None,
    from_date: str | None = None,
    to_date: str | None = None,
    sleep: Callable = time.sleep,
) -> dict:
    control = Path(control_path) if control_path is not None else None
    source_control.require_source_operation(
        SOURCE_ID, "quarantine_collection", path=control
    )
    retrieved_at = retrieved_at or datetime.now(timezone.utc)
    start, end = _window(retrieved_at, from_date, to_date)
    retrieved_text = retrieved_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    output = Path(output_dir)
    raw_dir = output / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    base_params = {
        "tournament_id": str(TOURNAMENT_ID),
        "from": start.isoformat(),
        "to": end.isoformat(),
        "limit": str(PAGE_SIZE),
    }
    cursor = None
    pages: list[dict] = []
    events: list[dict] = []
    failures: list[dict] = []
    usage: list[dict] = []
    request_count = 0
    request_attempts: list[dict] = []

    for page_number in range(1, MAX_PAGES + 1):
        source_control.require_source_operation(
            SOURCE_ID, "quarantine_collection", path=control
        )
        params = dict(base_params)
        if cursor:
            params["cursor"] = cursor
        url = f"{API_URL}?{urlencode(params)}"
        attempt_records: list[dict] = []
        status = 0
        body = b""
        headers: dict[str, str] = {}
        raw_name = ""
        payload_sha256 = ""
        for attempt_index in range(MAX_TRANSIENT_RETRIES + 1):
            status, body, headers = _request(url, opener=opener)
            request_count += 1
            payload_sha256 = hashlib.sha256(body).hexdigest()
            raw_name = (
                f"page_{page_number:03d}_attempt_{attempt_index + 1}_"
                f"{payload_sha256[:12]}.json"
            )
            raw_path = raw_dir / raw_name
            raw_path.write_bytes(body)
            attempt_record = {
                "page": page_number,
                "attempt": attempt_index + 1,
                "http_status": status,
                "raw_file": f"raw/{raw_name}",
                "bytes": len(body),
                "sha256": payload_sha256,
            }
            if status in TRANSIENT_HTTP_STATUSES and attempt_index < MAX_TRANSIENT_RETRIES:
                delay = _retry_delay_seconds(headers, attempt_index)
                attempt_record["retry_delay_seconds"] = delay
                attempt_records.append(attempt_record)
                request_attempts.append(attempt_record)
                sleep(delay)
                continue
            attempt_records.append(attempt_record)
            request_attempts.append(attempt_record)
            break

        page_record = {
            "page": page_number,
            "url": url,
            "http_status": status,
            "raw_file": f"raw/{raw_name}",
            "bytes": len(body),
            "sha256": payload_sha256,
            "response_headers": headers,
            "attempt_count": len(attempt_records),
            "attempts": attempt_records,
        }
        pages.append(page_record)

        if status == 429:
            failures.append({
                "page": page_number,
                "failure_type": "rate_limit",
                "retry_after": headers.get("Retry-After") or headers.get("retry-after"),
                "message": "Rate limit reached; collector stopped without retrying.",
            })
            break
        if status != 200:
            failures.append({
                "page": page_number,
                "failure_type": "http_error",
                "http_status": status,
                "attempts": len(attempt_records),
                "retry_exhausted": status in TRANSIENT_HTTP_STATUSES,
            })
            break
        if not body:
            failures.append({"page": page_number, "failure_type": "empty_payload"})
            break
        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            failures.append({
                "page": page_number,
                "failure_type": "json_parse_error",
                "error": f"{type(error).__name__}: {error}",
            })
            break
        if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
            failures.append({
                "page": page_number,
                "failure_type": "unexpected_response_schema",
            })
            break

        page_events = payload["data"]
        usage_record = payload.get("usage")
        if isinstance(usage_record, dict):
            usage.append(usage_record)
        for event in page_events:
            if not isinstance(event, dict):
                failures.append({
                    "page": page_number,
                    "failure_type": "invalid_event_record",
                })
                continue
            if event.get("tournamentId") != TOURNAMENT_ID:
                failures.append({
                    "page": page_number,
                    "failure_type": "unexpected_tournament_id",
                    "provider_event_id": event.get("id"),
                    "observed_tournament_id": event.get("tournamentId"),
                })
                continue
            events.append(_normalize_event(
                event, page_sha256=payload_sha256, retrieved_at=retrieved_text
            ))

        cursor = payload.get("nextCursor")
        if not cursor:
            break
        if page_number == MAX_PAGES:
            failures.append({
                "page": page_number,
                "failure_type": "page_limit_reached",
                "message": "More pages remain; snapshot is partial.",
            })
            break
        sleep(MIN_REQUEST_INTERVAL_SECONDS)

    event_ids = [item["provider_event_id"] for item in events if item["provider_event_id"]]
    natural_keys = [
        (item["kickoff_utc"], item["home_team"], item["away_team"])
        for item in events
    ]
    duplicate_event_ids = len(event_ids) - len(set(event_ids))
    duplicate_natural_keys = len(natural_keys) - len(set(natural_keys))
    report = {
        "report_id": "sportsevents24_saudi_pro_league_quarantine",
        "collection_status": "complete" if not failures and not cursor else "partial",
        "generated_at_utc": retrieved_text,
        "source_id": SOURCE_ID,
        "source_status": "QUARANTINE_ONLY",
        "operation": "quarantine_collection",
        "competition_id": COMPETITION_ID,
        "season": SEASON,
        "tournament_id": TOURNAMENT_ID,
        "tournament_name": TOURNAMENT_NAME,
        "window": {"from_inclusive": start.isoformat(), "to_exclusive": end.isoformat()},
        "request_limits": {
            "requests_per_day_per_ip": 100,
            "requests_per_minute_per_ip": 10,
            "rows_per_response": PAGE_SIZE,
            "rows_per_month_per_ip": 5000,
            "max_future_days": MAX_FUTURE_DAYS,
            "max_pages_per_run": MAX_PAGES,
            "minimum_interval_seconds_between_pages": MIN_REQUEST_INTERVAL_SECONDS,
        },
        "requests_attempted": request_count,
        "request_attempts": request_attempts,
        "pages": pages,
        "usage": usage,
        "fixture_count": len(events),
        "duplicate_provider_event_ids": duplicate_event_ids,
        "duplicate_natural_keys": duplicate_natural_keys,
        "failures": failures,
        "fixtures": events,
        "source_permissions": source_control.source_permission_snapshot(
            SOURCE_ID, path=control
        ),
        "redistribution_authorized": source_control.operation_is_allowed(
            SOURCE_ID, "redistribution", path=control
        ),
        "canonical_ingestion_executed": False,
        "training_use_executed": False,
        "prediction_use_executed": False,
        "record_level_quality_gate_required": True,
        "storage_boundary": "quarantine_only",
        "status_semantics": "provider_category is retained as reported; lifecycle_status remains unknown",
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "fixtures.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (output / "collection_report.json").write_text(
        json.dumps({key: value for key, value in report.items() if key != "fixtures"}, indent=2)
        + "\n",
        encoding="utf-8",
    )
    return {
        "decision": "QUARANTINE_COLLECTION_CAPTURED" if report["collection_status"] == "complete" else "QUARANTINE_COLLECTION_PARTIAL",
        "requests_attempted": request_count,
        "request_attempts": request_attempts,
        "fixture_count": len(events),
        "duplicate_provider_event_ids": duplicate_event_ids,
        "duplicate_natural_keys": duplicate_natural_keys,
        "failures": failures,
        "output_dir": str(output),
        "source_permissions": source_control.source_permission_snapshot(
            SOURCE_ID, path=control
        ),
        "record_level_quality_gate_required": True,
        "storage_boundary": "quarantine_only",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="data/quarantine/sportsevents24")
    parser.add_argument("--from-date")
    parser.add_argument("--to-date")
    parser.add_argument("--control-path")
    args = parser.parse_args()
    result = collect_quarantine(
        args.output_dir,
        control_path=args.control_path,
        from_date=args.from_date,
        to_date=args.to_date,
    )
    print(json.dumps(result, indent=2))
    return 0 if result["decision"] == "QUARANTINE_COLLECTION_CAPTURED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
