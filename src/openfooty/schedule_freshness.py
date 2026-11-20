"""Offline comparison of two captured football schedule snapshots.

This module never contacts a provider. It measures event additions/removals,
kickoff changes, status changes and team-identity changes between raw snapshots.
"""
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _event_index(events: list[Any]) -> tuple[dict[str, dict], dict[str, int]]:
    indexed: dict[str, dict] = {}
    duplicate_ids = 0
    missing_ids = 0
    invalid_rows = 0

    for event in events:
        if not isinstance(event, dict):
            invalid_rows += 1
            continue
        event_id = event.get("id")
        if event_id is None:
            missing_ids += 1
            continue
        key = str(event_id)
        if key in indexed:
            duplicate_ids += 1
            continue
        indexed[key] = event

    return indexed, {
        "event_rows": len(events),
        "unique_event_ids": len(indexed),
        "duplicate_event_ids": duplicate_ids,
        "missing_event_ids": missing_ids,
        "invalid_event_rows": invalid_rows,
    }


def _status(event: dict) -> str:
    status = event.get("status")
    if isinstance(status, dict):
        return str(status.get("type") or "unknown")
    return "unknown"


def _team_id(event: dict, side: str) -> str | None:
    team = event.get(side)
    if not isinstance(team, dict) or team.get("id") is None:
        return None
    return str(team["id"])


def _team_name(event: dict, side: str) -> str | None:
    team = event.get(side)
    if not isinstance(team, dict):
        return None
    name = team.get("name")
    return str(name) if name is not None else None


def _kickoff(event: dict) -> int | float | None:
    value = event.get("startTimestamp")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value


def compare_schedule_events(
    previous_events: list[Any],
    current_events: list[Any],
    *,
    requested_date_utc: str | None = None,
    previous_captured_at_utc: str | None = None,
    current_captured_at_utc: str | None = None,
) -> dict:
    """Compare two raw schedule event arrays without mutating either input."""
    previous, previous_quality = _event_index(previous_events)
    current, current_quality = _event_index(current_events)

    previous_ids = set(previous)
    current_ids = set(current)
    common_ids = previous_ids & current_ids

    kickoff_changes = []
    status_changes = []
    team_identity_changes = []

    for event_id in sorted(common_ids):
        old = previous[event_id]
        new = current[event_id]

        old_kickoff = _kickoff(old)
        new_kickoff = _kickoff(new)
        if old_kickoff != new_kickoff:
            kickoff_changes.append({
                "event_id": event_id,
                "previous_start_timestamp": old_kickoff,
                "current_start_timestamp": new_kickoff,
            })

        old_status = _status(old)
        new_status = _status(new)
        if old_status != new_status:
            status_changes.append({
                "event_id": event_id,
                "previous_status": old_status,
                "current_status": new_status,
            })

        old_teams = {
            "home_team_id": _team_id(old, "homeTeam"),
            "away_team_id": _team_id(old, "awayTeam"),
        }
        new_teams = {
            "home_team_id": _team_id(new, "homeTeam"),
            "away_team_id": _team_id(new, "awayTeam"),
        }
        if old_teams != new_teams:
            team_identity_changes.append({
                "event_id": event_id,
                "previous": old_teams,
                "current": new_teams,
                "previous_names": {
                    "home": _team_name(old, "homeTeam"),
                    "away": _team_name(old, "awayTeam"),
                },
                "current_names": {
                    "home": _team_name(new, "homeTeam"),
                    "away": _team_name(new, "awayTeam"),
                },
            })

    generated_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    return {
        "schema_version": 1,
        "report_type": "schedule_snapshot_diff",
        "provider_requests_attempted": 0,
        "generated_at_utc": generated_at,
        "requested_date_utc": requested_date_utc,
        "previous_captured_at_utc": previous_captured_at_utc,
        "current_captured_at_utc": current_captured_at_utc,
        "previous_snapshot": previous_quality,
        "current_snapshot": current_quality,
        "changes": {
            "added_event_ids": sorted(current_ids - previous_ids),
            "removed_event_ids": sorted(previous_ids - current_ids),
            "kickoff_changed": kickoff_changes,
            "status_changed": status_changes,
            "team_identity_changed": team_identity_changes,
        },
        "summary": {
            "added_events": len(current_ids - previous_ids),
            "removed_events": len(previous_ids - current_ids),
            "kickoff_changes": len(kickoff_changes),
            "status_changes": len(status_changes),
            "team_identity_changes": len(team_identity_changes),
            "duplicate_event_ids_across_snapshots": (
                previous_quality["duplicate_event_ids"]
                + current_quality["duplicate_event_ids"]
            ),
            "missing_event_ids_across_snapshots": (
                previous_quality["missing_event_ids"]
                + current_quality["missing_event_ids"]
            ),
            "status_counts_current": dict(Counter(
                _status(event) for event in current.values()
            )),
        },
        "limitations": [
            "This compares only the event rows present in the two supplied snapshots.",
            "A missing event may reflect pagination or query-window differences, not a confirmed cancellation.",
            "Status changes are reported as observed; no status is inferred or imputed.",
            "The comparison is offline and makes no provider requests.",
        ],
    }


