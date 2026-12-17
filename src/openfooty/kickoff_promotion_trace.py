"""Trace why a published official kickoff did not reach the canonical fixture."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping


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


def build_kickoff_promotion_trace(
    fixtures: Iterable[Mapping[str, Any]],
    audit: Mapping[str, Any],
    *,
    observations: Iterable[Mapping[str, Any]] = (),
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    fixture_by_id = {
        _text(row.get("fixture_id")): dict(row)
        for row in fixtures
        if _text(row.get("fixture_id"))
    }
    observation_by_event = {
        (_text(row.get("source_id")), _text(row.get("source_record_id") or row.get("entity_key"))): row
        for row in observations
        if _text(row.get("source_id"))
    }
    cases = []
    for row in audit.get("fixtures", []):
        if not isinstance(row, Mapping) or row.get("classification") != "OFFICIAL_TIME_PUBLISHED_UNPROMOTED":
            continue
        fixture_id = _text(row.get("fixture_id"))
        fixture = fixture_by_id.get(fixture_id, {})
        event = row.get("official_event") or {}
        observation = observation_by_event.get(
            (_text(event.get("source_id")), _text(event.get("source_record_id"))), {}
        )
        stages = {
            "official_observation_present": bool(_text(event.get("kickoff_utc"))),
            "evidence_url_present": bool(_text(event.get("source_url"))),
            "source_event_id_present": bool(_text(event.get("source_record_id"))),
            "retrieval_timestamp_present": bool(_text(observation.get("retrieved_at_utc"))),
            "canonical_fixture_present": bool(fixture),
            "canonical_clock_missing": not (
                _text(fixture.get("kickoff_time_local")) and _text(fixture.get("kickoff_timezone"))
            ),
            "identity_matched": bool(_text(event.get("source_record_id")) and fixture),
        }
        if not stages["official_observation_present"]:
            rejection = "OFFICIAL_TIME_MISSING"
        elif not stages["evidence_url_present"] or not stages["source_event_id_present"]:
            rejection = "EVIDENCE_INCOMPLETE"
        elif not stages["canonical_fixture_present"]:
            rejection = "CANONICAL_FIXTURE_MISSING"
        elif not stages["identity_matched"]:
            rejection = "IDENTITY_UNRESOLVED"
        elif not stages["canonical_clock_missing"]:
            rejection = "ALREADY_PROMOTED"
        else:
            rejection = "NO_PROMOTION_RECORD_OBSERVED"
        payload = json.dumps(
            {"audit": dict(row), "fixture": fixture},
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        cases.append({
            "trace_id": f"kickoff-promotion:{hashlib.sha256(payload).hexdigest()[:20]}",
            "fixture_id": fixture_id,
            "competition_id": _text(row.get("competition_id")),
            "season_id": _text(row.get("season_id")),
            "canonical_date": _text(fixture.get("kickoff_date") or row.get("kickoff_date"))[:10],
            "canonical_local_clock": _text(fixture.get("kickoff_time_local")),
            "canonical_timezone": _text(fixture.get("kickoff_timezone")),
            "published_kickoff_utc": _text(event.get("kickoff_utc")),
            "official_source_id": _text(event.get("source_id")),
            "official_source_record_id": _text(event.get("source_record_id")),
            "official_source_url": _text(event.get("source_url")),
            "official_retrieved_at_utc": _text(observation.get("retrieved_at_utc")),
            "stages": stages,
            "rejection_reason": rejection,
            "required_correction": (
                "Write an owner-reviewed kickoff promotion using the existing observation; "
                "do not create a new observation or overwrite evidence."
                if rejection == "NO_PROMOTION_RECORD_OBSERVED"
                else "Repair the failing stage before attempting promotion."
            ),
            "dry_run_status": "WOULD_PROMOTE" if rejection == "NO_PROMOTION_RECORD_OBSERVED" else "BLOCKED",
            "evidence_hash": hashlib.sha256(payload).hexdigest(),
        })
    counts = Counter(case["rejection_reason"] for case in cases)
    return {
        "schema_version": "kickoff-promotion-trace-v1",
        "generated_at_utc": (now_utc or datetime.now(timezone.utc))
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z"),
        "summary": {
            "cases": len(cases),
            "by_rejection_reason": dict(sorted(counts.items())),
            "would_promote": sum(1 for case in cases if case["dry_run_status"] == "WOULD_PROMOTE"),
            "blocked": sum(1 for case in cases if case["dry_run_status"] == "BLOCKED"),
        },
        "cases": cases,
    }
