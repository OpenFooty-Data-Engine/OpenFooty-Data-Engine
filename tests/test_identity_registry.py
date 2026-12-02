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


def test_2026_11_30_official_profile_review_snapshot_validates():
    snapshot_path = (
        ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
        / "identity_registry.v1.snapshot.json"
    )
    payload = json.loads(snapshot_path.read_text(encoding="utf-8"))
    Draft202012Validator(SCHEMA, format_checker=FormatChecker()).validate(payload)
    result = validate_identity_registry_snapshot(payload)
    assert result["valid"] is True
    assert len(payload["canonical_teams"]) == 156
    reviewed = [
        row for row in payload["canonical_teams"]
        if row["identity_status"] == "evidence_reviewed"
    ]
    assert len(reviewed) == 138
    assert len(payload["source_links"]) == 294
    assert sum(row["link_status"] == "approved" for row in payload["source_links"]) == 276
    assert len(payload["alias_evidence"]) == 138
    assert sum(row["decision_status"] == "accepted" for row in payload["alias_evidence"]) == 138
    assert len(payload["team_competition_memberships"]) == 156
    assert all(row["membership_status"] == "confirmed" for row in payload["team_competition_memberships"])
    assert all(row["canonical_club_id"] is None for row in reviewed)
    assert not any(
        row["link_status"] == "approved" and row["source_id"] in {
            "api_ninjas", "bzzoiro", "football_data_org", "highlightly",
            "livescorefootball", "sportmonks", "api_football"
        }
        for row in payload["source_links"]
    )
    decision_path = (
        ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
        / "official_club_profile_decisions.v1.json"
    )
    decisions = json.loads(decision_path.read_text(encoding="utf-8"))
    assert len(decisions["decisions"]) == 138

    bournemouth_id = "bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b"
    bournemouth = next(row for row in payload["canonical_teams"] if row["canonical_team_id"] == bournemouth_id)
    assert bournemouth["canonical_name"] == "AFC Bournemouth"
    assert bournemouth["identity_status"] == "evidence_reviewed"
    assert bournemouth["gender"] == "men"
    assert bournemouth["age_group"] == "senior"
    assert bournemouth["team_scope"] == "first_team"
    assert bournemouth["country_alpha2"] is None
    assert bournemouth["association_scope"] is None
    assert bournemouth["canonical_club_id"] is None
    bournemouth_openfootball = next(
        row for row in payload["source_links"]
        if row["canonical_team_id"] == bournemouth_id and row["source_id"] == "openfootball_football_json"
    )
    assert bournemouth_openfootball["link_status"] == "approved"
    assert any(
        row["canonical_team_id"] == bournemouth_id
        and row["alias"] == "Bournemouth"
        and row["decision_status"] == "accepted"
        for row in payload["alias_evidence"]
    )
    assert decisions["summary"]["provider_api_links_approved"] == 0

    assert decisions["summary"]["candidates_reviewed"] == 138
    assert decisions["summary"]["openfootball_source_links_approved"] == 138
    assert decisions["summary"]["official_profile_source_links_approved"] == 138
    assert decisions["summary"]["official_display_aliases_accepted"] == 138
    assert decisions["summary"]["provider_api_links_approved"] == 0
    new_premier_league_profiles = [
        row for row in decisions["decisions"]
        if row["competition_id"] == "eng-pl"
        and row["canonical_team_id"] != "bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b"
    ]
    assert len(new_premier_league_profiles) == 19
    assert all(row["season_id"] == "eng-pl:2026-27" for row in new_premier_league_profiles)
    assert all(row["identity_status"] == "evidence_reviewed" for row in new_premier_league_profiles)
    assert all(row["legal_entity_name"] is None for row in new_premier_league_profiles)
    assert all(row["association_scope"] is None for row in new_premier_league_profiles)


def test_registry_version_mismatch_is_rejected():
    with pytest.raises(IdentityRegistryError, match="registry_version"):
        validate_identity_registry_snapshot(snapshot(registry_version="openfooty-team-identity-registry-v2"))



