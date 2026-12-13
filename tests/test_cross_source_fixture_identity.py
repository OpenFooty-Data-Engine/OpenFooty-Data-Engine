from copy import deepcopy
import json
from pathlib import Path

import pytest

from openfooty.cross_source_fixture_identity import (
    CrossSourceFixtureIdentityError,
    REGISTRY_VERSION,
    validate_cross_source_fixture_identity,
)

HOME = "10000000-0000-4000-8000-000000000001"
AWAY = "10000000-0000-4000-8000-000000000002"
FIXTURE = "20000000-0000-4000-8000-000000000001"
HASH_A = "a" * 64
HASH_B = "b" * 64


def source(source_id, fixture_id, kickoff):
    return {
        "source_id": source_id,
        "source_fixture_id": fixture_id,
        "source_competition_id": "premier-league",
        "source_season_id": "2026",
        "source_record_sha256": HASH_A if source_id == "11footy" else HASH_B,
        "source_retrieved_at_utc": "2026-12-02T10:00:00Z",
        "source_kickoff_at_utc": kickoff,
        "source_kickoff_timezone": "Europe/London",
        "source_kickoff_timezone_basis": "SOURCE_REPORTED",
    }


def snapshot(status="candidate", decision="EXACT_UTC_MATCH"):
    return {
        "registry_version": REGISTRY_VERSION,
        "generated_at_utc": "2026-12-02T10:00:00Z",
        "links": [{
            "source_a": source("11footy", "old-123", "2026-12-05T15:00:00Z"),
            "source_b": source("openfootball_football_json", "of-456", "2026-12-05T15:00:00Z"),
            "canonical_competition_id": "eng-pl",
            "canonical_season_id": "eng-pl:2026-27",
            "canonical_home_team_id": HOME,
            "canonical_away_team_id": AWAY,
            "kickoff_decision": decision,
            "kickoff_assumption_review_status": "NOT_REQUIRED",
            "identity_status": status,
            "canonical_fixture_id": None,
            "evidence_refs": [],
            "reviewer_ids": None,
            "reviewed_at_utc": None,
        }],
    }


def test_exact_cross_source_candidate_is_valid_but_not_approved():
    result = validate_cross_source_fixture_identity(snapshot())
    assert result["valid"] is True
    assert result["status_counts"]["candidate"] == 1
    assert result["approved_canonical_fixture_count"] == 0


def test_approved_link_requires_exact_match_canonical_id_and_review():
    value = snapshot("approved")
    row = value["links"][0]
    row["canonical_fixture_id"] = FIXTURE
    row["evidence_refs"] = ["artifact:openfootball", "artifact:11footy"]
    row["reviewer_ids"] = ["github:jacksonader003-ship-it"]
    row["reviewed_at_utc"] = "2026-12-02T11:00:00Z"
    result = validate_cross_source_fixture_identity(value)
    assert result["approved_canonical_fixture_count"] == 1


def test_different_source_namespaces_are_required():
    value = snapshot()
    value["links"][0]["source_b"]["source_id"] = "11footy"
    with pytest.raises(CrossSourceFixtureIdentityError, match="distinct source namespaces"):
        validate_cross_source_fixture_identity(value)


def test_exact_claim_rejects_different_kickoffs():
    value = snapshot()
    value["links"][0]["source_b"]["source_kickoff_at_utc"] = "2026-12-05T16:00:00Z"
    with pytest.raises(CrossSourceFixtureIdentityError, match="equal explicit UTC instants"):
        validate_cross_source_fixture_identity(value)


def test_kickoff_conflict_must_remain_blocked():
    value = snapshot("blocked", "KICKOFF_CONFLICT")
    value["links"][0]["source_b"]["source_kickoff_at_utc"] = "2026-12-05T16:00:00Z"
    assert validate_cross_source_fixture_identity(value)["status_counts"]["blocked"] == 1


def test_conflicting_kickoff_cannot_be_approved():
    value = snapshot("approved", "KICKOFF_CONFLICT")
    value["links"][0]["source_b"]["source_kickoff_at_utc"] = "2026-12-05T16:00:00Z"
    value["links"][0]["canonical_fixture_id"] = FIXTURE
    value["links"][0]["evidence_refs"] = ["artifact:a"]
    value["links"][0]["reviewer_ids"] = ["github:jacksonader003-ship-it"]
    value["links"][0]["reviewed_at_utc"] = "2026-12-02T11:00:00Z"
    with pytest.raises(CrossSourceFixtureIdentityError, match="approved link requires exact kickoff"):
        validate_cross_source_fixture_identity(value)


