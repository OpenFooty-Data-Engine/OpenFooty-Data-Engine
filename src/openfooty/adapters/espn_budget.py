"""Durable rolling request reservations for ESPN quarantine collection.

Reservations are written to the diagnostics-reports branch before provider calls.
Failed or partial runs remain charged for the full rolling window (fail closed).
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

HARD_CAP = 50
PLANNED_RESERVATION = 49
WINDOW = timedelta(days=7)


def _parse_timestamp(value: object) -> datetime:
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("Reservation timestamp must include a timezone")
    return parsed.astimezone(timezone.utc)


def reserve_requests(
    ledger_path: str | Path,
    *,
    run_id: str,
    request_count: int = PLANNED_RESERVATION,
    now: datetime | None = None,
) -> dict[str, Any]:
    if not run_id.strip():
        raise ValueError("run_id is required")
    if isinstance(request_count, bool) or request_count < 1 or request_count > PLANNED_RESERVATION:
        raise ValueError(f"request_count must be between 1 and {PLANNED_RESERVATION}")
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    now = now.astimezone(timezone.utc)
    path = Path(ledger_path)
    if path.exists():
        ledger = json.loads(path.read_text(encoding="utf-8"))
    else:
        ledger = {"schema_version": 1, "source_id": "espn", "reservations": []}
    if (
        ledger.get("schema_version") != 1
        or ledger.get("source_id") != "espn"
        or not isinstance(ledger.get("reservations"), list)
    ):
        raise ValueError("Invalid ESPN request-budget ledger")
    reservations = ledger["reservations"]
    if any(str(item.get("run_id")) == run_id for item in reservations if isinstance(item, dict)):
        raise ValueError(f"Run {run_id} already has an ESPN request reservation")
    cutoff = now - WINDOW
    active = []
    for item in reservations:
        if not isinstance(item, dict):
            raise ValueError("Invalid ESPN request reservation entry")
        reserved_at = _parse_timestamp(item.get("reserved_at_utc"))
        count = item.get("request_count")
        if isinstance(count, bool) or not isinstance(count, int) or count < 1 or count > PLANNED_RESERVATION:
            raise ValueError("Invalid ESPN request reservation count")
        if reserved_at > cutoff:
            active.append(item)
    used = sum(item["request_count"] for item in active)
    if used + request_count > HARD_CAP:
        raise RuntimeError(
            f"ESPN rolling seven-day budget exhausted: {used} reserved + "
            f"{request_count} requested exceeds {HARD_CAP}"
        )
    reservation = {
        "run_id": run_id,
        "reserved_at_utc": now.isoformat().replace("+00:00", "Z"),
        "request_count": request_count,
        "window_days": 7,
        "reservation_status": "CHARGED_BEFORE_COLLECTION",
    }
    ledger["reservations"].append(reservation)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(ledger, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)
    return {
        "run_id": run_id,
        "requests_reserved": request_count,
        "active_requests_before_reservation": used,
        "active_requests_after_reservation": used + request_count,
        "hard_cap": HARD_CAP,
        "rolling_window_days": 7,
        "reserved_at_utc": reservation["reserved_at_utc"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--requests", type=int, default=PLANNED_RESERVATION)
    args = parser.parse_args()
    print(json.dumps(reserve_requests(
        args.ledger, run_id=args.run_id, request_count=args.requests
    ), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