def test_bundesliga_official_profile_review_is_sporting_club_only():
    registry = json.loads(
        (
            ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
            / "identity_registry.v1.snapshot.json"
        ).read_text(encoding="utf-8")
    )
    decisions = json.loads(
        (
            ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
            / "official_club_profile_decisions.v1.json"
        ).read_text(encoding="utf-8")
    )
    bundesliga = [
        row for row in decisions["decisions"]
        if row["competition_id"] == "de-bundesliga"
    ]
    assert len(bundesliga) == 18
    assert len({row["canonical_team_id"] for row in bundesliga}) == 18
    assert all(row["season_id"] == "de-bundesliga:2026-27" for row in bundesliga)
    assert all(row["identity_status"] == "evidence_reviewed" for row in bundesliga)
    assert all(row["gender"] == "men" for row in bundesliga)
    assert all(row["age_group"] == "senior" for row in bundesliga)
    assert all(row["team_scope"] == "first_team" for row in bundesliga)
    assert all(row["legal_entity_name"] is None for row in bundesliga)
    assert all(row["association_scope"] is None for row in bundesliga)
    assert all(row["canonical_club_id"] is None for row in bundesliga)
    assert all(row["upstream_lineage_decision"].startswith("not_assessed") for row in bundesliga)
    assert all(row["official_club_website"].startswith("https://") for row in bundesliga)
    profile_links = [
        row for row in registry["source_links"]
        if row["source_id"] == "bundesliga_official_club_profile"
    ]
    assert len(profile_links) == 18
    assert all(row["link_status"] == "approved" for row in profile_links)
    aliases = [
        row for row in registry["alias_evidence"]
        if row["competition_id"] == "de-bundesliga"
    ]
    assert len(aliases) == 18
    assert all(row["decision_status"] == "accepted" for row in aliases)
    assert decisions["summary"]["provider_api_links_approved"] == 0



def test_ligue1_official_profile_review_is_sporting_club_only():
    registry = json.loads(
        (
            ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
            / "identity_registry.v1.snapshot.json"
        ).read_text(encoding="utf-8")
    )
    decisions = json.loads(
        (
            ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
            / "official_club_profile_decisions.v1.json"
        ).read_text(encoding="utf-8")
    )
    ligue1 = [
        row for row in decisions["decisions"]
        if row["competition_id"] == "fr-ligue-1"
    ]
    assert len(ligue1) == 18
    assert len({row["canonical_team_id"] for row in ligue1}) == 18
    assert len({row["source_team_id"] for row in ligue1}) == 18
    assert all(row["season_id"] == "fr-ligue-1:2026-27" for row in ligue1)
    assert all(row["identity_status"] == "evidence_reviewed" for row in ligue1)
    assert all(row["gender"] == "men" for row in ligue1)
    assert all(row["age_group"] == "senior" for row in ligue1)
    assert all(row["team_scope"] == "first_team" for row in ligue1)
    assert all(row["official_club_website"] is None for row in ligue1)
    assert all(row["legal_entity_name"] is None for row in ligue1)
    assert all(row["association_scope"] is None for row in ligue1)
    assert all(row["canonical_club_id"] is None for row in ligue1)
    assert all(row["upstream_lineage_decision"].startswith("not_assessed") for row in ligue1)
    profile_links = [
        row for row in registry["source_links"]
        if row["source_id"] == "ligue1_official_club_profile"
    ]
    assert len(profile_links) == 18
    assert all(row["link_status"] == "approved" for row in profile_links)
    aliases = [
        row for row in registry["alias_evidence"]
        if row["competition_id"] == "fr-ligue-1"
    ]
    assert len(aliases) == 18
    assert all(row["decision_status"] == "accepted" for row in aliases)
    assert decisions["summary"]["provider_api_links_approved"] == 0


