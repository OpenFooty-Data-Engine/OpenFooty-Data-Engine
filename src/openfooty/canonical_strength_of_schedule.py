"""Canonical strength-of-schedule build behind approved identity gates."""
from __future__ import annotations

from collections import Counter
from typing import Any

from openfooty.identity_registry import validate_identity_registry_snapshot
from openfooty.strength_of_schedule import build_strength_of_schedule_features
from openfooty.strength_of_schedule_contract import validate_strength_of_schedule_feature

REGISTRY_VERSION = "openfooty-team-identity-registry-v1"


def _text(value: object) -> str:
    return str(value).strip() if value not in (None, "") else ""


def _project_row(row, *, source_id, teams, links, memberships):
    competition_id = _text(row.get("competition_id"))
    season_id = _text(row.get("season_id"))
    mapping = {}
    blockers = {}
    for side in ("home_team", "away_team"):
        native_field = "home_team_id" if side == "home_team" else "away_team_id"
        native_id = _text(row.get(native_field))
        link = links.get((source_id, native_id, competition_id, season_id))
        reason = None
        team = None
        membership = None
        if not native_id:
            reason = "MISSING_SOURCE_TEAM_ID"
        elif link is None:
            reason = "NO_EXACT_SCOPED_SOURCE_LINK"
        elif link.get("link_status") != "approved":
            reason = "SOURCE_LINK_NOT_APPROVED"
        else:
            team = teams.get(link["canonical_team_id"])
            if team is None:
                reason = "CANONICAL_TEAM_NOT_FOUND"
            elif team.get("identity_status") != "evidence_reviewed":
                reason = "CANONICAL_IDENTITY_NOT_EVIDENCE_REVIEWED"
            else:
                membership = memberships.get((link["canonical_team_id"], competition_id, season_id))
                if membership is None or membership.get("membership_status") != "confirmed":
                    reason = "COMPETITION_SEASON_MEMBERSHIP_NOT_CONFIRMED"
        if reason:
            blockers[side] = reason
            mapping[side] = None
        else:
            mapping[side] = {
                "source_id": source_id,
                "source_team_id": native_id,
                "canonical_team_id": link["canonical_team_id"],
                "source_link_id": link["link_id"],
                "source_link_evidence_refs": list(link.get("evidence_refs", [])),
                "membership_id": membership["membership_id"],
                "membership_evidence_refs": list(membership.get("evidence_refs", [])),
                "canonical_identity_evidence_refs": list(team.get("identity_evidence_refs", [])),
            }
    if blockers:
        return None, {"mapping": mapping, "blockers": blockers}

    projected = dict(row)
    projected["home_team_id"] = mapping["home_team"]["canonical_team_id"]
    projected["away_team_id"] = mapping["away_team"]["canonical_team_id"]
    projected["source_id"] = source_id
    projected["match_id"] = _text(row.get("match_id") or row.get("source_record_id") or row.get("fixture_id"))
    projected["fixture_id"] = _text(row.get("fixture_id") or row.get("source_record_id") or row.get("match_id"))
    projected["source_record_id"] = _text(row.get("source_record_id") or row.get("match_id") or row.get("fixture_id"))
    projected["record_hash"] = _text(row.get("record_hash") or row.get("raw_record_sha256"))
    return projected, {"mapping": mapping, "blockers": {}}


