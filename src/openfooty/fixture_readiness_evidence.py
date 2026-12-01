"""Evidence-separated fixture lifecycle, kickoff and freshness assessment.

This module consumes retained rows and reviewed schedule evidence only. It
never infers schedule confirmation from a source status label or future date.
"""
from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .prediction_data_adapter import _kickoff_utc

SCHEDULE_EVIDENCE_REGISTRY_VERSION = "openfooty-fixture-schedule-evidence-v2"
READINESS_ASSESSMENT_VERSION = "openfooty-fixture-readiness-assessment-v2"


class FixtureReadinessError(ValueError):
    """Fixture readiness evidence is malformed or internally inconsistent."""


def _text(row: dict[str, Any], field: str, context: str) -> str:
    value = row.get(field)
    if not isinstance(value, str) or not value.strip():
        raise FixtureReadinessError(f"{context}.{field} must be a non-empty string")
    return value.strip()


def _utc(value: str, context: str, field: str) -> datetime:
    if not value.endswith("Z"):
        raise FixtureReadinessError(f"{context}.{field} must be UTC and end in Z")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as error:
        raise FixtureReadinessError(f"{context}.{field} must be ISO-8601 UTC") from error
    if parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise FixtureReadinessError(f"{context}.{field} must be UTC")
    return parsed