def test_laliga_2026_27_official_profile_review_is_sporting_club_only():
    registry = json.loads(
        (
            ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
            / "identity_registry.v1.snapshot.json"
        ).read_text(encoding="utf-8")
    )
    decisions = json.loads(
        (
            ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
            / "official_club_profile_decisions.v1.json"
        ).read_text(encoding="utf-8")
    )
    laliga = [
        row for row in decisions["decisions"]
        if row["competition_id"] == "es-laliga"
    ]
    assert len(laliga) == 20
    reviewed_batch = [
        row for row in laliga
        if row.get("reviewed_at_utc") == "2026-12-01T14:33:20.653Z"
    ]
    assert len(reviewed_batch) == 17
    assert all(row["season_id"] == "es-laliga:2026-27" for row in reviewed_batch)
    assert all(row["identity_status"] == "evidence_reviewed" for row in reviewed_batch)
    assert all(row["gender"] == "men" for row in reviewed_batch)
    assert all(row["age_group"] == "senior" for row in reviewed_batch)
    assert all(row["team_scope"] == "first_team" for row in reviewed_batch)
    assert all(row["legal_entity_name"] is None for row in reviewed_batch)
    assert all(row["association_scope"] is None for row in reviewed_batch)
    assert all(row["canonical_club_id"] is None for row in reviewed_batch)
    assert all(row["upstream_lineage_decision"].startswith("not_assessed") for row in reviewed_batch)

    profile_links = [
        row for row in registry["source_links"]
        if row["source_id"] == "laliga_official_club_profile"
    ]
    assert len(profile_links) == 20
    assert all(row["link_status"] == "approved" for row in profile_links)
    aliases = [
        row for row in registry["alias_evidence"]
        if row["competition_id"] == "es-laliga"
        and row["source_id"] == "laliga_official_club_profile"
    ]
    assert len(aliases) == 20
    assert all(row["decision_status"] == "accepted" for row in aliases)
    assert {
        row["canonical_name"] for row in reviewed_batch
        if any("official_2026_27_squad_page" in ref for ref in row["evidence_refs"])
    } == {"Elche CF", "Málaga CF"}
    assert decisions["summary"]["provider_api_links_approved"] == 0


def test_serie_a_2026_27_official_profile_review_is_sporting_club_only():
    registry = json.loads(
        (
            ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
            / "identity_registry.v1.snapshot.json"
        ).read_text(encoding="utf-8")
    )
    decisions = json.loads(
        (
            ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
            / "official_club_profile_decisions.v1.json"
        ).read_text(encoding="utf-8")
    )
    serie_a = [
        row for row in decisions["decisions"]
        if row["competition_id"] == "it-serie-a"
    ]
    assert len(serie_a) == 20
    reviewed_batch = [
        row for row in serie_a
        if row.get("reviewed_at_utc") == "2026-12-01T14:41:48.813Z"
    ]
    assert len(reviewed_batch) == 17
    assert all(row["season_id"] == "it-serie-a:2026-27" for row in reviewed_batch)
    assert all(row["country_alpha2"] == "IT" for row in reviewed_batch)
    assert all(row["legal_entity_name"] is None for row in reviewed_batch)
    assert all(row["association_scope"] is None for row in reviewed_batch)
    assert all(row["canonical_club_id"] is None for row in reviewed_batch)
    assert all(row["upstream_lineage_decision"].startswith("not_assessed") for row in reviewed_batch)

    profile_links = [
        row for row in registry["source_links"]
        if row["source_id"] == "lega_serie_a_official_club_profile"
    ]
    assert len(profile_links) == 20
    assert all(row["link_status"] == "approved" for row in profile_links)
    aliases = [
        row for row in registry["alias_evidence"]
        if row["competition_id"] == "it-serie-a"
        and row["source_id"] == "lega_serie_a_official_club_profile"
    ]
    assert len(aliases) == 20
    assert all(row["decision_status"] == "accepted" for row in aliases)
    failed_website_destinations = {
        row["canonical_name"] for row in reviewed_batch
        if any("LINK_PUBLISHED_BY_OFFICIAL_LEAGUE_PROFILE_DESTINATION_FETCH_FAILED" in ref
               for ref in row["evidence_refs"])
    }
    assert failed_website_destinations == {
        "ACF Fiorentina", "Parma Calcio 1913", "Udinese Calcio"
    }
    assert decisions["summary"]["provider_api_links_approved"] == 0


