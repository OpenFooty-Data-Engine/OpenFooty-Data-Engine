from __future__ import annotations

import json
from pathlib import Path
from uuid import UUID

import pytest
from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError

from openfooty.identity_registry import (
    IDENTITY_REGISTRY_VERSION,
    IdentityRegistryError,
    validate_identity_registry_snapshot,
)


ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads(
    (ROOT / "contracts" / "identity-registry.v1.schema.json").read_text(encoding="utf-8")
)
TEAM_ID = "10000000-0000-4000-8000-000000000001"
LINK_ID = "20000000-0000-4000-8000-000000000001"
ALIAS_ID = "30000000-0000-4000-8000-000000000001"
MEMBERSHIP_ID = "40000000-0000-4000-8000-000000000001"
EVENT_ID = "50000000-0000-4000-8000-000000000001"
NOW = "2026-11-29T10:00:00Z"


def team(**changes):
    row = {
        "canonical_team_id": TEAM_ID,
        "canonical_name": "North City FC",
        "country_alpha2": "GB",
        "association_scope": "England",
        "gender": "unknown",
        "age_group": "senior",
        "team_scope": "first_team",
        "canonical_club_id": None,
        "identity_status": "source_seeded_unreviewed",
        "created_at_utc": NOW,
        "created_by": "offline-seed-v1",
        "identity_evidence_refs": ["snapshot:openfootball:team-row-1"],
        "reviewed_at_utc": None,
        "reviewer_id": None,
    }
    return {**row, **changes}


def source_link(**changes):
    row = {
        "link_id": LINK_ID,
        "source_id": "openfootball_football_json",
        "source_team_id": "openfootball:team:legacy-001",
        "source_competition_id": "eng-pl",
        "source_season_id": "eng-pl:2026-27",
        "canonical_team_id": TEAM_ID,
        "observed_team_name": "North City FC",
        "link_status": "candidate",
        "decision_basis": "Exact retained source row; no cross-provider equivalence asserted.",
        "evidence_refs": ["snapshot:openfootball:team-row-1"],
        "created_at_utc": NOW,
        "created_by": "offline-seed-v1",
        "reviewer_id": None,
        "decided_at_utc": None,
    }
    return {**row, **changes}


def alias(**changes):
    row = {
        "alias_id": ALIAS_ID,
        "canonical_team_id": None,
        "source_id": "api_ninjas",
        "source_team_id": "77",
        "alias": "North City",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "relationship_type": "spelling_variant",
        "decision_status": "candidate",
        "upstream_lineage_status": "not_assessed",
        "evidence_refs": ["api-observation:77"],
        "created_at_utc": NOW,
        "created_by": "review-queue",
        "reviewer_id": None,
        "decided_at_utc": None,
    }
    return {**row, **changes}


def membership(**changes):
    row = {
        "membership_id": MEMBERSHIP_ID,
        "canonical_team_id": TEAM_ID,
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "membership_status": "candidate",
        "source_id": "openfootball_football_json",
        "evidence_refs": ["snapshot:openfootball:team-row-1"],
        "created_at_utc": NOW,
        "created_by": "offline-seed-v1",
        "reviewer_id": None,
        "decided_at_utc": None,
    }
    return {**row, **changes}


def snapshot(**changes):
    value = {
        "registry_version": IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": NOW,
        "canonical_teams": [],
        "source_links": [],
        "alias_evidence": [],
        "team_competition_memberships": [],
        "identity_events": [],
    }
    return {**value, **changes}


def test_empty_registry_is_valid_and_read_only():
    result = validate_identity_registry_snapshot(snapshot())
    assert result["valid"] is True
    assert result["writes_performed"] == 0
    assert result["canonical_team_count"] == 0


def test_json_schema_accepts_a_source_seeded_unreviewed_team():
    payload = snapshot(canonical_teams=[team()])
    Draft202012Validator(SCHEMA, format_checker=FormatChecker()).validate(payload)
    result = validate_identity_registry_snapshot(payload)
    assert result["canonical_team_count"] == 1


