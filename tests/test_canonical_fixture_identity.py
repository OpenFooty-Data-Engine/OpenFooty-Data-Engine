from __future__ import annotations

from copy import deepcopy

import pytest
from jsonschema import Draft202012Validator, FormatChecker

from openfooty.canonical_fixture_identity import (
    FIXTURE_IDENTITY_REGISTRY_VERSION,
    FIXTURE_PROJECTION_VERSION,
    FixtureIdentityError,
    build_canonical_fixture_projection,
    validate_fixture_identity_registry,
)
from openfooty.identity_registry import IDENTITY_REGISTRY_VERSION


NOW = "2026-11-29T16:00:00Z"
HOME = "10000000-0000-4000-8000-000000000001"
AWAY = "10000000-0000-4000-8000-000000000002"
FIXTURE = "20000000-0000-4000-8000-000000000001"


def team(team_id, name):
    return {
        "canonical_team_id": team_id, "canonical_name": name,
        "identity_status": "evidence_reviewed", "created_at_utc": NOW,
        "created_by": "test", "identity_evidence_refs": ["evidence:team"],
        "reviewed_at_utc": NOW, "reviewer_id": "reviewer",
        "country_alpha2": "GB", "association_scope": "England",
        "gender": "unknown", "age_group": "senior", "team_scope": "first_team",
        "canonical_club_id": None,
    }


def link(link_id, source_team_id, canonical_team_id):
    return {
        "link_id": link_id, "source_id": "openfootball_football_json",
        "source_team_id": source_team_id, "source_competition_id": "eng-pl",
        "source_season_id": "eng-pl:2026-27", "canonical_team_id": canonical_team_id,
        "observed_team_name": source_team_id, "link_status": "approved",
        "decision_basis": "reviewed exact source identity",
        "evidence_refs": ["evidence:link"], "created_at_utc": NOW,
        "created_by": "test", "reviewer_id": "reviewer", "decided_at_utc": NOW,
    }


def team_registry(links=None):
    return {
        "registry_version": IDENTITY_REGISTRY_VERSION, "generated_at_utc": NOW,
        "canonical_teams": [team(HOME, "Home FC"), team(AWAY, "Away FC")],
        "source_links": links if links is not None else [
            link("30000000-0000-4000-8000-000000000001", "home", HOME),
            link("30000000-0000-4000-8000-000000000002", "away", AWAY),
        ],
        "alias_evidence": [], "team_competition_memberships": [], "identity_events": [],
    }


def fixture_registry(status="evidence_reviewed", **changes):
    row = {
        "canonical_fixture_id": FIXTURE, "source_id": "openfootball_football_json",
        "source_fixture_id": "legacy-fixture-1", "source_record_hash": "a" * 64,
        "competition_id": "eng-pl", "season_id": "eng-pl:2026-27",
        "home_canonical_team_id": HOME, "away_canonical_team_id": AWAY,
        "identity_status": status, "evidence_refs": ["evidence:fixture"],
        "created_at_utc": NOW, "created_by": "test",
        "reviewer_id": "reviewer", "reviewed_at_utc": NOW,
    }
    return {
        "registry_version": FIXTURE_IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": NOW, "canonical_fixtures": [{**row, **changes}],
    }


def source_fixture(**changes):
    row = {
        "source_id": "openfootball_football_json", "fixture_id": "legacy-fixture-1",
        "record_hash": "a" * 64, "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27", "home_team_id": "home", "away_team_id": "away",
    }
    return {**row, **changes}


def project(fixtures=None, teams=None, registry=None):
    return build_canonical_fixture_projection(
        fixtures if fixtures is not None else [source_fixture()],
        team_registry=teams if teams is not None else team_registry(),
        fixture_identity_registry=registry if registry is not None else fixture_registry(),
        generated_at_utc=NOW,
    )