def test_efl_championship_2026_27_profile_review_is_sporting_club_only():
    registry = json.loads(
        (
            ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
            / "identity_registry.v1.snapshot.json"
        ).read_text(encoding="utf-8")
    )
    decisions = json.loads(
        (
            ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
            / "official_club_profile_decisions.v1.json"
        ).read_text(encoding="utf-8")
    )
    championship = [
        row for row in decisions["decisions"]
        if row["competition_id"] == "eng-championship"
    ]
    assert len(championship) == 23
    assert all(row["season_id"] == "eng-championship:2026-27" for row in championship)
    assert all(row["gender"] == "men" for row in championship)
    assert all(row["age_group"] == "senior" for row in championship)
    assert all(row["team_scope"] == "first_team" for row in championship)
    assert all(row["country_alpha2"] is None for row in championship)
    assert all(row["association_scope"] is None for row in championship)
    assert all(row["canonical_club_id"] is None for row in championship)
    assert all(row["legal_entity_name"] is None for row in championship)
    assert all(row["upstream_lineage_decision"].startswith("not_assessed") for row in championship)
    efl_profile_links = [
        row for row in registry["source_links"]
        if row["source_id"] == "efl_official_club_profile"
    ]
    assert len(efl_profile_links) == 9
    assert all(row["link_status"] == "approved" for row in efl_profile_links)
    club_profile_links = [
        row for row in registry["source_links"]
        if row["source_id"] == "official_club_website_profile"
    ]
    assert len(club_profile_links) == 14
    assert all(row["link_status"] == "approved" for row in club_profile_links)
    pending_queue = json.loads(
        (
            ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
            / "team_identity_review_queue.v1.json"
        ).read_text(encoding="utf-8")
    )
    assert [row["canonical_team_name"] for row in pending_queue["records"] if row["source_competition_id"] == "eng-championship"] == ["Bristol City FC"]
    assert decisions["summary"]["provider_api_links_approved"] == 0


def test_eredivisie_2026_27_profiles_preserve_official_display_variants():
    registry = json.loads(
        (
            ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
            / "identity_registry.v1.snapshot.json"
        ).read_text(encoding="utf-8")
    )
    decisions = json.loads(
        (
            ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
            / "official_club_profile_decisions.v1.json"
        ).read_text(encoding="utf-8")
    )
    eredivisie = [
        row for row in decisions["decisions"]
        if row["competition_id"] == "nl-eredivisie"
    ]
    assert len(eredivisie) == 18
    assert all(row["source_id"] == "eredivisie_official_club_profile" for row in eredivisie)
    assert all(row["official_membership_name_match_basis"] in {"exact", "explicit_variant"} for row in eredivisie)
    assert all(row["gender"] == "men" for row in eredivisie)
    assert all(row["age_group"] == "senior" for row in eredivisie)
    assert all(row["team_scope"] == "first_team" for row in eredivisie)
    assert all(row["country_alpha2"] is None for row in eredivisie)
    assert all(row["association_scope"] is None for row in eredivisie)
    assert all(row["canonical_club_id"] is None for row in eredivisie)
    assert all(row["legal_entity_name"] is None for row in eredivisie)
    assert all(row["upstream_lineage_decision"].startswith("not_assessed") for row in eredivisie)
    source_links = [
        row for row in registry["source_links"]
        if row["source_id"] == "eredivisie_official_club_profile"
    ]
    assert len(source_links) == 18
    assert all(row["link_status"] == "approved" for row in source_links)
    aliases = {
        row["canonical_name"]: row["display_name"]
        for row in eredivisie
        if row["official_membership_name_match_basis"] == "explicit_variant"
    }
    assert aliases == {
        "AFC Ajax": "Ajax",
        "SBV Excelsior": "Excelsior Rotterdam",
        "FC Twente '65": "FC Twente",
        "Feyenoord Rotterdam": "Feyenoord",
        "NEC": "N.E.C. Nijmegen",
        "SC Cambuur-Leeuwarden": "SC Cambuur",
        "SC Heerenveen": "sc Heerenveen",
        "Telstar 1963": "Telstar",
        "Willem II Tilburg": "Willem II",
    }
    assert decisions["summary"]["provider_api_links_approved"] == 0
