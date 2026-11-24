"""Fail-closed, offline reconciliation of fixture observations across sources.

Callers must supply explicit canonical keys for competition and both teams.
This module deliberately performs no fuzzy name matching, kickoff tolerance,
source ranking, automatic rescheduling, or canonical-data promotion.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

CASE_STATUSES = {
    "MATCH",
    "KICKOFF_CONFLICT",
    "KICKOFF_UNVERIFIABLE",
    "SOURCE_ONLY",
    "AMBIGUOUS_DUPLICATE_PAIRING",
}
REQUIRED_FIELDS = (
    "competition_key",
    "season",
    "home_team_key",
    "away_team_key",
    "source_id",
    "source_url",
    "retrieved_at_utc",
)


def _utc_instant(value: object) -> datetime | None:
    """Parse an ISO-8601 timestamp only when its timezone is explicit."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _validate_rows(rows: object, label: str) -> list[dict[str, Any]]:
    if not isinstance(rows, list):
        raise ValueError(f"{label} fixtures must be a list")
    validated = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValueError(f"{label} fixture {index} must be an object")
        row = dict(row)
        missing = [
            field for field in REQUIRED_FIELDS
            if not isinstance(row.get(field), str) or not row[field].strip()
        ]
        if missing:
            raise ValueError(
                f"{label} fixture {index} is missing required fields: "
                + ", ".join(missing)
            )
        source_record_id = row.get("source_record_id")
        if source_record_id is not None and not isinstance(source_record_id, str):
            raise ValueError(
                f"{label} fixture {index} source_record_id must be a string or null"
            )
        if isinstance(source_record_id, str) and not source_record_id.strip():
            source_record_id = None
        if source_record_id is None:
            stable_reference = any(
                isinstance(row.get(field), str) and row[field].strip()
                for field in ("record_hash", "fixture_id")
            )
            if not stable_reference:
                raise ValueError(
                    f"{label} fixture {index} requires source_record_id or "
                    "a stable record_hash/fixture_id reference"
                )
            row["source_record_id"] = None
            if (
                not isinstance(row.get("source_record_id_kind"), str)
                or not row["source_record_id_kind"].strip()
            ):
                row["source_record_id_kind"] = "not_provided_by_source"
        else:
            if (
                not isinstance(row.get("source_record_id_kind"), str)
                or not row["source_record_id_kind"].strip()
            ):
                row["source_record_id_kind"] = "provided_by_source"
        if row["home_team_key"] == row["away_team_key"]:
            raise ValueError(f"{label} fixture {index} has identical home and away keys")
        if not row["source_url"].startswith(("https://", "http://")):
            raise ValueError(f"{label} fixture {index} source_url must be HTTP(S)")
        if _utc_instant(row["retrieved_at_utc"]) is None:
            raise ValueError(
                f"{label} fixture {index} retrieved_at_utc must be timezone-aware"
            )
        validated.append(dict(row))
    return validated


def _pair_key(row: dict[str, Any]) -> tuple[str, str, str, str]:
    return (
        row["competition_key"],
        row["season"],
        row["home_team_key"],
        row["away_team_key"],
    )


def _provenance(row: dict[str, Any]) -> dict[str, Any]:
    """Return source lineage and original values without rewriting them."""
    return {
        "source_id": row["source_id"],
        "source_record_id": row.get("source_record_id"),
        "source_url": row["source_url"],
        "retrieved_at_utc": row["retrieved_at_utc"],
        "competition_key": row["competition_key"],
        "season": row["season"],
        "home_team_key": row["home_team_key"],
        "away_team_key": row["away_team_key"],
        "home_team_name": row.get("home_team_name"),
        "away_team_name": row.get("away_team_name"),
        "kickoff_utc": row.get("kickoff_utc"),
        "status": row.get("status"),
        "status_basis": row.get("status_basis"),
        "future_kickoff_candidate": row.get("future_kickoff_candidate"),
        **{
            field: row[field]
            for field in (
                "source_record_id_kind",
                "record_hash",
                "parser_version",
                "fixture_id",
                "kickoff_date",
                "kickoff_time_local",
                "kickoff_timezone",
                "result_observation_status",
                "match_finished_flag",
                "match_results_json",
                "result_verification_status",
                "score_after_90",
            )
            if field in row
        },
    }


