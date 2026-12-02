"""Offline ADP-04/05/06 governance primitives for OpenFooty.

All functions are pure: they validate or return new snapshots and never write
registries, call providers, promote fixtures, or mutate prediction state.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import date, datetime
from uuid import UUID
from typing import Any, Mapping

GOVERNANCE_VERSION = "openfooty-adapter-governance-v1"
PROJECT_OWNER_ID = "github:jacksonader003-ship-it"
SCOPE_VERSION = "openfooty-competition-season-crosswalk-v1"
UNMATCHED_REPORT_VERSION = "openfooty-unmatched-candidate-report-v1"


class GovernanceError(ValueError):
    """An identity, scope, or unmatched-report record violates policy."""


def _text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise GovernanceError(f"{field} must be a non-empty string")
    return value.strip()


def _utc(value: Any, field: str) -> str:
    text = _text(value, field)
    if not text.endswith("Z"):
        raise GovernanceError(f"{field} must be a UTC timestamp ending in Z")
    try:
        datetime.fromisoformat(text[:-1] + "+00:00")
    except ValueError as exc:
        raise GovernanceError(f"{field} must be a valid ISO-8601 timestamp") from exc
    return text


def _uuid(value: Any, field: str) -> str:
    text = _text(value, field)
    try:
        parsed = str(UUID(text))
    except (ValueError, AttributeError) as exc:
        raise GovernanceError(f"{field} must be a canonical UUID") from exc
    if parsed != text:
        raise GovernanceError(f"{field} must use lowercase canonical UUID form")
    return text


def _sha256(value: Any, field: str) -> str:
    digest = _text(value, field)
    if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        raise GovernanceError(f"{field} must be a lowercase SHA-256 digest")
    return digest


def _refs(value: Any, field: str) -> list[str]:
    if not isinstance(value, list) or not value:
        raise GovernanceError(f"{field} must be a non-empty evidence-reference array")
    refs = [_text(item, field + "[]") for item in value]
    if len(refs) != len(set(refs)):
        raise GovernanceError(f"{field} must not contain duplicates")
    return refs


def _canonical_json(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def validate_identity_decision_ledger(ledger: Mapping[str, Any]) -> dict[str, Any]:
    """Validate append-only proposal/review events under single project-owner approval."""
    if ledger.get("registry_version") != GOVERNANCE_VERSION:
        raise GovernanceError("unsupported identity decision ledger version")
    events = ledger.get("events")
    if not isinstance(events, list):
        raise GovernanceError("events must be an array")
    proposals: dict[str, Mapping[str, Any]] = {}
    reviews: dict[str, Mapping[str, Any]] = {}
    for index, event in enumerate(events):
        context = f"events[{index}]"
        if not isinstance(event, Mapping):
            raise GovernanceError(f"{context} must be an object")
        event_id = _text(event.get("event_id"), context + ".event_id")
        _utc(event.get("occurred_at_utc"), context + ".occurred_at_utc")
        event_type = event.get("event_type")
        decision_id = _text(event.get("decision_id"), context + ".decision_id")
        if event_type == "proposal":
            if decision_id in proposals:
                raise GovernanceError(f"duplicate proposal for {decision_id}")
            entity_type = event.get("entity_type")
            if entity_type not in {"team", "fixture"}:
                raise GovernanceError(f"{context}.entity_type must be team or fixture")
            proposer_id = _text(event.get("proposer_id"), context + ".proposer_id")
            if proposer_id != PROJECT_OWNER_ID:
                raise GovernanceError("identity proposal must be made by the authenticated project owner")
            _text(event.get("source_namespace"), context + ".source_namespace")
            _text(event.get("source_native_id"), context + ".source_native_id")
            _sha256(event.get("source_record_hash"), context + ".source_record_hash")
            _uuid(event.get("canonical_id"), context + ".canonical_id")
            _text(event.get("competition_id"), context + ".competition_id")
            _text(event.get("season_id"), context + ".season_id")
            _refs(event.get("evidence_refs"), context + ".evidence_refs")
            _text(event.get("rationale"), context + ".rationale")
            if entity_type == "fixture":
                _uuid(event.get("home_canonical_team_id"), context + ".home_canonical_team_id")
                _uuid(event.get("away_canonical_team_id"), context + ".away_canonical_team_id")
                if event["home_canonical_team_id"] == event["away_canonical_team_id"]:
                    raise GovernanceError("fixture home and away canonical teams must differ")
                _refs(event.get("stable_event_evidence_refs"), context + ".stable_event_evidence_refs")
            proposals[decision_id] = event
        elif event_type in {"approval", "rejection"}:
            if decision_id in reviews:
                raise GovernanceError(f"decision {decision_id} has more than one final review")
            reviews[decision_id] = event
            reviewer_id = _text(event.get("reviewer_id"), context + ".reviewer_id")
            if reviewer_id != PROJECT_OWNER_ID:
                raise GovernanceError("identity decision must be reviewed by the authenticated project owner")
            _utc(event.get("reviewed_at_utc"), context + ".reviewed_at_utc")
            _refs(event.get("evidence_refs"), context + ".evidence_refs")
            _text(event.get("rationale"), context + ".rationale")
        elif event_type == "supersession":
            _text(event.get("supersedes_decision_id"), context + ".supersedes_decision_id")
            _text(event.get("replacement_decision_id"), context + ".replacement_decision_id")
        else:
            raise GovernanceError(f"{context}.event_type is unsupported")
        if not event_id:
            raise GovernanceError(f"{context}.event_id is required")
    if len({event["event_id"] for event in events}) != len(events):
        raise GovernanceError("event_id values must be unique")
    for decision_id, review in reviews.items():
        proposal = proposals.get(decision_id)
        if proposal is None:
            raise GovernanceError(f"review references missing proposal {decision_id}")
        if (
            proposal.get("proposer_id") != PROJECT_OWNER_ID
            or review.get("reviewer_id") != PROJECT_OWNER_ID
        ):
            raise GovernanceError(
                "identity decision must use the authenticated project owner for proposal and review"
            )
    for event in events:
        if event["event_type"] == "supersession":
            old_id = event["supersedes_decision_id"]
            new_id = event["replacement_decision_id"]
            if old_id not in proposals or new_id not in proposals or old_id == new_id:
                raise GovernanceError("supersession must reference two distinct existing proposals")
    approved_proposals = [
        proposals[key] for key, review in reviews.items()
        if review.get("event_type") == "approval"
    ]
    approved_team_ids = {
        row["canonical_id"] for key, row in proposals.items()
        if row.get("entity_type") == "team"
        and reviews.get(key, {}).get("event_type") == "approval"
    }
    for proposal in proposals.values():
        if proposal.get("entity_type") == "fixture":
            if proposal["home_canonical_team_id"] not in approved_team_ids:
                raise GovernanceError("fixture identity requires an independently approved home team identity")
            if proposal["away_canonical_team_id"] not in approved_team_ids:
                raise GovernanceError("fixture identity requires an independently approved away team identity")
    approved_source_keys: set[tuple[str, str, str, str, str]] = set()
    for proposal in approved_proposals:
        key = (
            proposal["entity_type"], proposal["source_namespace"],
            proposal["source_native_id"], proposal["competition_id"],
            proposal["season_id"],
        )
        if key in approved_source_keys:
            raise GovernanceError("source identity has multiple approved canonical mappings")
        approved_source_keys.add(key)
    approved = len(approved_proposals)
    return {
        "valid": True,
        "event_count": len(events),
        "proposal_count": len(proposals),
        "approved_count": approved,
        "pending_count": len(proposals) - len(reviews),
        "writes_performed": 0,
    }


def append_identity_proposal(
    ledger: Mapping[str, Any], proposal: Mapping[str, Any], *, event_id: str,
    decision_id: str, proposer_id: str, occurred_at_utc: str,
) -> dict[str, Any]:
    """Return a new ledger with a proposal event; the input ledger is untouched."""
    validate_identity_decision_ledger(ledger)
    event = {
        **dict(proposal), "event_id": _text(event_id, "event_id"),
        "decision_id": _text(decision_id, "decision_id"), "event_type": "proposal",
        "proposer_id": _text(proposer_id, "proposer_id"),
        "occurred_at_utc": _utc(occurred_at_utc, "occurred_at_utc"),
    }
    result = {**dict(ledger), "events": [*ledger["events"], event]}
    validate_identity_decision_ledger(result)
    return result


def append_identity_review(
    ledger: Mapping[str, Any], *, event_id: str, decision_id: str,
    reviewer_id: str, reviewed_at_utc: str, outcome: str,
    evidence_refs: list[str], rationale: str,
) -> dict[str, Any]:
    """Append one final approval/rejection event; never edits a proposal."""
    validate_identity_decision_ledger(ledger)
    if outcome not in {"approve", "reject"}:
        raise GovernanceError("outcome must be approve or reject")
    proposals = {
        row["decision_id"]: row for row in ledger["events"]
        if row.get("event_type") == "proposal"
    }
    if decision_id not in proposals:
        raise GovernanceError("review references an unknown proposal")
    if any(row.get("decision_id") == decision_id and row.get("event_type") in {"approval", "rejection"}
           for row in ledger["events"]):
        raise GovernanceError("proposal already has a final review")
    if _text(reviewer_id, "reviewer_id") != PROJECT_OWNER_ID:
        raise GovernanceError("identity decision must be reviewed by the authenticated project owner")
    event = {
        "event_id": _text(event_id, "event_id"), "decision_id": _text(decision_id, "decision_id"),
        "event_type": "approval" if outcome == "approve" else "rejection",
        "reviewer_id": _text(reviewer_id, "reviewer_id"),
        "reviewed_at_utc": _utc(reviewed_at_utc, "reviewed_at_utc"),
        "evidence_refs": _refs(evidence_refs, "evidence_refs"),
        "rationale": _text(rationale, "rationale"),
        "occurred_at_utc": _utc(reviewed_at_utc, "reviewed_at_utc"),
    }
    result = {**dict(ledger), "events": [*ledger["events"], event]}
    validate_identity_decision_ledger(result)
    return result


def validate_competition_season_crosswalk(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    """Validate exact native-ID crosswalks and project-owner-approved season members."""
    if snapshot.get("registry_version") != SCOPE_VERSION:
        raise GovernanceError("unsupported competition/season crosswalk version")
    _utc(snapshot.get("generated_at_utc"), "generated_at_utc")
    scopes = snapshot.get("competition_season_links")
    teams = snapshot.get("team_links")
    memberships = snapshot.get("season_memberships")
    if not all(isinstance(value, list) for value in (scopes, teams, memberships)):
        raise GovernanceError("competition_season_links, team_links and season_memberships must be arrays")
    scope_keys: set[tuple[str, str, str]] = set()
    for row in scopes:
        key = (_text(row.get("source_namespace"), "source_namespace"),
               _text(row.get("source_competition_id"), "source_competition_id"),
               _text(row.get("source_season_id"), "source_season_id"))
        if key in scope_keys:
            raise GovernanceError("duplicate source competition/season crosswalk key")
        scope_keys.add(key)
        _uuid(row.get("canonical_competition_id"), "canonical_competition_id")
        _uuid(row.get("canonical_season_id"), "canonical_season_id")
        _refs(row.get("evidence_refs"), "competition/season evidence_refs")
        if row.get("status") != "approved":
            raise GovernanceError("only approved competition/season links can be used")
        if (
            _text(row.get("proposer_id"), "proposer_id") != PROJECT_OWNER_ID
            or _text(row.get("approver_id"), "approver_id") != PROJECT_OWNER_ID
        ):
            raise GovernanceError(
                "competition/season decisions require the authenticated project owner"
            )
        _utc(row.get("approved_at_utc"), "approved_at_utc")
    team_keys: set[tuple[str, str, str, str]] = set()
    for row in teams:
        key = (_text(row.get("source_namespace"), "team source_namespace"),
               _text(row.get("source_team_id"), "source_team_id"),
               _text(row.get("competition_id"), "team competition_id"),
               _text(row.get("season_id"), "team season_id"))
        if key in team_keys:
            raise GovernanceError("duplicate exact source team crosswalk key")
        team_keys.add(key)
        _uuid(row.get("canonical_team_id"), "canonical_team_id")
        _refs(row.get("evidence_refs"), "team evidence_refs")
        if row.get("status") != "approved":
            raise GovernanceError("team links require approved owner review")
        if (
            _text(row.get("proposer_id"), "team proposer_id") != PROJECT_OWNER_ID
            or _text(row.get("approver_id"), "team approver_id") != PROJECT_OWNER_ID
        ):
            raise GovernanceError("team links require the authenticated project owner")
        _utc(row.get("approved_at_utc"), "team approved_at_utc")
    membership_keys: set[tuple[str, str, str]] = set()
    for row in memberships:
        key = (_uuid(row.get("canonical_team_id"), "membership canonical_team_id"),
               _uuid(row.get("canonical_competition_id"), "membership canonical_competition_id"),
               _uuid(row.get("canonical_season_id"), "membership canonical_season_id"))
        if key in membership_keys:
            raise GovernanceError("duplicate canonical team/competition/season membership")
        membership_keys.add(key)
        _refs(row.get("evidence_refs"), "membership evidence_refs")
        if row.get("status") != "approved":
            raise GovernanceError("season memberships require approved owner review")
        if (
            _text(row.get("proposer_id"), "membership proposer_id") != PROJECT_OWNER_ID
            or _text(row.get("approver_id"), "membership approver_id") != PROJECT_OWNER_ID
        ):
            raise GovernanceError(
                "season memberships require the authenticated project owner"
            )
        _utc(row.get("approved_at_utc"), "membership approved_at_utc")
    return {
        "valid": True, "scope_count": len(scopes), "team_link_count": len(teams),
        "membership_count": len(memberships), "writes_performed": 0,
    }


def assess_fixture_scope(candidate: Mapping[str, Any], snapshot: Mapping[str, Any]) -> dict[str, Any]:
    """Resolve source IDs to canonical scope only through exact approved crosswalks."""
    validate_competition_season_crosswalk(snapshot)
    namespace = _text(candidate.get("source_namespace"), "source_namespace")
    source_comp = _text(candidate.get("source_competition_id"), "source_competition_id")
    source_season = _text(candidate.get("source_season_id"), "source_season_id")
    scopes = [row for row in snapshot["competition_season_links"]
              if (row["source_namespace"], row["source_competition_id"], row["source_season_id"])
              == (namespace, source_comp, source_season)]
    blockers: list[str] = []
    if len(scopes) != 1:
        blockers.append("competition_season_crosswalk_missing" if not scopes else "competition_season_crosswalk_ambiguous")
        return {"status": "blocked", "blockers": blockers, "canonical_identity": None}
    scope = scopes[0]
    canonical_comp = scope["canonical_competition_id"]
    canonical_season = scope["canonical_season_id"]
    canonical_teams: dict[str, str | None] = {}
    for side in ("home", "away"):
        source_team_id = _text(candidate.get(f"{side}_source_team_id"), f"{side}_source_team_id")
        matches = [row for row in snapshot["team_links"]
                   if row["source_namespace"] == namespace
                   and row["source_team_id"] == source_team_id
                   and row["competition_id"] == canonical_comp
                   and row["season_id"] == canonical_season
                   and row["status"] == "approved"]
        if len(matches) != 1:
            blockers.append(f"{side}_team_crosswalk_missing" if not matches else f"{side}_team_crosswalk_ambiguous")
            canonical_teams[side] = None
        else:
            canonical_teams[side] = matches[0]["canonical_team_id"]
            membership = [row for row in snapshot["season_memberships"]
                          if row["canonical_team_id"] == canonical_teams[side]
                          and row["canonical_competition_id"] == canonical_comp
                          and row["canonical_season_id"] == canonical_season
                          and row["status"] == "approved"]
            if len(membership) != 1:
                blockers.append(f"{side}_season_membership_missing" if not membership else f"{side}_season_membership_ambiguous")
    if canonical_teams["home"] and canonical_teams["home"] == canonical_teams["away"]:
        blockers.append("home_away_canonical_team_collision")
    ready = not blockers
    return {
        "status": "resolved" if ready else "blocked",
        "blockers": blockers,
        "canonical_identity": {
            "competition_id": canonical_comp, "season_id": canonical_season,
            "home_team_id": canonical_teams["home"] if ready else None,
            "away_team_id": canonical_teams["away"] if ready else None,
        } if ready else None,
    }


def _primary_disposition(blockers: list[str]) -> str:
    if any("competition" in code or "season" in code or "scope" in code for code in blockers):
        return "quarantined_scope"
    if any("identity" in code or "team" in code or "fixture" in code for code in blockers):
        return "quarantined_identity"
    if any("schedule" in code or "kickoff" in code or "lifecycle" in code for code in blockers):
        return "quarantined_schedule"
    return "quarantined_other"


def build_unmatched_candidate_report(
    packet: Mapping[str, Any], request: Mapping[str, Any], *,
    generated_at_utc: str, engine_report_ref: str, page_size: int = 100,
    cursor: str | None = None,
    retained_source_artifact: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a request-scoped diagnostic sidecar; unresolved rows never become picker rows."""
    _utc(generated_at_utc, "generated_at_utc")
    request_id = _text(request.get("request_id"), "request_id")
    window = request.get("source_calendar_window")
    scope = request.get("scope")
    if not isinstance(window, Mapping) or not isinstance(scope, Mapping):
        raise GovernanceError("request requires source_calendar_window and scope objects")
    start = date.fromisoformat(_text(window.get("start_date"), "start_date"))
    end = date.fromisoformat(_text(window.get("end_date"), "end_date"))
    if end < start:
        raise GovernanceError("request calendar window end precedes start")
    comp_scope = scope.get("competition_ids", [])
    season_scope = scope.get("season_ids", [])
    if not isinstance(comp_scope, list) or not isinstance(season_scope, list):
        raise GovernanceError("scope competition_ids and season_ids must be arrays")
    if packet.get("contract_version") != "openfooty-fixture-candidate-review-packet-v1":
        raise GovernanceError("unsupported source candidate packet")
    packet_snapshot = packet.get("source_snapshot")
    if not isinstance(packet_snapshot, Mapping):
        raise GovernanceError("source packet snapshot metadata is missing")
    _sha256(packet_snapshot.get("sha256"), "source packet sha256")
    artifact = retained_source_artifact if retained_source_artifact is not None else packet_snapshot
    if not isinstance(artifact, Mapping):
        raise GovernanceError("retained source artifact metadata must be an object")
    artifact_id = _text(str(artifact.get("artifact_id") or ""), "artifact_id")
    artifact_sha = _sha256(artifact.get("sha256"), "retained artifact sha256")
    run_id = _text(str(artifact.get("run_id") or ""), "retained artifact run_id")
    if not isinstance(packet.get("items"), list):
        raise GovernanceError("source packet items must be an array")
    candidates: list[dict[str, Any]] = []
    for item in packet["items"]:
        fixture = item.get("source_fixture", {})
        identity = item.get("source_identity", {})
        try:
            fixture_date = date.fromisoformat(_text(fixture.get("kickoff_date"), "kickoff_date"))
        except (TypeError, ValueError):
            continue
        if fixture_date < start or fixture_date > end:
            continue
        comp_id = str(fixture.get("competition_id") or "")
        season_id = str(fixture.get("season_id") or "")
        if comp_scope and comp_id not in comp_scope:
            continue
        if season_scope and season_id not in season_scope:
            continue
        blockers = sorted(set(str(code) for code in item.get("blockers", [])))
        if not blockers:
            blockers = ["candidate_not_qualified"]
        disposition = _primary_disposition(blockers)
        candidates.append({
            "candidate_key": _text(item.get("review_key"), "review_key"),
            "source_namespace": _text(identity.get("source_id"), "source_id"),
            "source_native_fixture_id": _text(identity.get("source_fixture_id"), "source_fixture_id"),
            "source_competition_id": comp_id or None,
            "source_season_id": season_id or None,
            "home_source_team_id": fixture.get("home_team", {}).get("source_team_id"),
            "away_source_team_id": fixture.get("away_team", {}).get("source_team_id"),
            "source_record_hash": _sha256(identity.get("source_record_hash"), "source_record_hash"),
            "source_evidence_refs": _refs(item.get("evidence_refs"), "source_evidence_refs"),
            "blocker_codes": blockers,
            "primary_disposition": disposition,
            "review_status": str(item.get("identity_review", {}).get("review_status", "pending_manual_review")),
            "display_labels": {
                "home": fixture.get("home_team", {}).get("source_name"),
                "away": fixture.get("away_team", {}).get("source_name"),
            },
        })
    candidates.sort(key=lambda row: row["candidate_key"])
    if page_size < 1 or page_size > 500:
        raise GovernanceError("page_size must be between 1 and 500")
    offset = 0
    if cursor is not None:
        if not isinstance(cursor, str) or not cursor.startswith("offset:"):
            raise GovernanceError("cursor must use the stable offset:N form")
        try:
            offset = int(cursor.split(":", 1)[1])
        except ValueError as exc:
            raise GovernanceError("cursor offset must be an integer") from exc
        if offset < 0 or offset > len(candidates):
            raise GovernanceError("cursor offset is outside the candidate result")
    page = candidates[offset:offset + page_size]
    next_offset = offset + len(page)
    next_cursor = f"offset:{next_offset}" if next_offset < len(candidates) else None
    dispositions = Counter(row["primary_disposition"] for row in candidates)
    reasons = Counter(code for row in candidates for code in row["blocker_codes"])
    report = {
        "contract_version": UNMATCHED_REPORT_VERSION,
        "request_id": request_id,
        "generated_at_utc": generated_at_utc,
        "source_calendar_window": dict(window),
        "scope": {"competition_ids": sorted(comp_scope), "season_ids": sorted(season_scope)},
        "engine_report_ref": _text(engine_report_ref, "engine_report_ref"),
        "engine_report_version": GOVERNANCE_VERSION,
        "retained_source_artifact": {
            "artifact_id": artifact_id, "run_id": run_id, "sha256": artifact_sha,
        },
        "summary": {
            "total_unmatched": len(candidates),
            "counts_by_disposition": dict(sorted(dispositions.items())),
            "counts_by_blocker": dict(sorted(reasons.items())),
        },
        "pagination": {
            "page_size": page_size, "offset": offset, "returned_count": len(page),
            "total_count": len(candidates), "next_cursor": next_cursor,
            "complete": next_cursor is None,
        },
        "candidates": page,
    }
    report["payload_sha256"] = hashlib.sha256(_canonical_json(report)).hexdigest()
    return report
