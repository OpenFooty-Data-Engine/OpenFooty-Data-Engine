"""Schedule deterministic follow-up checks for date-only and unpublished kickoffs."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any, Mapping

WATCH_CLASSIFICATIONS = {
    "OFFICIAL_DATE_ONLY_PENDING",
    "NOT_YET_EXPECTED_TO_BE_PUBLISHED",
    "GENUINELY_UNPUBLISHED",
    "OFFICIAL_SOURCE_UNAVAILABLE",
}


def _text(value: object) -> str:
    return str(value or "").strip()


def _instant(value: object) -> datetime | None:
    text = _text(value)
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.astimezone(timezone.utc) if parsed.tzinfo else None


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def build_kickoff_publication_watch(
    audit: Mapping[str, Any],
    *,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    now = now_utc or datetime.now(timezone.utc)
    items = []
    for row in audit.get("fixtures", []):
        if not isinstance(row, Mapping) or row.get("classification") not in WATCH_CLASSIFICATIONS:
            continue
        classification = _text(row.get("classification"))
        retry_at = _instant(row.get("retry_after_utc"))
        expected_at = _instant(row.get("expected_publication_date"))
        if retry_at is not None and retry_at > now:
            next_check = retry_at
            cadence = "AUDIT_RETRY_AFTER"
        elif expected_at is not None and expected_at > now:
            next_check = expected_at + timedelta(hours=6)
            cadence = "OFFICIAL_PUBLICATION_WINDOW"
        elif classification == "OFFICIAL_DATE_ONLY_PENDING":
            next_check = now + timedelta(days=1)
            cadence = "DAILY_DATE_ONLY"
        elif classification == "GENUINELY_UNPUBLISHED":
            next_check = now + timedelta(days=7)
            cadence = "WEEKLY_UNPUBLISHED"
        else:
            next_check = now + timedelta(days=7)
            cadence = "WEEKLY_SOURCE_UNAVAILABLE"
        payload = json.dumps(dict(row), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        items.append({
            "watch_id": f"kickoff-watch:{hashlib.sha256(payload).hexdigest()[:20]}",
            "fixture_id": _text(row.get("fixture_id")),
            "competition_id": _text(row.get("competition_id")),
            "season_id": _text(row.get("season_id")),
            "kickoff_date": _text(row.get("kickoff_date"))[:10],
            "classification": classification,
            "publication_state": _text(row.get("publication_state")),
            "clock_state": _text(row.get("clock_state")),
            "expected_publication_date": _text(row.get("expected_publication_date"))[:10],
            "next_check_utc": _iso(next_check),
            "cadence": cadence,
            "action": (
                "Re-run the official schedule collector and promote only if a new validated time appears."
                if classification == "OFFICIAL_DATE_ONLY_PENDING"
                else "Retain as unresolved; check for a newly published official schedule."
            ),
            "evidence_hash": hashlib.sha256(payload).hexdigest(),
        })
    counts = Counter(item["classification"] for item in items)
    cadences = Counter(item["cadence"] for item in items)
    return {
        "schema_version": "kickoff-publication-watch-v1",
        "generated_at_utc": _iso(now),
        "summary": {
            "watch_items": len(items),
            "by_classification": dict(sorted(counts.items())),
            "by_cadence": dict(sorted(cadences.items())),
            "next_check_utc": min(
                (item["next_check_utc"] for item in items), default=""
            ),
        },
        "items": items,
    }