def reconcile_fixture_sets(
    left_fixtures: object,
    right_fixtures: object,
    *,
    left_source_label: str = "left",
    right_source_label: str = "right",
) -> dict[str, Any]:
    """Compare two fixture snapshots using caller-supplied canonical identity keys.

    A fixture is a match only when its competition, season, ordered teams and
    timezone-aware kickoff instant agree. Duplicate ordered pairings are held
    as ambiguous; changed kickoffs are reported, never auto-classified as a
    reschedule. Source-only records remain explicit in the report.
    """
    if (
        not isinstance(left_source_label, str)
        or not left_source_label.strip()
        or not isinstance(right_source_label, str)
        or not right_source_label.strip()
        or left_source_label == right_source_label
    ):
        raise ValueError("Source labels must be non-empty and distinct")
    left = _validate_rows(left_fixtures, left_source_label)
    right = _validate_rows(right_fixtures, right_source_label)
    grouped: dict[str, dict[tuple[str, str, str, str], list[dict[str, Any]]]] = {
        left_source_label: defaultdict(list),
        right_source_label: defaultdict(list),
    }
    for row in left:
        grouped[left_source_label][_pair_key(row)].append(row)
    for row in right:
        grouped[right_source_label][_pair_key(row)].append(row)

    cases = []
    all_keys = sorted(
        set(grouped[left_source_label]) | set(grouped[right_source_label])
    )
    for key in all_keys:
        left_rows = grouped[left_source_label].get(key, [])
        right_rows = grouped[right_source_label].get(key, [])
        if len(left_rows) > 1 or len(right_rows) > 1:
            cases.append({
                "status": "AMBIGUOUS_DUPLICATE_PAIRING",
                "identity_key": list(key),
                "reason": "ordered_pair_not_unique_in_both_sources",
                left_source_label: [_provenance(row) for row in left_rows],
                right_source_label: [_provenance(row) for row in right_rows],
            })
            continue
        if not left_rows or not right_rows:
            present = left_rows or right_rows
            cases.append({
                "status": "SOURCE_ONLY",
                "identity_key": list(key),
                "present_in": left_source_label if left_rows else right_source_label,
                "records": [_provenance(row) for row in present],
            })
            continue

        left_row, right_row = left_rows[0], right_rows[0]
        left_kickoff = _utc_instant(left_row.get("kickoff_utc"))
        right_kickoff = _utc_instant(right_row.get("kickoff_utc"))
        if left_kickoff is None or right_kickoff is None:
            status = "KICKOFF_UNVERIFIABLE"
            reason = "one_or_both_kickoff_values_missing_or_timezone_naive"
        elif left_kickoff != right_kickoff:
            status = "KICKOFF_CONFLICT"
            reason = "timezone_aware_kickoff_instants_differ"
        else:
            status = "MATCH"
            reason = "ordered_fixture_identity_and_kickoff_instant_match"
        cases.append({
            "status": status,
            "identity_key": list(key),
            "reason": reason,
            left_source_label: _provenance(left_row),
            right_source_label: _provenance(right_row),
        })

    counts = {status: 0 for status in sorted(CASE_STATUSES)}
    for case in cases:
        counts[case["status"]] += 1
    return {
        "schema_version": 1,
        "comparison_mode": "explicit_canonical_keys_and_exact_utc_instant",
        "left_source_label": left_source_label,
        "right_source_label": right_source_label,
        "left_fixture_count": len(left),
        "right_fixture_count": len(right),
        "case_count": len(cases),
        "status_counts": counts,
        "cases": cases,
        "canonical_promotion_authorized": False,
        "prediction_use_authorized": True,
            "training_use_authorized": True,
    }
