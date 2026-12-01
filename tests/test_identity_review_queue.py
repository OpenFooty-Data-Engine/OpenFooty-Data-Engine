from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

from openfooty.identity_registry import IDENTITY_REGISTRY_VERSION
from scripts.build_identity_review_queue import (
    IdentityReviewQueueError,
    build_identity_review_queue,
)

NOW = "2026-11-29T10:00:00Z"
TEAM_1 = "10000000-0000-4000-8000-000000000001"
TEAM_2 = "10000000-0000-4000-8000-000000000002"
LINK_1 = "20000000-0000-4000-8000-000000000001"
LINK_2 = "20000000-0000-4000-8000-000000000002"


def _team(team_id, name):
    return {
        "canonical_team_id": team_id,
        "canonical_name": name,
        "country_alpha2": "GB",
        "association_scope": "England",
        "gender": "unknown",
        "age_group": "senior",
        "team_scope": "first_team",
        "canonical_club_id": None,
        "identity_status": "source_seeded_unreviewed",
        "created_at_utc": NOW,
        "created_by": "offline-seed",
        "identity_evidence_refs": [f"evidence:{team_id}"],
        "reviewed_at_utc": None,
        "reviewer_id": None,
    }


def _link(link_id, team_id, source_team_id, observed_name):
    return {
        "link_id": link_id,
        "source_id": "openfootball_football_json",
        "source_team_id": source_team_id,
        "source_competition_id": "eng-pl",
        "source_season_id": "eng-pl:2026-27",
        "canonical_team_id": team_id,
        "observed_team_name": observed_name,
        "link_status": "candidate",
        "decision_basis": "Exact retained source row; identity not reviewed.",
        "evidence_refs": [f"source-row:{source_team_id}"],
        "created_at_utc": NOW,
        "created_by": "offline-seed",
        "reviewer_id": None,
        "decided_at_utc": None,
    }


def _snapshot(teams=None, links=None):
    return {
        "registry_version": IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": NOW,
        "canonical_teams": teams or [],
        "source_links": links or [],
        "alias_evidence": [],
        "team_competition_memberships": [],
        "identity_events": [],
    }


def test_review_queue_contains_only_pending_candidate_links_and_no_approvals():
    snapshot = _snapshot(
        [_team(TEAM_1, "North City FC"), _team(TEAM_2, "South City FC")],
        [
            _link(LINK_2, TEAM_2, "source-team-2", "South City"),
            _link(LINK_1, TEAM_1, "source-team-1", "North City"),
        ],
    )
    queue = build_identity_review_queue(
        snapshot, generated_at_utc="2026-11-29T12:00:00Z"
    )
    schema_path = (
        Path(__file__).resolve().parents[1]
        / "contracts"
        / "team-identity-review-queue.v1.schema.json"
    )
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(queue)

    assert queue["summary"]["candidate_count"] == 1
    assert queue["summary"]["source_scope_group_count"] == 1
    assert queue["summary"]["review_decisions_made"] == 0
    assert queue["summary"]["identity_approvals_made"] == 0
    assert [row["candidate_id"] for row in queue["records"]] == [LINK_1, LINK_2]
    assert all(row["review_status"] == "pending_human_review" for row in queue["records"])
    assert all(row["link_status"] == "candidate" for row in queue["records"])
    assert all(row["reviewer_id"] is None and row["decided_at_utc"] is None for row in queue["records"])
    assert queue["guardrails"]["candidate_links_promoted"] is False


def test_review_queue_is_deterministic_for_reordered_registry_rows():
    teams = [_team(TEAM_1, "North City FC"), _team(TEAM_2, "South City FC")]
    links = [
        _link(LINK_1, TEAM_1, "source-team-1", "North City"),
        _link(LINK_2, TEAM_2, "source-team-2", "South City"),
    ]
    first = build_identity_review_queue(
        _snapshot(teams, links), generated_at_utc="2026-11-29T12:00:00Z"
    )
    second = build_identity_review_queue(
        _snapshot(list(reversed(teams)), list(reversed(links))),
        generated_at_utc="2026-11-29T12:00:00Z",
    )
    assert first == second


def test_candidate_link_for_already_reviewed_team_is_rejected():
    reviewed = _team(TEAM_1, "North City FC")
    reviewed["identity_status"] = "evidence_reviewed"
    reviewed["reviewed_at_utc"] = NOW
    reviewed["reviewer_id"] = "reviewer-1"
    with pytest.raises(IdentityReviewQueueError, match="source_seeded_unreviewed"):
        build_identity_review_queue(
            _snapshot([reviewed], [_link(LINK_1, TEAM_1, "source-team-1", "North City")]),
            generated_at_utc="2026-11-29T12:00:00Z",
        )


def test_review_queue_requires_explicit_utc_generation_timestamp():
    with pytest.raises(IdentityReviewQueueError, match="explicit UTC"):
        build_identity_review_queue(_snapshot(), generated_at_utc="")


def test_checked_in_openfootball_queue_is_regenerable_and_contains_no_approvals():
    root = Path(__file__).resolve().parents[1]
    seed_dir = root / "data" / "identity" / "openfootball_seed_2026-11-29"
    snapshot = json.loads(
        (seed_dir / "identity_registry.v1.snapshot.json").read_text(encoding="utf-8")
    )
    checked_in = json.loads(
        (seed_dir / "team_identity_review_queue.v1.json").read_text(encoding="utf-8")
    )
    regenerated = build_identity_review_queue(
        snapshot, generated_at_utc=checked_in["generated_at_utc"]
    )
    schema = json.loads(
        (root / "contracts" / "team-identity-review-queue.v1.schema.json").read_text(encoding="utf-8")
    )
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(checked_in)
    assert checked_in == regenerated
    assert checked_in["summary"]["candidate_count"] == 1
    assert [row["canonical_team_name"] for row in checked_in["records"]] == ["Bristol City FC"]
    assert checked_in["summary"]["source_scope_group_count"] == 2
    assert checked_in["summary"]["review_decisions_made"] == 0
    assert checked_in["summary"]["identity_approvals_made"] == 0
    assert all(group["competition_id"] not in {"de-bundesliga", "fr-ligue-1"} for group in checked_in["summary"]["groups"])
    assert all(row["link_status"] == "candidate" for row in checked_in["records"])
