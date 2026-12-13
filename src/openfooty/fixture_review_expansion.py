"""Expand an audited fixture packet with retained, unaudited source rows.

The expansion is offline and additive: existing audited items are preserved
byte-for-byte, while every additional source row is explicitly marked pending.
No official evidence, canonical identity, lifecycle, or readiness is inferred.
"""
from __future__ import annotations

from collections import Counter
from typing import Any


class FixtureReviewExpansionError(ValueError):
    """The source packet or retained source rows cannot be expanded safely."""


def expand_fixture_candidate_packet(
    packet: dict[str, Any],
    fixture_rows: list[dict[str, Any]],
    team_rows: list[dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, int]]:
    if not isinstance(packet, dict) or packet.get("contract_version") != "openfooty-fixture-candidate-review-packet-v1":
        raise FixtureReviewExpansionError("unsupported fixture candidate packet")
    if not isinstance(packet.get("items"), list) or not packet["items"]:
        raise FixtureReviewExpansionError("packet items must be a non-empty array")
    if not isinstance(fixture_rows, list) or not isinstance(team_rows, list):
        raise FixtureReviewExpansionError("retained fixture and team rows must be arrays")

    existing_ids: set[str] = set()
    for index, item in enumerate(packet["items"]):
        source = item.get("source_identity") if isinstance(item, dict) else None
        fixture_id = source.get("source_fixture_id") if isinstance(source, dict) else None
        if not isinstance(fixture_id, str) or not fixture_id.strip():
            raise FixtureReviewExpansionError(f"packet item {index} has no source fixture ID")
        if fixture_id in existing_ids:
            raise FixtureReviewExpansionError(f"duplicate packet source fixture ID: {fixture_id}")
        existing_ids.add(fixture_id)

    team_index: dict[str, dict[str, Any]] = {}
    for index, team in enumerate(team_rows):
        if not isinstance(team, dict):
            raise FixtureReviewExpansionError(f"team_rows[{index}] must be an object")
        team_id = str(team.get("team_id") or "").strip()
        if not team_id or team_id in team_index:
            raise FixtureReviewExpansionError(f"team_rows[{index}] has a missing or duplicate team ID")
        team_index[team_id] = team

    seen_source_ids: set[str] = set()
    additions: list[dict[str, Any]] = []
    blockers_count: Counter[str] = Counter()
    artifact = packet.get("source_snapshot") or {}
    artifact_id = artifact.get("artifact_id")
    artifact_sha = artifact.get("sha256")

    for index, row in enumerate(fixture_rows):
        if not isinstance(row, dict):
            raise FixtureReviewExpansionError(f"fixture_rows[{index}] must be an object")
        fixture_id = str(row.get("fixture_id") or "").strip()
        if not fixture_id:
            raise FixtureReviewExpansionError(f"fixture_rows[{index}] has no fixture ID")
        if fixture_id in seen_source_ids:
            raise FixtureReviewExpansionError(f"duplicate retained source fixture ID: {fixture_id}")
        seen_source_ids.add(fixture_id)
        if fixture_id in existing_ids:
            continue
        source_id = str(row.get("source_id") or "").strip()
        if not source_id:
            raise FixtureReviewExpansionError(f"{fixture_id} has no source namespace")
        home_id = str(row.get("home_team_id") or "").strip()
        away_id = str(row.get("away_team_id") or "").strip()
        home_row = team_index.get(home_id)
        away_row = team_index.get(away_id)
        blockers = [
            "official_schedule_crosscheck_not_available",
            "canonical_team_identity_links_not_reviewed",
            "canonical_fixture_identity_not_reviewed",
            "schedule_lifecycle_not_reviewed",
            "current_schedule_reconfirmation_required",
        ]
        if not home_row or not away_row:
            blockers.append("source_team_reference_unresolved")
        if not row.get("kickoff_time_local") or not row.get("kickoff_timezone"):
            blockers.append("source_kickoff_timezone_missing_or_unverified")
        if not row.get("record_hash"):
            blockers.append("source_record_hash_missing")
        for blocker in blockers:
            blockers_count[blocker] += 1
        additions.append({
            "review_key": f"{source_id}:{fixture_id}",
            "source_identity": {
                "source_id": source_id,
                "source_fixture_id": fixture_id,
                "source_record_hash": row.get("record_hash"),
                "source_url": row.get("source_url"),
                "retrieved_at_utc": row.get("retrieved_at_utc"),
                "parser_version": row.get("parser_version"),
                "artifact_id": artifact_id,
                "artifact_sha256": artifact_sha,
            },
            "source_fixture": {
                "competition_id": row.get("competition_id"),
                "season_id": row.get("season_id"),
                "kickoff_date": row.get("kickoff_date"),
                "kickoff_time_local": row.get("kickoff_time_local"),
                "kickoff_timezone": row.get("kickoff_timezone"),
                "raw_status": row.get("status"),
                "home_team": {
                    "source_team_id": home_id or None,
                    "source_team_record_hash": (home_row or {}).get("record_hash"),
                    "source_name": (home_row or {}).get("name"),
                },
                "away_team": {
                    "source_team_id": away_id or None,
                    "source_team_record_hash": (away_row or {}).get("record_hash"),
                    "source_name": (away_row or {}).get("name"),
                },
            },
            "official_crosscheck": {
                "audit_status": "not_audited",
                "fixture_identity_confirmed_by_audit": False,
                "official_home_name": None,
                "official_away_name": None,
                "official_source_id": None,
                "football_data_event_id": None,
                "football_data_utc": None,
                "official_local_time": None,
                "official_timezone": None,
                "broadcaster_time_source_id": None,
                "official_time_status": "not_checked",
                "openfootball_clock_result": "not_checked",
                "openfootball_difference_minutes": None,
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
            "blockers": blockers,
            "evidence_refs": [
                f"artifact:{artifact_id}#processed/fixtures.csv",
                f"source-fixture:{fixture_id}",
            ] if artifact_id else [f"source-fixture:{fixture_id}"],
        })

    expanded = dict(packet)
    expanded["items"] = [*packet["items"], *additions]
    previous_summary = dict(packet.get("summary") or {})
    previous_summary.update({
        "source_fixture_rows_seen": len(fixture_rows),
        "previously_audited_items_preserved": len(packet["items"]),
        "unaudited_source_rows_added": len(additions),
        "total_review_items": len(expanded["items"]),
        "unaudited_items": len(additions),
        "canonical_fixture_ids_assigned": 0,
        "canonical_team_ids_assigned": 0,
        "schedule_lifecycle_approvals": 0,
        "selection_ready_count": 0,
        "provider_requests_attempted": 0,
        "production_writes_performed": 0,
        "unaudited_blocker_counts": dict(sorted(blockers_count.items())),
    })
    expanded["summary"] = previous_summary
    expanded["review_expansion"] = {
        "contract_version": "openfooty-fixture-review-expansion-v1",
        "mode": "append_only_unaudited_source_rows",
        "audited_items_modified": 0,
        "unaudited_items_added": len(additions),
        "official_evidence_inferred": 0,
        "canonical_mappings_created": 0,
        "schedule_approvals_created": 0,
        "provider_requests_attempted": 0,
        "production_writes_performed": 0,
    }
    return expanded, {
        "source_fixture_rows_seen": len(fixture_rows),
        "audited_items_preserved": len(packet["items"]),
        "unaudited_items_added": len(additions),
        "total_review_items": len(expanded["items"]),
        "selection_ready_count": 0,
        "provider_requests_attempted": 0,
        "production_writes_performed": 0,
    }
