from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_identity_evidence_review_queue import build_queue  # noqa: E402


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