def build_canonical_strength_of_schedule_report(
    history_matches: list[dict[str, Any]],
    target_fixtures: list[dict[str, Any]],
    registry: dict[str, Any],
    *,
    current_season_id: str,
    previous_season_id: str,
    source_id: str | None = None,
    same_competition_only: bool = True,
) -> dict[str, Any]:
    """Project source IDs only through approved exact-scope links, then build features."""
    registry_check = validate_identity_registry_snapshot(registry)
    if registry.get("registry_version") != REGISTRY_VERSION:
        raise ValueError("unsupported identity registry version")
    current_season_id = _text(current_season_id)
    previous_season_id = _text(previous_season_id)
    if not current_season_id or not previous_season_id or current_season_id == previous_season_id:
        raise ValueError("distinct current and previous season IDs are required")

    all_rows = history_matches + target_fixtures
    observed_sources = {_text(row.get("source_id")) for row in all_rows if _text(row.get("source_id"))}
    if source_id is None:
        if len(observed_sources) != 1:
            raise ValueError("inputs must declare exactly one source namespace")
        source_id = next(iter(observed_sources))
    source_id = _text(source_id)
    if not source_id or any(value != source_id for value in observed_sources):
        raise ValueError("all input rows must use the declared source namespace")

    teams = {row["canonical_team_id"]: row for row in registry.get("canonical_teams", [])}
    memberships = {
        (row["canonical_team_id"], row["competition_id"], row["season_id"]): row
        for row in registry.get("team_competition_memberships", [])
    }
    links = {}
    for link in registry.get("source_links", []):
        if link.get("source_id") != source_id:
            continue
        key = (
            source_id,
            link["source_team_id"],
            link.get("source_competition_id") or "",
            link.get("source_season_id") or "",
        )
        if key in links:
            raise ValueError(f"duplicate scoped source link: {key}")
        links[key] = link

    projected_history = []
    history_blockers = Counter()
    history_blocked_rows = 0
    older_history_count = 0
    for row in history_matches:
        if _text(row.get("season_id")) not in {current_season_id, previous_season_id}:
            older_history_count += 1
            continue
        projected, detail = _project_row(
            row, source_id=source_id, teams=teams, links=links, memberships=memberships
        )
        if projected is None:
            history_blocked_rows += 1
            for side, reason in detail["blockers"].items():
                history_blockers[f"{side}:{reason}"] += 1
            continue
        projected_history.append(projected)

    features = []
    blocked_targets = []
    for target in target_fixtures:
        fixture_id = _text(target.get("fixture_id") or target.get("source_record_id") or target.get("match_id"))
        if _text(target.get("season_id")) != current_season_id:
            blocked_targets.append({"fixture_id": fixture_id, "blockers": ["TARGET_NOT_IN_CURRENT_SEASON"]})
            continue
        projected, detail = _project_row(
            target, source_id=source_id, teams=teams, links=links, memberships=memberships
        )
        if projected is None:
            blockers = [f"{side}:{reason}" for side, reason in detail["blockers"].items()]
            blocked_targets.append({"fixture_id": fixture_id, "blockers": blockers})
            continue
        feature = build_strength_of_schedule_features(
            projected_history,
            [projected],
            current_season_id=current_season_id,
            previous_season_id=previous_season_id,
            same_competition_only=same_competition_only,
        )[0]
        features.append({
            "identity_namespace": REGISTRY_VERSION,
            "source_id": source_id,
            "target_team_mappings": detail["mapping"],
            "feature": validate_strength_of_schedule_feature(feature),
        })

    complete_both_sides = sum(
        item["feature"]["home_team"]["weighted_strength_of_schedule"] is not None
        and item["feature"]["away_team"]["weighted_strength_of_schedule"] is not None
        for item in features
    )
    status = "BLOCKED" if not features else (
        "PARTIAL" if blocked_targets or complete_both_sides != len(features)
        else "BUILT_NOT_ACTIVATED"
    )
    return {
        "schema_version": 1,
        "report_type": "canonical_strength_of_schedule_build",
        "status": status,
        "generated_at_utc": registry.get("generated_at_utc"),
        "source_id": source_id,
        "identity_namespace": REGISTRY_VERSION,
        "season_scope": {
            "current_season_id": current_season_id,
            "previous_season_id": previous_season_id,
            "older_season_fallback": False,
        },
        "summary": {
            "registry_validation": registry_check,
            "history_input_count": len(history_matches),
            "history_projected_count": len(projected_history),
            "history_excluded_older_season_count": older_history_count,
            "history_excluded_unapproved_or_unmapped_count": history_blocked_rows,
            "history_blocker_counts": dict(sorted(history_blockers.items())),
            "target_fixture_count": len(target_fixtures),
            "target_blocked_count": len(blocked_targets),
            "feature_count": len(features),
            "complete_both_sides_sos_count": complete_both_sides,
            "incomplete_feature_count": len(features) - complete_both_sides,
            "approved_source_link_count": sum(1 for link in links.values() if link.get("link_status") == "approved"),
            "confirmed_membership_count": sum(1 for row in memberships.values() if row.get("membership_status") == "confirmed"),
        },
        "features": features,
        "blocked_targets": blocked_targets,
        "guardrails": {
            "offline_only": True,
            "provider_requests_attempted": 0,
            "identity_decisions_made": 0,
            "identity_registry_modified": False,
            "schema_v6_modified": False,
            "production_writes_performed": 0,
            "model_weights_changed": False,
            "training_performed": False,
            "predictions_emitted": False,
            "prediction_ledger_written": False,
            "feature_activation_performed": False,
            "missing_values_imputed": False,
        },
        "decision_note": (
            "A feature is emitted only when both target teams have an approved exact-scope "
            "source link, evidence-reviewed canonical identity, and confirmed competition-season "
            "membership. Incomplete ten-match evidence remains null. Built features are audit "
            "artifacts only and are not activated for training or prediction."
        ),
    }
