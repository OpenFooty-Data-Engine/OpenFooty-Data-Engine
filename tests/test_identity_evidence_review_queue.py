from __future__ import annotations

import json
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


def minimal_profile_reference_queue():
    queue = minimal_queue_for_profile_test()
    queue["rows"].append({
        "legacy_team_id": "legacy-2",
        "canonical_team_id": "00000000-0000-4000-8000-000000000002",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "team_name_exact": "Other FC",
        "identity_decision": "not_reviewed",
        "provider_link_creation_allowed": False,
        "membership_confirmation_allowed": False,
        "alias_acceptance_allowed": False,
        "official_evidence_source_count": 0,
        "independent_source_families": [],
    })
    queue["rows"][0].update({
        "identity_decision": "not_reviewed",
        "provider_link_creation_allowed": False,
        "membership_confirmation_allowed": False,
        "alias_acceptance_allowed": False,
        "official_evidence_source_count": 0,
        "independent_source_families": [],
    })
    return queue


def minimal_profile_reference_index():
    return {
        "official_profile_urls_discovered": 3,
        "official_profile_pages_extracted": 3,
        "profile_url_matches": 2,
        "unique_candidate_teams_covered": 1,
        "unmatched_or_ambiguous": [{"official_profile_url": "https://example.org/unmatched"}],
        "profiles": [
            {
                "official_profile_url": "https://www.laliga.com/clubs/example",
                "official_profile_slug": "example",
                "official_profile_name_hint": "Example FC",
                "match_status": "unique_candidate_match",
                "evidence_status": "profile_page_successfully_extracted",
                "candidate_matches": [{
                    "legacy_team_id": "legacy-1",
                    "canonical_team_id": "00000000-0000-4000-8000-000000000001",
                    "candidate_name": "Example FC",
                    "competition_id": "es-laliga",
                    "season_id": "es-laliga:2026-27",
                }],
            },
            {
                "official_profile_url": "https://www.laliga.com/clubs/example-alt",
                "official_profile_slug": "example-alt",
                "official_profile_name_hint": "Example FC",
                "match_status": "unique_candidate_match",
                "evidence_status": "profile_page_successfully_extracted",
                "candidate_matches": [{
                    "legacy_team_id": "legacy-1",
                    "canonical_team_id": "00000000-0000-4000-8000-000000000001",
                    "candidate_name": "Example FC",
                    "competition_id": "es-laliga",
                    "season_id": "es-laliga:2026-27",
                }],
            },
            {
                "official_profile_url": "https://example.org/unmatched",
                "official_profile_slug": "unmatched",
                "official_profile_name_hint": "Unmatched FC",
                "match_status": "unmatched",
                "evidence_status": "profile_page_successfully_extracted",
                "candidate_matches": [],
            },
        ],
    }


def test_profile_reference_index_attaches_urls_without_approving_identity():
    from build_identity_evidence_review_queue import attach_official_profile_reference_index

    queue = minimal_profile_reference_queue()
    index = minimal_profile_reference_index()
    result = attach_official_profile_reference_index(
        queue, index, reference_index_path="profile-index.json"
    )
    row = result["rows"][0]
    assert row["official_profile_reference_count"] == 2
    assert len(row["official_profile_references"]) == 2
    assert row["official_profile_reference_status"] == "pending_manual_identity_and_scope_review"
    assert result["rows"][1].get("official_profile_references") is None
    assert result["summary"]["official_profile_reference_urls_attached"] == 2
    assert result["summary"]["official_profile_reference_teams_covered"] == 1
    assert result["summary"]["official_profile_reference_teams_uncovered"] == 1
    assert result["summary"]["official_profile_reference_unmatched_or_ambiguous"] == 1
    assert result["official_profile_reference_integration"]["identity_decisions_made"] == 0
    assert result["official_profile_reference_integration"]["official_evidence_source_counts_changed"] is False
    for item in result["rows"]:
        assert item["identity_decision"] == "not_reviewed"
        assert item["provider_link_creation_allowed"] is False
        assert item["membership_confirmation_allowed"] is False
        assert item["alias_acceptance_allowed"] is False
        assert item["official_evidence_source_count"] == 0
        assert item["independent_source_families"] == []


def test_profile_reference_scope_mismatch_fails_closed():
    from build_identity_evidence_review_queue import attach_official_profile_reference_index

    queue = minimal_profile_reference_queue()
    index = minimal_profile_reference_index()
    index["profiles"][0]["candidate_matches"][0]["season_id"] = "wrong-season"
    with pytest.raises(ValueError, match="scope mismatch"):
        attach_official_profile_reference_index(
            queue, index, reference_index_path="profile-index.json"
        )