def _load_payload(path: str | Path) -> tuple[list[Any], dict]:
    source = Path(path)
    payload = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("events"), list):
        raise ValueError(f"Expected a JSON object with an events array: {source}")
    return payload["events"], payload



def _load_qualification_directory(directory: str | Path) -> dict:
    root = Path(directory)
    report_path = root / "qualification_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if report.get("source_id") != "sportsapipro":
        raise ValueError(f"Expected a SportsAPI Pro qualification report: {report_path}")

    results = {
        item.get("name"): item
        for item in report.get("results", [])
        if isinstance(item, dict)
    }
    first_page = results.get("next_day_schedule")
    if not isinstance(first_page, dict):
        raise ValueError(f"Missing next_day_schedule result in {report_path}")
    requested_date = (first_page.get("schedule_summary") or {}).get(
        "requested_date_utc"
    )
    if not requested_date:
        raise ValueError(f"Missing requested UTC date in {report_path}")

    events = []
    included_pages = []
    for name in (
        "next_day_schedule",
        "next_day_schedule_page_2",
        "next_day_schedule_last_page",
    ):
        item = results.get(name)
        if not isinstance(item, dict) or not item.get("raw_file"):
            continue
        raw_path = root / item["raw_file"]
        page_events, _ = _load_payload(raw_path)
        events.extend(page_events)
        included_pages.append(name)

    if not included_pages:
        raise ValueError(f"No captured schedule pages found in {report_path}")

    return {
        "events": events,
        "requested_date_utc": requested_date,
        "captured_at_utc": first_page.get("retrieved_at_utc")
        or report.get("generated_at_utc"),
        "pages": included_pages,
    }


def compare_qualification_directories(
    current_dir: str | Path,
    *,
    previous_dir: str | Path | None = None,
) -> dict:
    """Compare page 1, page 2 and final-page samples from two qualification runs."""
    current = _load_qualification_directory(current_dir)
    if previous_dir is None or not (Path(previous_dir) / "qualification_report.json").is_file():
        return {
            "schema_version": 1,
            "report_type": "sportsapipro_schedule_freshness",
            "decision": "FIRST_SNAPSHOT_NO_COMPARISON",
            "source_id": "sportsapipro",
            "requested_date_utc": current["requested_date_utc"],
            "current_captured_at_utc": current["captured_at_utc"],
            "current_pages": current["pages"],
            "current_event_rows": len(current["events"]),
            "provider_requests_attempted": 0,
            "limitations": [
                "No previous successful snapshot artifact was available.",
                "A later snapshot for the same requested UTC date is required to measure changes.",
            ],
        }

    previous = _load_qualification_directory(previous_dir)
    if previous["requested_date_utc"] != current["requested_date_utc"]:
        return {
            "schema_version": 1,
            "report_type": "sportsapipro_schedule_freshness",
            "decision": "SKIPPED_DIFFERENT_REQUESTED_DATE",
            "source_id": "sportsapipro",
            "previous_requested_date_utc": previous["requested_date_utc"],
            "current_requested_date_utc": current["requested_date_utc"],
            "previous_captured_at_utc": previous["captured_at_utc"],
            "current_captured_at_utc": current["captured_at_utc"],
            "provider_requests_attempted": 0,
            "limitations": [
                "Snapshots for different requested schedule dates are not compared.",
                "The next same-day capture can establish a comparable pair.",
            ],
        }

    report = compare_schedule_events(
        previous["events"],
        current["events"],
        requested_date_utc=current["requested_date_utc"],
        previous_captured_at_utc=previous["captured_at_utc"],
        current_captured_at_utc=current["captured_at_utc"],
    )
    report.update({
        "report_type": "sportsapipro_schedule_freshness",
        "decision": "SNAPSHOT_COMPARISON_COMPLETE",
        "source_id": "sportsapipro",
        "previous_pages": previous["pages"],
        "current_pages": current["pages"],
    })
    return report


def compare_schedule_files(
    previous_path: str | Path,
    current_path: str | Path,
    *,
    requested_date_utc: str | None = None,
    previous_captured_at_utc: str | None = None,
    current_captured_at_utc: str | None = None,
) -> dict:
    previous_events, previous_payload = _load_payload(previous_path)
    current_events, current_payload = _load_payload(current_path)
    previous_date = previous_payload.get("date")
    current_date = current_payload.get("date")
    if previous_date is not None and current_date is not None and previous_date != current_date:
        raise ValueError(
            "Snapshots contain different payload dates; compare matching schedule dates only"
        )
    return compare_schedule_events(
        previous_events,
        current_events,
        requested_date_utc=requested_date_utc or previous_date,
        previous_captured_at_utc=previous_captured_at_utc,
        current_captured_at_utc=current_captured_at_utc,
    )
