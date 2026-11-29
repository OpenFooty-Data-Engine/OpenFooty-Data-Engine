"""Build a review-only fixture packet from retained official cross-check evidence.

This module joins an audited fixture sample to its exact retained OpenFootball
CSV rows. It does not create canonical IDs, approve team identities, confirm
current lifecycle, derive UTC, or mark fixtures selectable.
"""
from __future__ import annotations

from collections import Counter
from typing import Any

SOURCE_ID = "openfootball_football_json"
REPORT_FIELDS = (
    "competition_id", "date", "official_home_name", "official_away_name",
    "football_data_event_id", "openfootball_fixture_id", "official_local_time",
    "official_timezone", "football_data_utc", "football_charts_clock",
    "openfootball_local_clock", "openfootball_clock_result",
    "openfootball_difference_minutes", "official_source_id",
    "broadcaster_time_source_id",
)


class FixtureCandidateReviewError(ValueError):
    """Retained fixture review inputs are incomplete or inconsistent."""


def _required_text(row: dict[str, Any], field: str, context: str) -> str:
    value = row.get(field)
    if not isinstance(value, str) or not value.strip():
        raise FixtureCandidateReviewError(f"{context}.{field} must be a non-empty string")
    return value.strip()


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise FixtureCandidateReviewError("optional report text values must be strings or null")
    return value.strip() or None


def _index_unique(rows: list[dict[str, Any]], key: str, context: str) -> dict[str, dict[str, Any]]:
    indexed: dict[str, dict[str, Any]] = {}
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise FixtureCandidateReviewError(f"{context}[{index}] must be an object")
        value = _required_text(row, key, f"{context}[{index}]")
        if value in indexed:
            raise FixtureCandidateReviewError(f"duplicate {context} {key}: {value}")
        indexed[value] = row
    return indexed


def _report_rows(report: dict[str, Any]) -> list[dict[str, Any]]:
    if report.get("report_id") != "layer4_30_fixture_official_schedule_crosscheck":
        raise FixtureCandidateReviewError("unsupported official cross-check report")
    if report.get("field_order") != list(REPORT_FIELDS):
        raise FixtureCandidateReviewError("official cross-check field order is unsupported")
    rows = report.get("fixtures")
    if not isinstance(rows, list) or not rows:
        raise FixtureCandidateReviewError("official cross-check fixtures must be a non-empty array")
    result: list[dict[str, Any]] = []
    for index, values in enumerate(rows):
        if not isinstance(values, list) or len(values) != len(REPORT_FIELDS):
            raise FixtureCandidateReviewError(f"fixtures[{index}] has an invalid field count")
        result.append(dict(zip(REPORT_FIELDS, values, strict=True)))
    return result


