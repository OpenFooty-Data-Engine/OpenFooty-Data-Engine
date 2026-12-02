"""Validation helpers for the additive provider-neutral identity registry v1.

The registry is intentionally separate from schema-v6 CSV datasets. JSON Schema
validates each record's shape; this module validates cross-record references,
uniqueness, and review-state invariants without performing any writes.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any
from uuid import UUID


IDENTITY_REGISTRY_VERSION = "openfooty-team-identity-registry-v1"
COLLECTIONS = (
    "canonical_teams",
    "source_links",
    "alias_evidence",
    "team_competition_memberships",
    "identity_events",
)


class IdentityRegistryError(ValueError):
    """Raised when an identity registry snapshot is structurally inconsistent."""


def _fail(collection: str, index: int | None, message: str) -> None:
    location = collection if index is None else f"{collection}[{index}]"
    raise IdentityRegistryError(f"{location}: {message}")


def _records(snapshot: Mapping[str, Any], collection: str) -> list[Mapping[str, Any]]:
    value = snapshot.get(collection)
    if not isinstance(value, list):
        _fail(collection, None, "must be an array")
    rows: list[Mapping[str, Any]] = []
    for index, row in enumerate(value):
        if not isinstance(row, Mapping):
            _fail(collection, index, "must be an object")
        rows.append(row)
    return rows


def _required(row: Mapping[str, Any], collection: str, index: int, *fields: str) -> None:
    for field in fields:
        if field not in row:
            _fail(collection, index, f"missing required field {field!r}")


def _text(value: Any, collection: str, index: int, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        _fail(collection, index, f"{field} must be a non-empty string")
    return value.strip()


def _nullable_text(value: Any, collection: str, index: int, field: str) -> str | None:
    if value is None:
        return None
    return _text(value, collection, index, field)


def _uuid(value: Any, collection: str, index: int, field: str) -> str:
    text = _text(value, collection, index, field)
    try:
        parsed = str(UUID(text))
    except (ValueError, AttributeError) as error:
        raise IdentityRegistryError(
            f"{collection}[{index}]: {field} must be a canonical UUID"
        ) from error
    if parsed != text:
        _fail(collection, index, f"{field} must use lowercase canonical UUID form")
    return text


def _timestamp(value: Any, collection: str, index: int, field: str) -> str:
    text = _text(value, collection, index, field)
    if not text.endswith("Z"):
        _fail(collection, index, f"{field} must be UTC and end in Z")
    try:
        datetime.fromisoformat(text[:-1] + "+00:00")
    except ValueError as error:
        raise IdentityRegistryError(
            f"{collection}[{index}]: {field} must be an ISO-8601 UTC timestamp"
        ) from error
    return text


def _evidence(value: Any, collection: str, index: int, *, required: bool = False) -> list[str]:
    if not isinstance(value, list):
        _fail(collection, index, "evidence_refs must be an array")
    refs = [_text(item, collection, index, "evidence_refs[]") for item in value]
    if len(refs) != len(set(refs)):
        _fail(collection, index, "evidence_refs must not contain duplicates")
    if required and not refs:
        _fail(collection, index, "reviewed decision requires evidence_refs")
    return refs


def _review_decision(
    row: Mapping[str, Any],
    collection: str,
    index: int,
    *,
    evidence_required: bool = True,
) -> None:
    _text(row.get("reviewer_id"), collection, index, "reviewer_id")
    _timestamp(row.get("decided_at_utc"), collection, index, "decided_at_utc")
    _evidence(
        row.get("evidence_refs"),
        collection,
        index,
        required=evidence_required,
    )


def _candidate_unreviewed(row: Mapping[str, Any], collection: str, index: int) -> None:
    if row.get("reviewer_id") is not None or row.get("decided_at_utc") is not None:
        _fail(collection, index, "candidate records cannot carry reviewer or decision timestamp")


def _unique(values: list[str], collection: str, label: str) -> None:
    if len(values) != len(set(values)):
        _fail(collection, None, f"duplicate {label}")


def validate_identity_registry_snapshot(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    """Validate v1 identity relationships and review invariants without writing.

    Apply contracts/identity-registry.v1.schema.json for full JSON-Schema shape
    validation as well. This function adds cross-record checks that JSON Schema
    cannot express, including foreign keys and scoped source-key uniqueness.
    """
    if not isinstance(snapshot, Mapping):
        raise IdentityRegistryError("snapshot must be an object")
    if snapshot.get("registry_version") != IDENTITY_REGISTRY_VERSION:
        raise IdentityRegistryError(
            f"registry_version must be {IDENTITY_REGISTRY_VERSION!r}"
        )
    _timestamp(snapshot.get("generated_at_utc"), "snapshot", 0, "generated_at_utc")

    teams = _records(snapshot, "canonical_teams")
    links = _records(snapshot, "source_links")
    aliases = _records(snapshot, "alias_evidence")
    memberships = _records(snapshot, "team_competition_memberships")
    events = _records(snapshot, "identity_events")

    team_ids: list[str] = []
    for index, row in enumerate(teams):
        _required(
            row, "canonical_teams", index,
            "canonical_team_id", "canonical_name", "identity_status",
            "created_at_utc", "created_by", "identity_evidence_refs",
            "reviewed_at_utc", "reviewer_id",
        )
        team_id = _uuid(row["canonical_team_id"], "canonical_teams", index, "canonical_team_id")
        team_ids.append(team_id)
        _text(row["canonical_name"], "canonical_teams", index, "canonical_name")
        _text(row["created_by"], "canonical_teams", index, "created_by")
        _timestamp(row["created_at_utc"], "canonical_teams", index, "created_at_utc")
        _evidence(row["identity_evidence_refs"], "canonical_teams", index, required=True)
        status = _text(row["identity_status"], "canonical_teams", index, "identity_status")
        if status not in {"source_seeded_unreviewed", "evidence_reviewed", "disputed", "retired"}:
            _fail("canonical_teams", index, f"unsupported identity_status {status!r}")
        reviewed_at = row["reviewed_at_utc"]
        reviewer = row["reviewer_id"]
        if status == "source_seeded_unreviewed":
            if reviewed_at is not None or reviewer is not None:
                _fail(
                    "canonical_teams", index,
                    "source_seeded_unreviewed records cannot carry reviewer or reviewed_at",
                )
        elif reviewed_at is None or reviewer is None:
            _fail(
                "canonical_teams", index,
                "reviewed, disputed, or retired records require reviewer and reviewed_at",
            )
        else:
            _timestamp(reviewed_at, "canonical_teams", index, "reviewed_at_utc")
            _text(reviewer, "canonical_teams", index, "reviewer_id")
    _unique(team_ids, "canonical_teams", "canonical_team_id")
    team_id_set = set(team_ids)

    link_ids: list[str] = []
    source_keys: list[tuple[str, str, str, str]] = []
    for index, row in enumerate(links):
        _required(
            row, "source_links", index,
            "link_id", "source_id", "source_team_id", "source_competition_id",
            "source_season_id", "canonical_team_id", "observed_team_name",
            "link_status", "decision_basis", "evidence_refs", "created_at_utc",
            "created_by", "reviewer_id", "decided_at_utc",
        )
        link_ids.append(_uuid(row["link_id"], "source_links", index, "link_id"))
        source_id = _text(row["source_id"], "source_links", index, "source_id")
        source_team_id = _text(row["source_team_id"], "source_links", index, "source_team_id")
        competition_id = _nullable_text(
            row["source_competition_id"], "source_links", index, "source_competition_id"
        ) or ""
        season_id = _nullable_text(
            row["source_season_id"], "source_links", index, "source_season_id"
        ) or ""
        source_keys.append((source_id, source_team_id, competition_id, season_id))
        canonical_id = _uuid(
            row["canonical_team_id"], "source_links", index, "canonical_team_id"
        )
        if canonical_id not in team_id_set:
            _fail("source_links", index, "canonical_team_id does not exist")
        _text(row["observed_team_name"], "source_links", index, "observed_team_name")
        _text(row["decision_basis"], "source_links", index, "decision_basis")
        _text(row["created_by"], "source_links", index, "created_by")
        _timestamp(row["created_at_utc"], "source_links", index, "created_at_utc")
        _evidence(row["evidence_refs"], "source_links", index)
        status = _text(row["link_status"], "source_links", index, "link_status")
        if status not in {"candidate", "approved", "rejected", "superseded"}:
            _fail("source_links", index, f"unsupported link_status {status!r}")
        if status == "candidate":
            _candidate_unreviewed(row, "source_links", index)
            if row.get("reviewer_ids") is not None:
                _fail("source_links", index, "candidate records cannot carry reviewer_ids")
        else:
            _review_decision(row, "source_links", index)
            reviewer_ids = row.get("reviewer_ids")
            if source_id == "11footy" and status == "approved":
                if (
                    not isinstance(reviewer_ids, list)
                    or len(reviewer_ids) < 2
                    or any(not isinstance(value, str) or not value.strip() for value in reviewer_ids)
                    or len({value.strip() for value in reviewer_ids}) != len(reviewer_ids)
                ):
                    _fail(
                        "source_links", index,
                        "approved 11footy source links require two distinct reviewer_ids",
                    )
                if row.get("reviewer_id") not in {value.strip() for value in reviewer_ids}:
                    _fail(
                        "source_links", index,
                        "reviewer_id must be one of the approved 11footy reviewer_ids",
                    )
            elif reviewer_ids is not None:
                _fail(
                    "source_links", index,
                    "reviewer_ids are reserved for approved 11footy source links",
                )
    _unique(link_ids, "source_links", "link_id")
    if len(source_keys) != len(set(source_keys)):
        _fail("source_links", None, "duplicate scoped source identity key")
    
    alias_ids: list[str] = []
    for index, row in enumerate(aliases):
        _required(
            row, "alias_evidence", index,
            "alias_id", "canonical_team_id", "source_id", "source_team_id",
            "alias", "relationship_type", "decision_status", "upstream_lineage_status",
            "evidence_refs", "created_at_utc", "created_by", "reviewer_id", "decided_at_utc",
        )
        alias_ids.append(_uuid(row["alias_id"], "alias_evidence", index, "alias_id"))
        canonical_value = row["canonical_team_id"]
        if canonical_value is not None:
            canonical_id = _uuid(canonical_value, "alias_evidence", index, "canonical_team_id")
            if canonical_id not in team_id_set:
                _fail("alias_evidence", index, "canonical_team_id does not exist")
        _text(row["source_id"], "alias_evidence", index, "source_id")
        _text(row["source_team_id"], "alias_evidence", index, "source_team_id")
        _text(row["alias"], "alias_evidence", index, "alias")
        _text(row["created_by"], "alias_evidence", index, "created_by")
        _timestamp(row["created_at_utc"], "alias_evidence", index, "created_at_utc")
        _evidence(row["evidence_refs"], "alias_evidence", index)
        status = _text(row["decision_status"], "alias_evidence", index, "decision_status")
        if status not in {"candidate", "accepted", "rejected", "disputed"}:
            _fail("alias_evidence", index, f"unsupported decision_status {status!r}")
        if status == "accepted" and canonical_value is None:
            _fail("alias_evidence", index, "accepted alias requires canonical_team_id")
        if status == "candidate":
            _candidate_unreviewed(row, "alias_evidence", index)
        else:
            _review_decision(row, "alias_evidence", index)
    _unique(alias_ids, "alias_evidence", "alias_id")

    membership_ids: list[str] = []
    membership_keys: list[tuple[str, str, str]] = []
    for index, row in enumerate(memberships):
        _required(
            row, "team_competition_memberships", index,
            "membership_id", "canonical_team_id", "competition_id", "season_id",
            "membership_status", "source_id", "evidence_refs", "created_at_utc",
            "created_by", "reviewer_id", "decided_at_utc",
        )
        membership_ids.append(
            _uuid(row["membership_id"], "team_competition_memberships", index, "membership_id")
        )
        canonical_id = _uuid(
            row["canonical_team_id"], "team_competition_memberships", index, "canonical_team_id"
        )
        if canonical_id not in team_id_set:
            _fail("team_competition_memberships", index, "canonical_team_id does not exist")
        competition_id = _text(
            row["competition_id"], "team_competition_memberships", index, "competition_id"
        )
        season_id = _text(row["season_id"], "team_competition_memberships", index, "season_id")
        membership_keys.append((canonical_id, competition_id, season_id))
        _text(row["source_id"], "team_competition_memberships", index, "source_id")
        _text(row["created_by"], "team_competition_memberships", index, "created_by")
        _timestamp(row["created_at_utc"], "team_competition_memberships", index, "created_at_utc")
        _evidence(row["evidence_refs"], "team_competition_memberships", index)
        status = _text(
            row["membership_status"], "team_competition_memberships", index, "membership_status"
        )
        if status not in {"candidate", "confirmed", "rejected", "disputed", "withdrawn"}:
            _fail("team_competition_memberships", index, f"unsupported membership_status {status!r}")
        if status == "candidate":
            _candidate_unreviewed(row, "team_competition_memberships", index)
        else:
            _review_decision(row, "team_competition_memberships", index)
    _unique(membership_ids, "team_competition_memberships", "membership_id")
    if len(membership_keys) != len(set(membership_keys)):
        _fail("team_competition_memberships", None, "duplicate team/competition/season membership")

    entity_ids = {
        "team": team_id_set,
        "source_link": set(link_ids),
        "alias": set(alias_ids),
        "membership": set(membership_ids),
    }
    event_ids: list[str] = []
    for index, row in enumerate(events):
        _required(
            row, "identity_events", index,
            "event_id", "entity_type", "entity_id", "event_type",
            "occurred_at_utc", "actor_id", "reason", "evidence_refs",
        )
        event_ids.append(_uuid(row["event_id"], "identity_events", index, "event_id"))
        entity_type = _text(row["entity_type"], "identity_events", index, "entity_type")
        if entity_type not in entity_ids:
            _fail("identity_events", index, f"unsupported entity_type {entity_type!r}")
        entity_id = _uuid(row["entity_id"], "identity_events", index, "entity_id")
        if entity_id not in entity_ids[entity_type]:
            _fail("identity_events", index, "entity_id does not exist in its declared collection")
        _text(row["event_type"], "identity_events", index, "event_type")
        _timestamp(row["occurred_at_utc"], "identity_events", index, "occurred_at_utc")
        _text(row["actor_id"], "identity_events", index, "actor_id")
        _text(row["reason"], "identity_events", index, "reason")
        _evidence(row["evidence_refs"], "identity_events", index)
    _unique(event_ids, "identity_events", "event_id")

    return {
        "valid": True,
        "registry_version": IDENTITY_REGISTRY_VERSION,
        "canonical_team_count": len(teams),
        "source_link_count": len(links),
        "alias_evidence_count": len(aliases),
        "membership_count": len(memberships),
        "identity_event_count": len(events),
        "writes_performed": 0,
    }