def test_duplicate_source_identity_is_rejected():
    value = snapshot()
    value["links"].append(deepcopy(value["links"][0]))
    with pytest.raises(CrossSourceFixtureIdentityError, match="duplicate source fixture identity"):
        validate_cross_source_fixture_identity(value)


def test_source_record_hash_must_be_sha256():
    value = snapshot()
    value["links"][0]["source_a"]["source_record_sha256"] = "not-a-hash"
    with pytest.raises(CrossSourceFixtureIdentityError, match="lowercase SHA-256"):
        validate_cross_source_fixture_identity(value)


def test_timezone_naive_kickoff_is_rejected():
    value = snapshot()
    value["links"][0]["source_a"]["source_kickoff_at_utc"] = "2026-12-05T15:00:00"
    with pytest.raises(CrossSourceFixtureIdentityError, match="explicit UTC"):
        validate_cross_source_fixture_identity(value)


def test_blocked_link_cannot_claim_canonical_fixture():
    value = snapshot("blocked", "KICKOFF_CONFLICT")
    value["links"][0]["source_b"]["source_kickoff_at_utc"] = "2026-12-05T16:00:00Z"
    value["links"][0]["canonical_fixture_id"] = FIXTURE
    with pytest.raises(CrossSourceFixtureIdentityError, match="blocked link cannot carry"):
        validate_cross_source_fixture_identity(value)



def test_approved_link_rejects_non_owner_reviewer():
    value = snapshot("approved")
    row = value["links"][0]
    row["canonical_fixture_id"] = FIXTURE
    row["evidence_refs"] = ["artifact:openfootball", "artifact:11footy"]
    row["reviewer_ids"] = ["github:someone-else"]
    row["reviewed_at_utc"] = "2026-12-02T11:00:00Z"
    with pytest.raises(CrossSourceFixtureIdentityError, match="authenticated project owner"):
        validate_cross_source_fixture_identity(value)


def test_approved_link_rejects_multiple_reviewer_identities():
    value = snapshot("approved")
    row = value["links"][0]
    row["canonical_fixture_id"] = FIXTURE
    row["evidence_refs"] = ["artifact:openfootball", "artifact:11footy"]
    row["reviewer_ids"] = ["github:jacksonader003-ship-it", "github:someone-else"]
    row["reviewed_at_utc"] = "2026-12-02T11:00:00Z"
    with pytest.raises(CrossSourceFixtureIdentityError, match="authenticated project owner"):
        validate_cross_source_fixture_identity(value)



def test_unreviewed_cross_source_timezone_assumption_can_only_be_candidate():
    value = snapshot()
    row = value["links"][0]
    row["source_b"]["source_kickoff_timezone"] = None
    row["source_b"]["source_kickoff_timezone_basis"] = "CROSS_SOURCE_COMPETITION_ASSUMPTION"
    row["kickoff_assumption_review_status"] = "UNREVIEWED"
    assert validate_cross_source_fixture_identity(value)["status_counts"]["candidate"] == 1


def test_approved_link_requires_timezone_assumption_review():
    value = snapshot("approved")
    row = value["links"][0]
    row["canonical_fixture_id"] = FIXTURE
    row["evidence_refs"] = ["artifact:openfootball", "artifact:11footy"]
    row["reviewer_ids"] = ["github:jacksonader003-ship-it"]
    row["reviewed_at_utc"] = "2026-12-02T11:00:00Z"
    row["source_b"]["source_kickoff_timezone"] = None
    row["source_b"]["source_kickoff_timezone_basis"] = "CROSS_SOURCE_COMPETITION_ASSUMPTION"
    row["kickoff_assumption_review_status"] = "UNREVIEWED"
    with pytest.raises(CrossSourceFixtureIdentityError, match="explicit review of the kickoff timezone assumption"):
        validate_cross_source_fixture_identity(value)


def test_source_retrieval_timestamp_is_required():
    value = snapshot()
    value["links"][0]["source_a"]["source_retrieved_at_utc"] = None
    with pytest.raises(CrossSourceFixtureIdentityError):
        validate_cross_source_fixture_identity(value)



def test_checked_in_cross_source_registry_is_valid_and_has_no_approved_links():
    registry_path = (
        Path(__file__).resolve().parents[1]
        / "data"
        / "identity"
        / "cross_source_fixture_identity.v1.snapshot.json"
    )
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    result = validate_cross_source_fixture_identity(registry)
    assert result["valid"] is True
    assert result["status_counts"]["approved"] == 0
    assert sum(result["status_counts"].values()) == result["link_count"]
