"""Offline comparison of reconstructed standings with a complete official snapshot."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Mapping

FIELDS = (
    "played", "wins", "draws", "losses", "goals_for",
    "goals_against", "goal_difference", "points",
)


def _instant(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def compare_reconstruction_to_official_standings(
    reconstruction: Mapping[str, Any],
    official_snapshot: Mapping[str, Any],
) -> dict[str, Any]:
    """Compare only an exact-scope, reviewed, complete official table snapshot.

    Provider positions and unverified tie-break semantics are retained separately
    and never used to rank the reconstructed rows.
    """
    if not isinstance(reconstruction, Mapping) or not isinstance(official_snapshot, Mapping):
        raise ValueError("reconstruction and official_snapshot must be objects")
    competition = reconstruction.get("competition")
    season = reconstruction.get("season")
    as_of = reconstruction.get("as_of_utc")
    knowledge = _instant(reconstruction.get("knowledge_cutoff_utc"))
    if not competition or not season or not _instant(as_of) or knowledge is None:
        raise ValueError("reconstruction requires exact scope and timezone-aware cutoffs")
    if official_snapshot.get("competition") != competition or official_snapshot.get("season") != season:
        raise ValueError("official snapshot competition/season does not match reconstruction")
    if official_snapshot.get("as_of_utc") != as_of:
        raise ValueError("official snapshot as-of timestamp must exactly match reconstruction")

    blocked: list[str] = []
    if official_snapshot.get("coverage_status") != "OFFICIAL_STANDINGS_REGISTER_COMPLETE":
        blocked.append("official_standings_register_not_complete")
    if official_snapshot.get("source_authority") not in {"competition_organiser", "governing_body"}:
        blocked.append("official_source_authority_not_primary")
    for field in ("source_publisher", "retained_artifact_ref", "reviewer_id"):
        if not isinstance(official_snapshot.get(field), str) or not official_snapshot[field].strip():
            blocked.append(f"missing_{field}")
    if not isinstance(official_snapshot.get("source_url"), str) or not official_snapshot["source_url"].startswith("https://"):
        blocked.append("official_source_url_not_https")
    digest = official_snapshot.get("payload_sha256")
    if not isinstance(digest, str) or len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        blocked.append("official_payload_sha256_invalid")
    refs = official_snapshot.get("evidence_refs")
    if not isinstance(refs, list) or not refs or not all(isinstance(ref, str) and ref.strip() for ref in refs):
        blocked.append("official_evidence_refs_missing")
    if official_snapshot.get("review_status") != "APPROVED":
        blocked.append("official_snapshot_not_approved")
    retrieved = _instant(official_snapshot.get("retrieved_at_utc"))
    reviewed = _instant(official_snapshot.get("reviewed_at_utc"))
    if retrieved is None or reviewed is None:
        blocked.append("official_snapshot_timestamps_invalid")
    else:
        if reviewed < retrieved:
            blocked.append("official_review_predates_retrieval")
        if retrieved > knowledge or reviewed > knowledge:
            blocked.append("official_snapshot_not_known_by_knowledge_cutoff")

    official_rows = official_snapshot.get("rows")
    reconstructed_rows = reconstruction.get("rows")
    if not isinstance(official_rows, list) or not isinstance(reconstructed_rows, list):
        raise ValueError("both official and reconstructed rows must be arrays")
    if official_snapshot.get("team_count") != len(official_rows):
        blocked.append("official_team_count_does_not_match_rows")
    official_map: dict[str, Mapping[str, Any]] = {}
    for row in official_rows:
        if not isinstance(row, Mapping):
            blocked.append("official_team_row_not_object")
            continue
        team_id = str(row.get("team_id") or "")
        if not team_id or team_id in official_map:
            blocked.append("official_team_identity_missing_or_duplicate")
            continue
        if row.get("team_identity_status") != "VERIFIED":
            blocked.append(f"official_team_identity_unverified:{team_id}")
        official_map[team_id] = row

    if blocked:
        return {
            "contract_version": "openfooty-official-standings-comparison-v1",
            "competition": competition, "season": season, "as_of_utc": as_of,
            "comparison_status": "BLOCKED_OFFICIAL_SNAPSHOT_EVIDENCE",
            "blocked_reasons": sorted(set(blocked)),
            "field_comparisons": [], "unresolved_conflicts": [],
            "official_positions": [],
            "official_row_count": len(official_rows),
            "reconstructed_row_count": len(reconstructed_rows),
            "canonical_standings_eligible": False, "model_feature_eligible": False,
            "position_status": "NOT_COMPARED_OFFICIAL_TIE_BREAK_RULE_NOT_ADJUDICATED",
        }

    reconstructed_map: dict[str, Mapping[str, Any]] = {}
    for row in reconstructed_rows:
        if not isinstance(row, Mapping):
            raise ValueError("reconstructed team rows must be objects")
        team_id = str(row.get("team_id") or "")
        if not team_id or team_id in reconstructed_map:
            raise ValueError("reconstructed team IDs must be present and unique")
        reconstructed_map[team_id] = row

    comparisons: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    positions: list[dict[str, Any]] = []
    for team_id in sorted(set(official_map) | set(reconstructed_map)):
        official = official_map.get(team_id)
        reconstructed = reconstructed_map.get(team_id)
        if official is None or reconstructed is None:
            reason = "RECONSTRUCTED_TEAM_ROW_MISSING" if reconstructed is None else "OFFICIAL_TEAM_ROW_MISSING"
            conflict = {"team_id": team_id, "field": "team_id", "reason": reason}
            conflicts.append(conflict)
            comparisons.append({**conflict, "official_value": None, "reconstructed_value": None, "status": reason})
            continue
        for field in FIELDS:
            official_value = official.get(field)
            reconstructed_value = (
                reconstructed.get("points") if field == "points"
                else reconstructed.get("overall", {}).get(field)
            )
            if field not in official:
                status = "OFFICIAL_FIELD_MISSING"
            elif reconstructed_value is None:
                status = "RECONSTRUCTION_VALUE_UNAVAILABLE"
            elif official_value == reconstructed_value:
                status = "EXACT"
            else:
                status = "VALUE_MISMATCH"
            item = {
                "team_id": team_id, "field": field,
                "official_value": official_value,
                "reconstructed_value": reconstructed_value,
                "status": status,
            }
            comparisons.append(item)
            if status != "EXACT":
                conflicts.append({
                    "team_id": team_id, "field": field, "reason": status,
                    "official_value": official_value,
                    "reconstructed_value": reconstructed_value,
                })
        positions.append({
            "team_id": team_id,
            "official_position": official.get("position"),
            "status": "NOT_COMPARED_OFFICIAL_TIE_BREAK_RULE_NOT_ADJUDICATED",
        })

    status = "EXACT_MATCH" if not conflicts else "CONFLICTS_FOUND"
    return {
        "contract_version": "openfooty-official-standings-comparison-v1",
        "competition": competition, "season": season, "as_of_utc": as_of,
        "comparison_status": status, "blocked_reasons": [],
        "field_comparisons": comparisons, "unresolved_conflicts": conflicts,
        "official_positions": positions,
        "official_row_count": len(official_rows),
        "reconstructed_row_count": len(reconstructed_rows),
        "canonical_standings_eligible": False, "model_feature_eligible": False,
        "position_status": "NOT_COMPARED_OFFICIAL_TIE_BREAK_RULE_NOT_ADJUDICATED",
    }