def test_source_seeded_team_cannot_claim_review_fields():
    payload = snapshot(canonical_teams=[team(reviewer_id="reviewer-1")])
    with pytest.raises(IdentityRegistryError, match="cannot carry reviewer"):
        validate_identity_registry_snapshot(payload)


def test_reviewed_team_requires_reviewer_and_timestamp():
    payload = snapshot(canonical_teams=[team(identity_status="evidence_reviewed")])
    with pytest.raises(IdentityRegistryError, match="require reviewer"):
        validate_identity_registry_snapshot(payload)


def test_approved_source_link_requires_review_and_evidence():
    approved = source_link(
        link_status="approved",
        reviewer_id="reviewer-1",
        decided_at_utc=NOW,
        evidence_refs=["official:club-profile", "fixture:context-1"],
    )
    payload = snapshot(canonical_teams=[team()], source_links=[approved])
    result = validate_identity_registry_snapshot(payload)
    assert result["source_link_count"] == 1


def test_approved_11footy_source_link_rejects_non_owner_reviewer():
    approved = source_link(
        source_id="11footy",
        link_status="approved",
        reviewer_id="github:someone-else",
        decided_at_utc=NOW,
        evidence_refs=["11footy:source-row:58093", "official:membership:decision"],
    )
    payload = snapshot(canonical_teams=[team()], source_links=[approved])
    with pytest.raises(ValidationError):
        Draft202012Validator(SCHEMA, format_checker=FormatChecker()).validate(payload)
    with pytest.raises(IdentityRegistryError, match="authenticated project owner"):
        validate_identity_registry_snapshot(payload)


def test_approved_11footy_source_link_accepts_single_project_owner():
    approved = source_link(
        source_id="11footy",
        link_status="approved",
        reviewer_id="github:jacksonader003-ship-it",
        reviewer_ids=["github:jacksonader003-ship-it"],
        decided_at_utc=NOW,
        evidence_refs=["11footy:source-row:58093", "official:membership:decision"],
    )
    payload = snapshot(canonical_teams=[team()], source_links=[approved])
    Draft202012Validator(SCHEMA, format_checker=FormatChecker()).validate(payload)
    assert validate_identity_registry_snapshot(payload)["source_link_count"] == 1


def test_approved_11footy_source_link_rejects_whitespace_duplicate_reviewers():
    approved = source_link(
        source_id="11footy",
        link_status="approved",
        reviewer_id="reviewer-one",
        reviewer_ids=["github:jacksonader003-ship-it", " github:jacksonader003-ship-it "],
        decided_at_utc=NOW,
        evidence_refs=["11footy:source-row:58093", "official:membership:decision"],
    )
    payload = snapshot(canonical_teams=[team()], source_links=[approved])
    with pytest.raises(IdentityRegistryError, match="authenticated project owner"):
        validate_identity_registry_snapshot(payload)


def test_candidate_11footy_source_link_cannot_carry_reviewer_ids():
    candidate = source_link(source_id="11footy", reviewer_ids=["github:jacksonader003-ship-it"])
    payload = snapshot(canonical_teams=[team()], source_links=[candidate])
    with pytest.raises(IdentityRegistryError, match="candidate records cannot carry reviewer_ids"):
        validate_identity_registry_snapshot(payload)


def test_other_provider_approved_source_link_keeps_existing_single_reviewer_contract():
    approved = source_link(
        source_id="openfootball_football_json",
        link_status="approved",
        reviewer_id="reviewer-one",
        decided_at_utc=NOW,
        evidence_refs=["official:club-profile"],
    )
    payload = snapshot(canonical_teams=[team()], source_links=[approved])
    Draft202012Validator(SCHEMA, format_checker=FormatChecker()).validate(payload)
    assert validate_identity_registry_snapshot(payload)["source_link_count"] == 1