def test_reviewed_fixture_projects_only_after_both_team_links_and_fixture_review():
    result = project()
    row = result["records"][0]
    assert result["projection_version"] == FIXTURE_PROJECTION_VERSION
    assert row["canonical_fixture_id"] == FIXTURE
    assert row["canonical_home_team_id"] == HOME
    assert row["canonical_away_team_id"] == AWAY
    assert row["identity_status"] == "evidence_reviewed"
    assert result["summary"]["writes_performed"] == 0


def test_candidate_or_unreviewed_team_links_never_resolve():
    registry = team_registry()
    registry["source_links"][0]["link_status"] = "candidate"
    registry["source_links"][0]["reviewer_id"] = None
    registry["source_links"][0]["decided_at_utc"] = None
    result = project(teams=registry)
    row = result["records"][0]
    assert row["canonical_fixture_id"] is None
    assert row["canonical_home_team_id"] is None
    assert row["identity_status"] == "identity_unresolved"


def test_unreviewed_team_anchor_never_resolves_even_with_approved_link():
    registry = team_registry()
    registry["canonical_teams"][0]["identity_status"] = "source_seeded_unreviewed"
    registry["canonical_teams"][0]["reviewed_at_utc"] = None
    registry["canonical_teams"][0]["reviewer_id"] = None
    result = project(teams=registry)
    assert result["records"][0]["canonical_fixture_id"] is None


def test_fixture_registry_absence_leaves_fixture_unassigned():
    empty = {
        "registry_version": FIXTURE_IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": NOW, "canonical_fixtures": [],
    }
    row = project(registry=empty)["records"][0]
    assert row["canonical_home_team_id"] == HOME
    assert row["canonical_away_team_id"] == AWAY
    assert row["canonical_fixture_id"] is None
    assert row["identity_status"] == "fixture_identity_unassigned"


@pytest.mark.parametrize("field,value", [
    ("source_record_hash", "b" * 64),
    ("competition_id", "other-league"),
    ("season_id", "other-season"),
    ("home_canonical_team_id", "10000000-0000-4000-8000-000000000003"),
])
def test_fixture_registry_mismatch_fails_closed(field, value):
    row = project(registry=fixture_registry(**{field: value}))["records"][0]
    assert row["canonical_fixture_id"] is None
    assert row["identity_status"] == "identity_conflict"


def test_disputed_or_retired_fixture_identity_never_projects_canonical_id():
    for status in ("disputed", "retired"):
        row = project(registry=fixture_registry(status=status))["records"][0]
        assert row["canonical_fixture_id"] is None
        assert row["identity_status"] == status


def test_source_id_and_scoped_competition_season_are_required_for_team_resolution():
    row = project(fixtures=[source_fixture(competition_id="other")])["records"][0]
    assert row["canonical_fixture_id"] is None
    assert row["canonical_home_team_id"] is None


def test_duplicate_source_fixture_rows_are_rejected():
    with pytest.raises(FixtureIdentityError, match="duplicate source fixture row"):
        project(fixtures=[source_fixture(), source_fixture()])


def test_fixture_registry_rejects_duplicate_source_key():
    registry = fixture_registry()
    registry["canonical_fixtures"].append(deepcopy(registry["canonical_fixtures"][0]))
    with pytest.raises(FixtureIdentityError, match="duplicate source fixture identity key"):
        validate_fixture_identity_registry(registry)


def test_fixture_registry_requires_reviewer_and_evidence():
    registry = fixture_registry(reviewer_id=None)
    with pytest.raises(FixtureIdentityError, match="reviewer_id"):
        validate_fixture_identity_registry(registry)


def test_projection_schema_and_registry_schema_are_strict():
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    projection_schema = json.loads((root / "contracts" / "canonical-fixture-projection.v1.schema.json").read_text())
    registry_schema = json.loads((root / "contracts" / "fixture-identity-registry.v1.schema.json").read_text())
    Draft202012Validator(projection_schema, format_checker=FormatChecker()).validate(project())
    Draft202012Validator(registry_schema, format_checker=FormatChecker()).validate(fixture_registry())
