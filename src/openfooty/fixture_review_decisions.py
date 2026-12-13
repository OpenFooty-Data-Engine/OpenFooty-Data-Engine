"""Validate human fixture review decisions without applying approvals.

The validator checks that worksheet evidence columns are unchanged from the
retained candidate packet. Valid decisions are emitted as a review-only report;
they never mutate canonical registries, schedule state, or selectable fixtures.
"""
from __future__ import annotations

import csv
import io
from datetime import datetime
from typing import Any

from openfooty.fixture_review_export import COLUMNS, build_fixture_review_csv

DECISION_FIELDS = (
    "reviewer", "reviewed_at_utc", "review_decision",
    "reviewed_canonical_fixture_id", "reviewed_canonical_home_team_id",
    "reviewed_canonical_away_team_id", "reviewed_lifecycle_status",
    "reviewed_confirmation_status", "reviewed_current_schedule_source_ref",
    "review_notes",
)
IMMUTABLE_FIELDS = tuple(field for field in COLUMNS if field not in DECISION_FIELDS)
DECISIONS = {"approve_for_next_stage", "hold", "reject"}
LIFECYCLE = {"scheduled", "postponed", "cancelled", "abandoned", "finished", "unknown"}
CONFIRMATION = {"confirmed", "unconfirmed", "not_applicable"}


class FixtureReviewDecisionError(ValueError):
    """The human review worksheet is malformed or unsafe to accept."""


def _utc_timestamp(value: str, review_key: str) -> None:
    if not value.endswith("Z"):
        raise FixtureReviewDecisionError(f"{review_key}: reviewed_at_utc must end in Z")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as exc:
        raise FixtureReviewDecisionError(f"{review_key}: reviewed_at_utc is invalid") from exc
    if parsed.utcoffset() is None:
        raise FixtureReviewDecisionError(f"{review_key}: reviewed_at_utc must be timezone-aware")


def _read_rows(csv_text: str) -> list[dict[str, str]]:
    reader = csv.DictReader(io.StringIO(csv_text, newline=""))
    if reader.fieldnames != list(COLUMNS):
        raise FixtureReviewDecisionError("worksheet columns or column order do not match the review contract")
    rows = list(reader)
    if not rows:
        raise FixtureReviewDecisionError("worksheet must contain at least one fixture row")
    if any(None in row for row in rows):
        raise FixtureReviewDecisionError("worksheet contains rows with extra CSV fields")
    return rows


def validate_fixture_review_decisions(
    packet: dict[str, Any], csv_text: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Validate reviewer input against the packet and return a non-applying report."""
    expected_text, export_summary = build_fixture_review_csv(packet)
    expected_rows = _read_rows(expected_text)
    actual_rows = _read_rows(csv_text)
    if len(actual_rows) != len(expected_rows):
        raise FixtureReviewDecisionError("worksheet row count does not match the evidence packet")

    expected_by_key = {row["review_key"]: row for row in expected_rows}
    if len(expected_by_key) != len(expected_rows):
        raise FixtureReviewDecisionError("evidence packet contains duplicate review keys")

    seen: set[str] = set()
    decisions: list[dict[str, Any]] = []
    pending_count = 0
    for index, row in enumerate(actual_rows):
        key = row.get("review_key", "").strip()
        if not key or key in seen:
            raise FixtureReviewDecisionError(f"worksheet row {index + 2}: missing or duplicate review_key")
        seen.add(key)
        expected = expected_by_key.get(key)
        if expected is None:
            raise FixtureReviewDecisionError(f"{key}: review key is not present in the evidence packet")
        for field in IMMUTABLE_FIELDS:
            if row.get(field, "") != expected.get(field, ""):
                raise FixtureReviewDecisionError(f"{key}: evidence field {field} was changed")

        values = {field: (row.get(field) or "").strip() for field in DECISION_FIELDS}
        populated = [field for field, value in values.items() if value]
        if not populated:
            pending_count += 1
            continue
        required = {"reviewer", "reviewed_at_utc", "review_decision"}
        missing = sorted(required - set(populated))
        if missing:
            raise FixtureReviewDecisionError(f"{key}: incomplete reviewer metadata: {', '.join(missing)}")
        _utc_timestamp(values["reviewed_at_utc"], key)
        decision = values["review_decision"]
        if decision not in DECISIONS:
            raise FixtureReviewDecisionError(f"{key}: unsupported review_decision {decision!r}")
        if decision in {"hold", "reject"} and not values["review_notes"]:
            raise FixtureReviewDecisionError(f"{key}: hold/reject decisions require review_notes")

        if decision == "approve_for_next_stage":
            required_approval = {
                "reviewed_canonical_fixture_id", "reviewed_canonical_home_team_id",
                "reviewed_canonical_away_team_id", "reviewed_lifecycle_status",
                "reviewed_confirmation_status", "reviewed_current_schedule_source_ref",
            }
            missing_approval = sorted(field for field in required_approval if not values[field])
            if missing_approval:
                raise FixtureReviewDecisionError(
                    f"{key}: next-stage approval is missing {', '.join(missing_approval)}"
                )
            if values["reviewed_lifecycle_status"] not in LIFECYCLE:
                raise FixtureReviewDecisionError(f"{key}: unsupported reviewed_lifecycle_status")
            if values["reviewed_confirmation_status"] not in CONFIRMATION:
                raise FixtureReviewDecisionError(f"{key}: unsupported reviewed_confirmation_status")
            if values["reviewed_confirmation_status"] == "confirmed" and values["reviewed_lifecycle_status"] != "scheduled":
                raise FixtureReviewDecisionError(
                    f"{key}: confirmed schedule must have lifecycle_status scheduled"
                )
        decisions.append({"review_key": key, **values})

    summary = {
        "fixture_rows_checked": len(actual_rows),
        "review_decisions_validated": len(decisions),
        "rows_awaiting_human_review": pending_count,
        "evidence_fields_verified_unchanged": len(actual_rows) * len(IMMUTABLE_FIELDS),
        "validation_status": "valid_with_pending_rows" if pending_count else "valid",
        "canonical_mappings_created": 0,
        "schedule_approvals_applied": 0,
        "production_writes_performed": 0,
        "fixtures_made_selectable": 0,
        "provider_requests_attempted": 0,
        "note": "Validated decisions are review evidence only; a separate controlled approval process is required.",
    }
    report = {
        "schema_version": "1.0",
        "report_type": "fixture_review_decision_validation_only",
        "source_packet_contract": packet.get("contract_version"),
        "decisions": decisions,
        "summary": summary,
        "guardrails": {
            "offline_only": True, "decisions_applied": False,
            "canonical_mappings_created": 0, "schedule_approvals_applied": 0,
            "production_writes_performed": 0, "fixtures_made_selectable": 0,
            "provider_requests_attempted": 0,
        },
        "export_summary": export_summary,
    }
    return report, summary