def test_duplicate_scoped_source_key_is_rejected_even_if_target_is_same():
    second = source_link(link_id="20000000-0000-4000-8000-000000000002")
    payload = snapshot(canonical_teams=[team()], source_links=[source_link(), second])
    with pytest.raises(IdentityRegistryError, match="duplicate scoped source identity key"):
        validate_identity_registry_snapshot(payload)


def test_provider_id_reuse_can_be_scoped_to_distinct_competitions_and_seasons():
    first = source_link()
    second = source_link(
        link_id="20000000-0000-4000-8000-000000000002",
        source_competition_id="eng-championship",
        source_season_id="eng-championship:2026-27",
    )
    payload = snapshot(canonical_teams=[team()], source_links=[first, second])
    assert validate_identity_registry_snapshot(payload)["source_link_count"] == 2


def test_source_link_to_unknown_canonical_team_fails_closed():
    link = source_link(canonical_team_id="10000000-0000-4000-8000-000000000099")
    with pytest.raises(IdentityRegistryError, match="canonical_team_id does not exist"):
        validate_identity_registry_snapshot(snapshot(source_links=[link]))


def test_accepted_alias_requires_canonical_target_and_review():
    accepted = alias(
        canonical_team_id=TEAM_ID,
        decision_status="accepted",
        reviewer_id="reviewer-1",
        decided_at_utc=NOW,
        evidence_refs=["official:club-profile"],
        upstream_lineage_status="unknown",
    )
    payload = snapshot(canonical_teams=[team()], alias_evidence=[accepted])
    assert validate_identity_registry_snapshot(payload)["alias_evidence_count"] == 1


def test_candidate_alias_is_not_promoted_by_name_match():
    payload = snapshot(canonical_teams=[team()], alias_evidence=[alias()])
    result = validate_identity_registry_snapshot(payload)
    assert result["alias_evidence_count"] == 1
    assert payload["alias_evidence"][0]["decision_status"] == "candidate"
    assert payload["alias_evidence"][0]["canonical_team_id"] is None


def test_confirmed_membership_requires_review_and_canonical_team():
    confirmed = membership(
        membership_status="confirmed",
        reviewer_id="reviewer-1",
        decided_at_utc=NOW,
        evidence_refs=["league:official-roster"],
    )
    payload = snapshot(canonical_teams=[team()], team_competition_memberships=[confirmed])
    assert validate_identity_registry_snapshot(payload)["membership_count"] == 1


def test_membership_is_unique_by_team_competition_and_season():
    second = membership(membership_id="40000000-0000-4000-8000-000000000002")
    payload = snapshot(canonical_teams=[team()], team_competition_memberships=[membership(), second])
    with pytest.raises(IdentityRegistryError, match="duplicate team/competition/season"):
        validate_identity_registry_snapshot(payload)


def test_identity_event_must_reference_existing_entity_in_declared_namespace():
    event = {
        "event_id": EVENT_ID,
        "entity_type": "team",
        "entity_id": TEAM_ID,
        "event_type": "created",
        "occurred_at_utc": NOW,
        "actor_id": "offline-seed-v1",
        "reason": "Created from retained OpenFootball source row.",
        "evidence_refs": ["snapshot:openfootball:team-row-1"],
        "previous_status": None,
        "new_status": "source_seeded_unreviewed",
    }
    payload = snapshot(canonical_teams=[team()], identity_events=[event])
    assert validate_identity_registry_snapshot(payload)["identity_event_count"] == 1
    event["entity_id"] = str(UUID("60000000-0000-4000-8000-000000000001"))
    with pytest.raises(IdentityRegistryError, match="entity_id does not exist"):
        validate_identity_registry_snapshot(payload)


def test_non_utc_timestamps_are_rejected():
    with pytest.raises(IdentityRegistryError, match="must be UTC"):
        validate_identity_registry_snapshot(snapshot(generated_at_utc="2026-11-29T13:00:00+03:00"))


def test_registry_version_mismatch_is_rejected():
    with pytest.raises(IdentityRegistryError, match="registry_version"):
        validate_identity_registry_snapshot(snapshot(registry_version="openfooty-team-identity-registry-v2"))
