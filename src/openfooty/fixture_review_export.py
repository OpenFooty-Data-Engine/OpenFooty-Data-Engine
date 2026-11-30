"""Export a retained fixture candidate packet as a human-review CSV."""
from __future__ import annotations
import csv
import io
from typing import Any

COLUMNS = (
    "review_key", "source_id", "source_fixture_id", "source_record_hash",
    "source_url", "source_retrieved_at_utc", "source_parser_version",
    "competition_id", "season_id", "kickoff_date", "source_kickoff_time_local",
    "source_kickoff_timezone", "raw_source_status", "source_home_team_id",
    "source_home_team_name", "source_home_team_hash", "source_away_team_id",
    "source_away_team_name", "source_away_team_hash", "official_home_name",
    "official_away_name", "official_source_id", "football_data_event_id",
    "football_data_utc", "official_local_time", "official_timezone",
    "official_time_status", "broadcaster_time_source_id", "football_charts_clock",
    "openfootball_clock_result", "openfootball_difference_minutes",
    "identity_review_status", "canonical_fixture_id_existing",
    "canonical_home_team_id_existing", "canonical_away_team_id_existing",
    "schedule_review_status", "lifecycle_status_existing",
    "confirmation_status_existing", "current_schedule_reconfirmation_required",
    "selection_ready", "blockers", "evidence_refs", "reviewer", "reviewed_at_utc",
    "review_decision", "reviewed_canonical_fixture_id",
    "reviewed_canonical_home_team_id", "reviewed_canonical_away_team_id",
    "reviewed_lifecycle_status", "reviewed_confirmation_status",
    "reviewed_current_schedule_source_ref", "review_notes",
)

class FixtureReviewExportError(ValueError):
    """Unsafe or malformed packet for review export."""

def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        raise FixtureReviewExportError("nested values must be explicitly flattened")
    return str(value)

def build_fixture_review_csv(packet: dict[str, Any]) -> tuple[str, dict[str, int]]:
    if not isinstance(packet, dict) or packet.get("contract_version") != "openfooty-fixture-candidate-review-packet-v1":
        raise FixtureReviewExportError("unsupported candidate packet contract")
    guardrails = packet.get("guardrails")
    if not isinstance(guardrails, dict) or guardrails.get("offline_only") is not True:
        raise FixtureReviewExportError("packet must explicitly declare offline_only")
    for key in ("canonical_fixture_mappings_created", "canonical_team_mappings_created",
                "schedule_lifecycle_approvals", "provider_requests_attempted",
                "production_writes_performed"):
        if guardrails.get(key) != 0:
            raise FixtureReviewExportError(f"packet guardrail {key} must be zero")
    items = packet.get("items")
    if not isinstance(items, list) or not items:
        raise FixtureReviewExportError("candidate packet items must be a non-empty array")
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=COLUMNS, lineterminator=chr(10))
    writer.writeheader()
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise FixtureReviewExportError(f"items[{index}] must be an object")
        source, fixture = item.get("source_identity"), item.get("source_fixture")
        official, identity = item.get("official_crosscheck"), item.get("identity_review")
        schedule = item.get("schedule_review")
        if not all(isinstance(v, dict) for v in (source, fixture, official, identity, schedule)):
            raise FixtureReviewExportError(f"items[{index}] is missing a required evidence section")
        home, away = fixture.get("home_team"), fixture.get("away_team")
        if not isinstance(home, dict) or not isinstance(away, dict):
            raise FixtureReviewExportError(f"items[{index}] is missing source team evidence")
        blockers, refs = item.get("blockers", []), item.get("evidence_refs", [])
        if not isinstance(blockers, list) or not isinstance(refs, list):
            raise FixtureReviewExportError(f"items[{index}] blockers and evidence_refs must be arrays")
        row = {
            "review_key": item.get("review_key"), "source_id": source.get("source_id"),
            "source_fixture_id": source.get("source_fixture_id"),
            "source_record_hash": source.get("source_record_hash"), "source_url": source.get("source_url"),
            "source_retrieved_at_utc": source.get("retrieved_at_utc"),
            "source_parser_version": source.get("parser_version"),
            "competition_id": fixture.get("competition_id"), "season_id": fixture.get("season_id"),
            "kickoff_date": fixture.get("kickoff_date"),
            "source_kickoff_time_local": fixture.get("kickoff_time_local"),
            "source_kickoff_timezone": fixture.get("kickoff_timezone"),
            "raw_source_status": fixture.get("raw_status"),
            "source_home_team_id": home.get("source_team_id"),
            "source_home_team_name": home.get("source_name"),
            "source_home_team_hash": home.get("source_team_record_hash"),
            "source_away_team_id": away.get("source_team_id"),
            "source_away_team_name": away.get("source_name"),
            "source_away_team_hash": away.get("source_team_record_hash"),
            "official_home_name": official.get("official_home_name"),
            "official_away_name": official.get("official_away_name"),
            "official_source_id": official.get("official_source_id"),
            "football_data_event_id": official.get("football_data_event_id"),
            "football_data_utc": official.get("football_data_utc"),
            "official_local_time": official.get("official_local_time"),
            "official_timezone": official.get("official_timezone"),
            "official_time_status": official.get("official_time_status"),
            "broadcaster_time_source_id": official.get("broadcaster_time_source_id"),
            "football_charts_clock": official.get("football_charts_clock"),
            "openfootball_clock_result": official.get("openfootball_clock_result"),
            "openfootball_difference_minutes": official.get("openfootball_difference_minutes"),
            "identity_review_status": identity.get("review_status"),
            "canonical_fixture_id_existing": identity.get("canonical_fixture_id"),
            "canonical_home_team_id_existing": identity.get("canonical_home_team_id"),
            "canonical_away_team_id_existing": identity.get("canonical_away_team_id"),
            "schedule_review_status": schedule.get("review_status"),
            "lifecycle_status_existing": schedule.get("lifecycle_status"),
            "confirmation_status_existing": schedule.get("confirmation_status"),
            "current_schedule_reconfirmation_required": schedule.get("current_schedule_reconfirmation_required"),
            "selection_ready": item.get("selection_ready"),
            "blockers": ";".join(_text(v) for v in blockers),
            "evidence_refs": ";".join(_text(v) for v in refs),
        }
        for column in COLUMNS:
            row.setdefault(column, "")
        writer.writerow({column: _text(row[column]) for column in COLUMNS})
    return output.getvalue(), {
        "fixture_rows_exported": len(items), "reviewer_decision_fields_blank": len(items),
        "canonical_mappings_created": 0, "schedule_approvals_created": 0,
        "provider_requests_attempted": 0, "production_writes_performed": 0,
    }
