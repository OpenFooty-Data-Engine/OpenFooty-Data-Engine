from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_identity_evidence_review_queue import (  # noqa: E402
    attach_official_profile_evidence,
    build_queue,
)


def fixtures():
    report_rows = []
    teams = []
    links = []
    memberships = []
    for i in range(156):
        name = f"Club {i}"
        legacy = f"openfootball:team:{i:020x}"
        report_rows.append({
            "legacy_team_id": legacy,
            "team_name_exact": name,
            "source_country_exact": "England",
            "source_id": "openfootball_football_json",
            "source_url": "https://example.invalid/league.json",
            "source_record_id": "",
            "source_record_hash": f"{i:064x}",
            "retrieved_at_utc": "2026-11-29T03:17:30Z",
            "fixture_contexts_observed": [{"competition_id":"eng-pl","season_id":"eng-pl:2026-27"}],
            "fixture_appearances": 38,
            "gender_source_value": "",
            "age_group_source_value": "",
        })
        teams.append({"canonical_team_id":f"00000000-0000-4000-8000-{i:012x}","canonical_name":name,"identity_status":"source_seeded_unreviewed"})
        links.append({})
        memberships.append({})
    return (
        {"source_snapshot":{"artifact_id":15293800014,"artifact_sha256":"a"*64},"seed_candidates":report_rows},
        {"registry_version":"openfooty-team-identity-registry-v1","generated_at_utc":"2026-11-29T12:23:00Z","canonical_teams":teams,"source_links":links,"team_competition_memberships":memberships},
    )


def test_all_seed_rows_are_queued_without_promoting_identity():
    report, registry = fixtures()
    queue = build_queue(report, registry)
    assert queue["summary"]["candidate_rows"] == 156
    assert queue["summary"]["evidence_pending"] == 156
    assert queue["summary"]["identity_decisions_made"] == 0
    assert queue["summary"]["cross_provider_links_approved"] == 0
    assert all(row["identity_review_status"] == "evidence_pending" for row in queue["rows"])
    assert all(row["provider_link_creation_allowed"] is False for row in queue["rows"])
    assert all(row["membership_confirmation_allowed"] is False for row in queue["rows"])
    assert all(row["alias_acceptance_allowed"] is False for row in queue["rows"])


def test_unknown_gender_age_and_membership_remain_unconfirmed():
    report, registry = fixtures()
    queue = build_queue(report, registry)
    for row in queue["rows"]:
        assert row["gender_decision"] == "unknown_pending_evidence"
        assert row["age_group_decision"] == "unknown_pending_evidence"
        assert row["membership_decision"] == "candidate_fixture_participation_only"


def test_multiple_competition_contexts_fail_closed():
    report, registry = fixtures()
    report["seed_candidates"][0]["fixture_contexts_observed"].append({"competition_id":"eng-championship","season_id":"eng-championship:2026-27"})
    with pytest.raises(ValueError, match="ambiguous competition context"):
        build_queue(report, registry)


def test_registry_identity_status_must_remain_unreviewed():
    report, registry = fixtures()
    registry["canonical_teams"][0]["identity_status"] = "verified"
    with pytest.raises(ValueError, match="remain unreviewed"):
        build_queue(report, registry)


def test_exact_source_artifact_binding_is_retained():
    report, registry = fixtures()
    queue = build_queue(report, registry)
    assert queue["source_artifact_id"] == 15293800014
    assert queue["source_artifact_sha256"] == "a" * 64
    assert queue["review_policy"]["never_change_persisted_canonical_uuid_allocations"] is True


def minimal_queue_for_profile_test():
    return {
        "rows": [{
            "legacy_team_id": "legacy-1",
            "canonical_team_id": "00000000-0000-4000-8000-000000000001",
            "competition_id": "es-laliga",
            "season_id": "es-laliga:2026-27",
            "team_name_exact": "Example FC",
            "official_evidence_refs": [],
            "official_evidence_source_count": 0,
            "independent_source_families": [],
            "hold_reasons": ["no_independent_official_identity_evidence_attached"],
        }],
        "summary": {"official_evidence_refs_attached": 0},
    }


def minimal_profile_evidence():
    return {"rows": [{
        "legacy_team_id": "legacy-1",
        "canonical_team_id": "00000000-0000-4000-8000-000000000001",
        "competition_id": "es-laliga",
        "season_id": "es-laliga:2026-27",
        "candidate_name": "Example FC",
        "official_competition_name": "Example",
        "official_evidence": [
            {"url": "https://www.laliga.com/example", "claim": "League profile."},
            {"url": "https://example.com/club", "claim": "Club identity page."},
        ],
        "identity_assessment": "display name supported; pending human review",
        "decision": "pending_manual_reviewer_confirmation",
    }]}


def test_official_profile_evidence_attaches_to_exact_scoped_candidate_only():
    result = attach_official_profile_evidence(
        minimal_queue_for_profile_test(),
        minimal_profile_evidence(),
        evidence_packet_path="evidence.json",
    )
    row = result["rows"][0]
    assert row["official_display_name"] == "Example"
    assert len(row["official_evidence_refs"]) == 3
    assert row["official_evidence_source_count"] == 2
    assert row["independent_source_families"] == [
        "club_official:example.com",
        "competition_authority:laliga.com",
    ]
    assert "no_independent_official_identity_evidence_attached" not in row["hold_reasons"]
    assert "manual_reviewer_confirmation_required_for_official_profile_evidence" in row["hold_reasons"]
    assert result["summary"]["official_evidence_refs_attached"] == 1


@pytest.mark.parametrize("field,value", [
    ("canonical_team_id", "wrong-canonical"),
    ("competition_id", "wrong-competition"),
    ("season_id", "wrong-season"),
    ("candidate_name", "Wrong Name"),
])
def test_official_profile_evidence_scope_mismatch_fails_closed(field, value):
    evidence = minimal_profile_evidence()
    evidence["rows"][0][field] = value
    with pytest.raises(ValueError, match="scope mismatch"):
        attach_official_profile_evidence(
            minimal_queue_for_profile_test(), evidence, evidence_packet_path="evidence.json"
        )


def test_duplicate_official_profile_evidence_candidate_fails_closed():
    import copy

    evidence = minimal_profile_evidence()
    evidence["rows"].append(copy.deepcopy(evidence["rows"][0]))
    with pytest.raises(ValueError, match="duplicate official evidence candidate"):
        attach_official_profile_evidence(
            minimal_queue_for_profile_test(), evidence, evidence_packet_path="evidence.json"
        )


def test_official_profile_evidence_does_not_make_identity_decision():
    result = attach_official_profile_evidence(
        minimal_queue_for_profile_test(),
        minimal_profile_evidence(),
        evidence_packet_path="evidence.json",
    )
    assert result["rows"][0]["official_evidence_review_status"] == "pending_manual_reviewer_confirmation"
    assert result["rows"][0].get("identity_decision") is None