def build_fixture_candidate_review_packet(
    fixture_rows: list[dict[str, Any]],
    team_rows: list[dict[str, Any]],
    official_crosscheck: dict[str, Any],
    *,
    openfootball_artifact_sha256: str,
    generated_at_utc: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Join 30-fixture official audit rows to exact source rows without approval."""
    if not isinstance(official_crosscheck, dict):
        raise FixtureCandidateReviewError("official cross-check report must be an object")
    if not isinstance(generated_at_utc, str) or not generated_at_utc.endswith("Z"):
        raise FixtureCandidateReviewError("generated_at_utc must be UTC and end in Z")
    artifact = official_crosscheck.get("source_artifacts", {}).get("openfootball", {})
    expected_sha = artifact.get("sha256")
    if openfootball_artifact_sha256 != expected_sha:
        raise FixtureCandidateReviewError("OpenFootball artifact SHA-256 does not match the audit report")
    if len(openfootball_artifact_sha256) != 64 or any(
        char not in "0123456789abcdef" for char in openfootball_artifact_sha256
    ):
        raise FixtureCandidateReviewError("OpenFootball artifact SHA-256 is invalid")

    fixture_index = _index_unique(fixture_rows, "fixture_id", "fixture_rows")
    team_index = _index_unique(team_rows, "team_id", "team_rows")
    audited = _report_rows(official_crosscheck)
    sample_size = official_crosscheck.get("sample_design", {}).get("sample_size")
    if sample_size != len(audited):
        raise FixtureCandidateReviewError("official audit sample_size does not match fixture rows")
    summary = official_crosscheck.get("summary", {})
    if summary.get("official_fixture_identity_confirmed") != len(audited):
        raise FixtureCandidateReviewError("official fixture identity confirmation count does not match sample")

    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    clock_counts: Counter[str] = Counter()
    official_time_count = 0
    broadcaster_time_count = 0

    for index, evidence in enumerate(audited):
        context = f"official_crosscheck.fixtures[{index}]"
        source_fixture_id = _required_text(evidence, "openfootball_fixture_id", context)
        if source_fixture_id in seen:
            raise FixtureCandidateReviewError(f"duplicate audited OpenFootball fixture ID: {source_fixture_id}")
        seen.add(source_fixture_id)
        source = fixture_index.get(source_fixture_id)
        if source is None:
            raise FixtureCandidateReviewError(
                f"audited fixture is absent from exact retained CSV rows: {source_fixture_id}"
            )
        if _required_text(source, "source_id", source_fixture_id) != SOURCE_ID:
            raise FixtureCandidateReviewError(f"{source_fixture_id} has an unexpected source_id")
        for source_field, report_field in (
            ("competition_id", "competition_id"),
            ("kickoff_date", "date"),
        ):
            if _required_text(source, source_field, source_fixture_id) != _required_text(
                evidence, report_field, context
            ):
                raise FixtureCandidateReviewError(
                    f"{source_fixture_id} {source_field} does not match the official audit row"
                )

        home_id = _required_text(source, "home_team_id", source_fixture_id)
        away_id = _required_text(source, "away_team_id", source_fixture_id)
        if home_id == away_id:
            raise FixtureCandidateReviewError(f"{source_fixture_id} has identical home/away team IDs")
        home = team_index.get(home_id)
        away = team_index.get(away_id)
        if home is None or away is None:
            raise FixtureCandidateReviewError(f"{source_fixture_id} has an unresolved source team reference")
        for team in (home, away):
            if _required_text(team, "source_id", "team_row") != SOURCE_ID:
                raise FixtureCandidateReviewError(f"{source_fixture_id} references a team from another source")

        report_clock = _optional_text(evidence.get("openfootball_local_clock"))
        source_clock = _optional_text(source.get("kickoff_time_local"))
        if report_clock != source_clock:
            raise FixtureCandidateReviewError(
                f"{source_fixture_id} OpenFootball clock does not match the retained source row"
            )
        clock_result = _required_text(evidence, "openfootball_clock_result", context)
        if clock_result not in {"match", "mismatch", "missing", "broadcaster_match"}:
            raise FixtureCandidateReviewError(f"{source_fixture_id} has unsupported clock result")
        clock_counts[clock_result] += 1

        official_local_time = _optional_text(evidence.get("official_local_time"))
        official_timezone = _optional_text(evidence.get("official_timezone"))
        broadcaster_ref = _optional_text(evidence.get("broadcaster_time_source_id"))
        if official_local_time and official_timezone:
            official_time_count += 1
            official_time_status = "official_time_recorded"
        elif broadcaster_ref:
            broadcaster_time_count += 1
            official_time_status = "broadcaster_time_only"
        else:
            official_time_status = "official_time_not_recorded"

        official_source = _required_text(evidence, "official_source_id", context)
        event_id = _required_text(evidence, "football_data_event_id", context)
        source_hash = _required_text(source, "record_hash", source_fixture_id)
        if len(source_hash) != 64 or any(char not in "0123456789abcdef" for char in source_hash):
            raise FixtureCandidateReviewError(f"{source_fixture_id} source record hash is invalid")

        items.append({
            "review_key": f"{SOURCE_ID}:{source_fixture_id}",
            "source_identity": {
                "source_id": SOURCE_ID,
                "source_fixture_id": source_fixture_id,
                "source_record_hash": source_hash,
                "source_url": source.get("source_url") or None,
                "retrieved_at_utc": source.get("retrieved_at_utc") or None,
                "parser_version": source.get("parser_version") or None,
                "artifact_id": artifact.get("artifact_id"),
                "artifact_sha256": openfootball_artifact_sha256,
            },
            "source_fixture": {
                "competition_id": source["competition_id"],
                "season_id": source.get("season_id"),
                "kickoff_date": source["kickoff_date"],
                "kickoff_time_local": source_clock,
                "kickoff_timezone": _optional_text(source.get("kickoff_timezone")),
                "raw_status": source.get("status") or None,
                "home_team": {
                    "source_team_id": home_id,
                    "source_team_record_hash": home.get("record_hash"),
                    "source_name": home.get("name"),
                },
                "away_team": {
                    "source_team_id": away_id,
                    "source_team_record_hash": away.get("record_hash"),
                    "source_name": away.get("name"),
                },
            },
            "official_crosscheck": {
                "fixture_identity_confirmed_by_audit": True,
                "official_home_name": evidence.get("official_home_name"),
                "official_away_name": evidence.get("official_away_name"),
                "official_source_id": official_source,
                "football_data_event_id": event_id,
                "football_data_utc": _optional_text(evidence.get("football_data_utc")),
                "football_charts_clock": _optional_text(evidence.get("football_charts_clock")),
                "official_local_time": official_local_time,
                "official_timezone": official_timezone,
                "broadcaster_time_source_id": broadcaster_ref,
                "official_time_status": official_time_status,
                "openfootball_clock_result": clock_result,
                "openfootball_difference_minutes": evidence.get("openfootball_difference_minutes"),
            },
            "identity_review": {
                "review_status": "pending_manual_review",
                "canonical_fixture_id": None,
                "canonical_home_team_id": None,
                "canonical_away_team_id": None,
                "canonical_mappings_created": 0,
            },
            "schedule_review": {
                "review_status": "not_reviewed",
                "lifecycle_status": "unknown",
                "confirmation_status": "unconfirmed",
                "current_schedule_reconfirmation_required": True,
            },
            "selection_ready": False,
            "blockers": [
                "canonical_team_identity_links_not_reviewed",
                "canonical_fixture_identity_not_reviewed",
                "schedule_lifecycle_not_reviewed",
                "current_schedule_reconfirmation_required",
            ] + (
                ["openfootball_kickoff_timezone_missing_or_unverified"]
                if not _optional_text(source.get("kickoff_timezone")) else []
            ),
            "evidence_refs": [
                f"artifact:{artifact.get('artifact_id')}#processed/fixtures.csv",
                f"official-source:{official_source}",
                f"football-data-event:{event_id}",
            ] + ([f"broadcaster-source:{broadcaster_ref}"] if broadcaster_ref else []),
        })

    expected_counts = {
        "match": summary.get("openfootball_clock_matches"),
        "mismatch": summary.get("openfootball_clock_mismatches"),
        "missing": summary.get("openfootball_clock_missing"),
        "broadcaster_match": summary.get("openfootball_clock_broadcaster_only"),
    }
    if any(clock_counts[key] != value for key, value in expected_counts.items()):
        raise FixtureCandidateReviewError("OpenFootball clock outcome counts do not match audit summary")
    if official_time_count != summary.get("official_kickoff_time_verified"):
        raise FixtureCandidateReviewError("official kickoff-time count does not match audit summary")
    if broadcaster_time_count != summary.get("broadcaster_kickoff_time_only"):
        raise FixtureCandidateReviewError("broadcaster-only kickoff count does not match audit summary")

    result_summary = {
        "audit_report_id": official_crosscheck["report_id"],
        "audit_checked_at": official_crosscheck.get("checked_at"),
        "sample_size": len(items),
        "exact_source_fixture_rows_joined": len(items),
        "source_team_references_resolved": len(items) * 2,
        "official_fixture_identity_confirmed": len(items),
        "official_kickoff_time_verified": official_time_count,
        "broadcaster_time_only": broadcaster_time_count,
        "openfootball_clock_outcomes": dict(sorted(clock_counts.items())),
        "canonical_fixture_ids_assigned": 0,
        "canonical_team_ids_assigned": 0,
        "schedule_lifecycle_approvals": 0,
        "selection_ready_count": 0,
        "provider_requests_attempted": 0,
        "production_writes_performed": 0,
    }
    packet = {
        "contract_version": "openfooty-fixture-candidate-review-packet-v1",
        "generated_at_utc": generated_at_utc,
        "source_snapshot": {
            "artifact_id": artifact.get("artifact_id"),
            "run_id": artifact.get("run_id"),
            "sha256": openfootball_artifact_sha256,
        },
        "summary": result_summary,
        "items": items,
        "guardrails": {
            "offline_only": True,
            "source_rows_modified": False,
            "canonical_fixture_mappings_created": 0,
            "canonical_team_mappings_created": 0,
            "schedule_lifecycle_approvals": 0,
            "provider_requests_attempted": 0,
            "production_writes_performed": 0,
            "prediction_execution_enabled": False,
            "model_or_prediction_state_changed": False,
        },
    }
    return packet, result_summary