def test_profile_reference_unknown_candidate_fails_closed():
    from build_identity_evidence_review_queue import attach_official_profile_reference_index

    queue = minimal_profile_reference_queue()
    index = minimal_profile_reference_index()
    index["profiles"][0]["candidate_matches"][0]["legacy_team_id"] = "unknown"
    with pytest.raises(ValueError, match="unknown candidate"):
        attach_official_profile_reference_index(
            queue, index, reference_index_path="profile-index.json"
        )


def test_profile_reference_count_mismatch_fails_closed():
    from build_identity_evidence_review_queue import attach_official_profile_reference_index

    queue = minimal_profile_reference_queue()
    index = minimal_profile_reference_index()
    index["profile_url_matches"] = 99
    with pytest.raises(ValueError, match="count does not match"):
        attach_official_profile_reference_index(
            queue, index, reference_index_path="profile-index.json"
        )


def test_championship_profile_reference_discovery_is_attached_without_approval():
    index = json.loads(
        (
            ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
            / "official_club_profile_reference_index.v1.json"
        ).read_text(encoding="utf-8")
    )
    queue = json.loads(
        (
            ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
            / "identity_evidence_review_queue.v1.json"
        ).read_text(encoding="utf-8")
    )
    championship = [
        row for row in index["profiles"]
        if row.get("candidate_matches")
        and row["candidate_matches"][0].get("competition_id") == "eng-championship"
    ]
    new_references = [
        row for row in championship
        if row.get("candidate_matches")
        and row["candidate_matches"][0].get("competition_id") == "eng-championship"
        and row.get("evidence_status", "").endswith("2026_12_01")
    ]
    assert len(championship) == 24
    assert len(new_references) == 15
    assert index["official_profile_urls_discovered"] == 140
    assert index["official_profile_pages_extracted"] == 122
    assert index["unique_candidate_teams_covered"] == 136
    assert index["profile_url_matches"] == 139
    assert len(index["unmatched_or_ambiguous"]) == 1
    assert sum("403" in row["evidence_status"] for row in new_references) == 1
    assert all(row["decision"] == "pending_manual_identity_and_scope_review" for row in new_references)
    assert queue["summary"]["official_profile_reference_urls_attached"] == 139
    assert queue["summary"]["official_profile_reference_teams_covered"] == 136
    assert queue["summary"]["official_profile_reference_teams_uncovered"] == 20
    assert queue["summary"]["identity_decisions_made"] == 0
    assert queue["summary"]["cross_provider_links_approved"] == 0
    assert all(row["provider_link_creation_allowed"] is False for row in queue["rows"])
    assert all(row["membership_confirmation_allowed"] is False for row in queue["rows"])
    assert all(row["alias_acceptance_allowed"] is False for row in queue["rows"])


def test_primeira_liga_official_profile_references_cover_all_18_candidates():
    index = json.loads(
        (
            ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
            / "official_club_profile_reference_index.v1.json"
        ).read_text(encoding="utf-8")
    )
    queue = json.loads(
        (
            ROOT / "data" / "identity" / "openfootball_seed_2026-11-29"
            / "identity_evidence_review_queue.v1.json"
        ).read_text(encoding="utf-8")
    )
    profiles = [
        row for row in index["profiles"]
        if row.get("candidate_matches")
        and row["candidate_matches"][0].get("competition_id") == "pt-primeira-liga"
    ]
    new_profiles = [
        row for row in profiles
        if row.get("evidence_status") == "official_liga_portugal_club_profile_search_result_found_direct_fetch_cache_miss_2026_12_01"
    ]
    previously_reviewed = [
        row for row in profiles
        if row.get("evidence_status") == "official_liga_portugal_club_profile_previously_reviewed_2026_11_30"
    ]
    queue_rows = [
        row for row in queue["rows"]
        if row.get("competition_id") == "pt-primeira-liga"
    ]
    assert len(profiles) == 18
    assert len(new_profiles) == 17
    assert all("cache_miss" in row["evidence_status"] for row in new_profiles)
    assert len(previously_reviewed) == 1
    assert all(row["match_status"] == "unique_candidate_match" for row in profiles)
    assert all(row.get("official_profile_references") for row in queue_rows)
    assert len(queue_rows) == 18
    assert all(any("cache_miss" in ref["evidence_status"] for ref in row["official_profile_references"]) for row in queue_rows if row["canonical_team_id"] != profiles[0]["candidate_matches"][0]["canonical_team_id"])
    assert queue["summary"]["identity_decisions_made"] == 0
    assert queue["summary"]["cross_provider_links_approved"] == 0