def validate_schedule_evidence_registry(snapshot: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(snapshot, dict):
        raise FixtureReadinessError("schedule evidence registry must be an object")
    if snapshot.get("registry_version") != SCHEDULE_EVIDENCE_REGISTRY_VERSION:
        raise FixtureReadinessError("unsupported schedule evidence registry version")
    _utc(_text(snapshot, "generated_at_utc", "snapshot"), "snapshot", "generated_at_utc")
    records = snapshot.get("schedule_evidence")
    if not isinstance(records, list):
        raise FixtureReadinessError("schedule_evidence must be an array")
    keys: set[tuple[str, str]] = set()
    for index, row in enumerate(records):
        context = f"schedule_evidence[{index}]"
        if not isinstance(row, dict):
            raise FixtureReadinessError(f"{context} must be an object")
        for field in (
            "source_id", "source_fixture_id", "source_record_hash",
            "competition_id", "season_id", "lifecycle_status",
            "confirmation_status", "evidence_refs", "source_publisher",
            "source_url", "retrieved_at_utc", "payload_sha256",
            "retained_artifact_ref", "reviewer_id", "reviewed_at_utc",
        ):
            if field not in row:
                raise FixtureReadinessError(f"{context} missing required field {field}")
        key = (_text(row, "source_id", context), _text(row, "source_fixture_id", context))
        if key in keys:
            raise FixtureReadinessError("duplicate schedule evidence source fixture key")
        keys.add(key)
        digest = _text(row, "source_record_hash", context)
        if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
            raise FixtureReadinessError(f"{context}.source_record_hash must be lowercase SHA-256")
        _text(row, "competition_id", context)
        _text(row, "season_id", context)
        lifecycle = _text(row, "lifecycle_status", context)
        if lifecycle not in {"scheduled", "live", "completed", "postponed", "cancelled", "abandoned", "unknown"}:
            raise FixtureReadinessError(f"{context}.lifecycle_status is unsupported")
        confirmation = _text(row, "confirmation_status", context)
        if confirmation not in {"confirmed", "conflicted"}:
            raise FixtureReadinessError(f"{context}.confirmation_status is unsupported")
        refs = row["evidence_refs"]
        if not isinstance(refs, list) or not refs or any(not isinstance(ref, str) or not ref.strip() for ref in refs):
            raise FixtureReadinessError(f"{context}.evidence_refs requires non-empty references")
        if len(refs) != len(set(refs)):
            raise FixtureReadinessError(f"{context}.evidence_refs must not contain duplicates")
        publisher = _text(row, "source_publisher", context)
        source_url = _text(row, "source_url", context)
        if not source_url.startswith("https://"):
            raise FixtureReadinessError(f"{context}.source_url must use HTTPS")
        _utc(_text(row, "retrieved_at_utc", context), context, "retrieved_at_utc")
        payload_hash = _text(row, "payload_sha256", context)
        if len(payload_hash) != 64 or any(char not in "0123456789abcdef" for char in payload_hash):
            raise FixtureReadinessError(f"{context}.payload_sha256 must be lowercase SHA-256")
        _text(row, "retained_artifact_ref", context)
        _text(row, "reviewer_id", context)
        _utc(_text(row, "reviewed_at_utc", context), context, "reviewed_at_utc")
    return {"valid": True, "registry_version": SCHEDULE_EVIDENCE_REGISTRY_VERSION, "record_count": len(records), "writes_performed": 0}


def _source_status(value: str | None) -> str:
    normalized = (value or "").strip().casefold()
    mapping = {
        "scheduled": "scheduled", "not started": "scheduled", "ns": "scheduled",
        "live": "live", "in play": "live", "postponed": "postponed",
        "cancelled": "cancelled", "canceled": "cancelled",
        "finished": "completed", "completed": "completed", "played": "completed", "ft": "completed",
        "abandoned": "abandoned",
    }
    return mapping.get(normalized, "unknown")


def build_fixture_readiness_assessment(
    fixtures: list[dict[str, Any]],
    *,
    canonical_fixture_projection: dict[str, Any],
    schedule_evidence_registry: dict[str, Any],
    generated_at_utc: str,
    freshness_limit_hours: float,
) -> dict[str, Any]:
    """Assess lifecycle, kickoff, provenance and freshness as separate evidence axes."""
    now = _utc(generated_at_utc, "assessment", "generated_at_utc")
    if isinstance(freshness_limit_hours, bool) or not isinstance(freshness_limit_hours, (int, float)) or freshness_limit_hours != 24:
        raise FixtureReadinessError("freshness_limit_hours must equal the approved ADP-01 value of 24 hours")
    if canonical_fixture_projection.get("projection_version") != "openfooty-canonical-fixture-projection-v1":
        raise FixtureReadinessError("unsupported canonical fixture projection version")
    validate_schedule_evidence_registry(schedule_evidence_registry)
    projection_rows = {
        (row["source_id"], row["source_fixture_id"]): row
        for row in canonical_fixture_projection.get("records", [])
    }
    evidence_rows = {
        (row["source_id"], row["source_fixture_id"]): row
        for row in schedule_evidence_registry["schedule_evidence"]
    }
    results: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    for index, fixture in enumerate(fixtures):
        context = f"fixtures[{index}]"
        source_id = _text(fixture, "source_id", context)
        source_fixture_id = _text(fixture, "fixture_id", context)
        key = (source_id, source_fixture_id)
        if key in seen:
            raise FixtureReadinessError(f"duplicate fixture input: {key}")
        seen.add(key)
        projection = projection_rows.get(key)
        if projection is None:
            raise FixtureReadinessError(f"{context} is absent from canonical fixture projection")
        source_hash = _text(fixture, "record_hash", context)
        if source_hash != projection.get("source_record_hash"):
            raise FixtureReadinessError(f"{context} source record hash differs from identity projection")

        source_status = _source_status(fixture.get("status"))
        schedule = evidence_rows.get(key)
        schedule_status = "unconfirmed"
        lifecycle_status = "unknown"
        blockers: list[str] = []
        if schedule is not None:
            expected = {
                "source_record_hash": source_hash,
                "competition_id": fixture.get("competition_id"),
                "season_id": fixture.get("season_id"),
            }
            mismatches = [field for field, value in expected.items() if schedule.get(field) != value]
            if mismatches:
                schedule_status = "conflicted"
                blockers.extend(f"schedule_evidence_{field}_mismatch" for field in mismatches)
            elif schedule["confirmation_status"] == "conflicted":
                schedule_status = "conflicted"
                lifecycle_status = schedule["lifecycle_status"]
                blockers.append("reviewed_schedule_evidence_conflict")
            else:
                schedule_status = "confirmed"
                lifecycle_status = schedule["lifecycle_status"]
                if source_status != "unknown" and source_status != lifecycle_status:
                    schedule_status = "conflicted"
                    blockers.append("source_status_disagrees_with_reviewed_lifecycle")
        else:
            blockers.append("reviewed_schedule_confirmation_missing")

        kickoff_utc, kickoff_error = _kickoff_utc(fixture)
        kickoff_status = "exact" if kickoff_utc else (kickoff_error or "unknown")
        if kickoff_utc is None:
            blockers.append(f"kickoff_{kickoff_status}")

        provenance_status = "valid"
        for field in ("source_id", "source_url", "retrieved_at_utc", "parser_version"):
            if not isinstance(fixture.get(field), str) or not fixture[field].strip():
                provenance_status = "incomplete"
                blockers.append(f"provenance_{field}_missing")
        source_url = fixture.get("source_url", "")
        if provenance_status == "valid" and not source_url.startswith("https://"):
            provenance_status = "invalid"
            blockers.append("provenance_source_url_not_https")
        retrieved_at = None
        if provenance_status == "valid":
            try:
                retrieved_at = _utc(fixture["retrieved_at_utc"], context, "retrieved_at_utc")
            except FixtureReadinessError:
                provenance_status = "invalid"
                blockers.append("provenance_retrieved_at_utc_invalid")

        freshness_status = "unknown"
        age_hours = None
        if retrieved_at is not None:
            age_hours = (now - retrieved_at).total_seconds() / 3600
            if age_hours < 0:
                freshness_status = "future_timestamp"
                blockers.append("provenance_retrieval_timestamp_in_future")
            elif age_hours <= freshness_limit_hours:
                freshness_status = "fresh"
            else:
                freshness_status = "stale"
                blockers.append("source_snapshot_stale")
        else:
            blockers.append("source_freshness_unverifiable")

        schedule_age_hours = None
        schedule_freshness_status = "unknown"
        schedule_evidence_output = None
        if schedule is not None:
            schedule_retrieved_at = _utc(
                schedule["retrieved_at_utc"], context, "schedule_evidence.retrieved_at_utc"
            )
            schedule_age_hours = (now - schedule_retrieved_at).total_seconds() / 3600
            if schedule_age_hours < 0:
                schedule_freshness_status = "future_timestamp"
                blockers.append("schedule_evidence_retrieval_timestamp_in_future")
            elif schedule_age_hours <= freshness_limit_hours:
                schedule_freshness_status = "fresh"
            else:
                schedule_freshness_status = "stale"
                blockers.append("schedule_evidence_stale")
            schedule_evidence_output = {
                "source_publisher": schedule["source_publisher"],
                "source_url": schedule["source_url"],
                "retrieved_at_utc": schedule["retrieved_at_utc"],
                "payload_sha256": schedule["payload_sha256"],
                "retained_artifact_ref": schedule["retained_artifact_ref"],
                "evidence_refs": list(schedule["evidence_refs"]),
                "reviewer_id": schedule["reviewer_id"],
                "reviewed_at_utc": schedule["reviewed_at_utc"],
                "freshness_status": schedule_freshness_status,
                "age_hours": round(schedule_age_hours, 3),
                "limit_hours": float(freshness_limit_hours),
            }

        freshness_states = [freshness_status, schedule_freshness_status]
        if "future_timestamp" in freshness_states:
            freshness_status = "future_timestamp"
        elif "stale" in freshness_states:
            freshness_status = "stale"
        elif all(state == "fresh" for state in freshness_states):
            freshness_status = "fresh"
        else:
            freshness_status = "unknown"

        if lifecycle_status != "scheduled":
            blockers.append("fixture_lifecycle_not_scheduled")

        identity_ready = (
            projection.get("identity_status") == "evidence_reviewed"
            and bool(projection.get("canonical_fixture_id"))
        )
        if not identity_ready:
            blockers.append("canonical_fixture_identity_not_reviewed")
        prediction_ready = (
            identity_ready
            and schedule_status == "confirmed"
            and lifecycle_status == "scheduled"
            and kickoff_status == "exact"
            and provenance_status == "valid"
            and freshness_status == "fresh"
            and schedule_freshness_status == "fresh"
        )
        results.append({
            "canonical_fixture_id": projection.get("canonical_fixture_id") if identity_ready else None,
            "source_id": source_id,
            "source_fixture_id": source_fixture_id,
            "source_record_hash": source_hash,
            "source_reported_status": source_status,
            "lifecycle_status": lifecycle_status,
            "schedule_confirmation_status": schedule_status,
            "kickoff_at_utc": kickoff_utc,
            "kickoff_evidence_status": kickoff_status,
            "provenance_status": provenance_status,
            "retrieved_at_utc": fixture.get("retrieved_at_utc") if provenance_status == "valid" else None,
            "freshness_status": freshness_status,
            "source_age_hours": round(age_hours, 3) if age_hours is not None else None,
            "schedule_evidence": schedule_evidence_output,
            "schedule_evidence_freshness_status": schedule_freshness_status,
            "schedule_evidence_age_hours": round(schedule_age_hours, 3) if schedule_age_hours is not None else None,
            "prediction_ready": prediction_ready,
            "blockers": blockers,
        })

    return {
        "assessment_version": READINESS_ASSESSMENT_VERSION,
        "generated_at_utc": generated_at_utc,
        "freshness_limit_hours": freshness_limit_hours,
        "records": results,
        "summary": {
            "fixture_count": len(results),
            "prediction_ready_count": sum(row["prediction_ready"] for row in results),
            "blocked_count": sum(not row["prediction_ready"] for row in results),
            "writes_performed": 0,
            "provider_requests_performed": 0,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", default="data/processed/fixtures.csv")
    parser.add_argument("--canonical-projection", required=True)
    parser.add_argument("--schedule-evidence", required=True)
    parser.add_argument("--generated-at-utc", required=True)
    parser.add_argument("--freshness-limit-hours", type=float, required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    with Path(args.fixtures).open("r", encoding="utf-8-sig", newline="") as handle:
        fixtures = list(csv.DictReader(handle))
    projection = json.loads(Path(args.canonical_projection).read_text(encoding="utf-8"))
    schedule = json.loads(Path(args.schedule_evidence).read_text(encoding="utf-8"))
    result = build_fixture_readiness_assessment(
        fixtures,
        canonical_fixture_projection=projection,
        schedule_evidence_registry=schedule,
        generated_at_utc=args.generated_at_utc,
        freshness_limit_hours=args.freshness_limit_hours,
    )
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["summary"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
