from __future__ import annotations

from openfooty.canonical_strength_of_schedule import (
    build_canonical_strength_of_schedule_report,
)
from openfooty.identity_registry import IDENTITY_REGISTRY_VERSION

NOW = "2026-11-30T00:00:00Z"
TEAM_A = "10000000-0000-4000-8000-000000000001"
TEAM_B = "10000000-0000-4000-8000-000000000002"


def _team(team_id, name, *, reviewed=True):
    return {
        "canonical_team_id": team_id,
        "canonical_name": name,
        "country_alpha2": "GB",
        "association_scope": "England",
        "gender": "unknown",
        "age_group": "senior",
        "team_scope": "first_team",
        "canonical_club_id": None,
        "identity_status": "evidence_reviewed" if reviewed else "source_seeded_unreviewed",
        "created_at_utc": NOW,
        "created_by": "test",
        "identity_evidence_refs": ["official:club-profile"],
        "reviewed_at_utc": NOW if reviewed else None,
        "reviewer_id": "reviewer-1" if reviewed else None,
    }


def _link(link_id, source_team_id, canonical_id, *, approved=True, season="season1"):
    return {
        "link_id": link_id,
        "source_id": "demo_source",
        "source_team_id": source_team_id,
        "source_competition_id": "league1",
        "source_season_id": season,
        "canonical_team_id": canonical_id,
        "observed_team_name": f"Team {source_team_id}",
        "link_status": "approved" if approved else "candidate",
        "decision_basis": "Explicit test evidence.",
        "evidence_refs": ["official:club-profile", "source:match-context"],
        "created_at_utc": NOW,
        "created_by": "test",
        "reviewer_id": "reviewer-1" if approved else None,
        "decided_at_utc": NOW if approved else None,
    }


def _membership(membership_id, canonical_id, *, confirmed=True, season="season1"):
    return {
        "membership_id": membership_id,
        "canonical_team_id": canonical_id,
        "competition_id": "league1",
        "season_id": season,
        "membership_status": "confirmed" if confirmed else "candidate",
        "source_id": "demo_source",
        "evidence_refs": ["league:official-membership"],
        "created_at_utc": NOW,
        "created_by": "test",
        "reviewer_id": "reviewer-1" if confirmed else None,
        "decided_at_utc": NOW if confirmed else None,
    }


def _registry(*, approved=True, reviewed=True, confirmed=True, season="season1"):
    return {
        "registry_version": IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": NOW,
        "canonical_teams": [
            _team(TEAM_A, "North City FC", reviewed=reviewed),
            _team(TEAM_B, "South Town FC", reviewed=reviewed),
        ],
        "source_links": [
            _link("20000000-0000-4000-8000-000000000001", "native-a", TEAM_A, approved=approved, season=season),
            _link("20000000-0000-4000-8000-000000000002", "native-b", TEAM_B, approved=approved, season=season),
        ],
        "alias_evidence": [],
        "team_competition_memberships": [
            _membership("40000000-0000-4000-8000-000000000001", TEAM_A, confirmed=confirmed, season=season),
            _membership("40000000-0000-4000-8000-000000000002", TEAM_B, confirmed=confirmed, season=season),
        ],
        "identity_events": [],
    }


def _history():
    return [{
        "match_id": "history-1",
        "source_record_id": "history-1",
        "source_id": "demo_source",
        "competition_id": "league1",
        "season_id": "season1",
        "home_team_id": "native-a",
        "away_team_id": "native-b",
        "kickoff_utc": "2026-09-01T15:00:00Z",
        "retrieved_at_utc": "2026-09-01T14:00:00Z",
        "status": "played",
        "home_goals": 2,
        "away_goals": 1,
        "record_hash": "a" * 64,
        "source_url": "https://example.org/history-1",
    }]


def _target():
    return [{
        "fixture_id": "target-1",
        "source_record_id": "target-1",
        "source_id": "demo_source",
        "competition_id": "league1",
        "season_id": "season1",
        "home_team_id": "native-a",
        "away_team_id": "native-b",
        "kickoff_utc": "2026-09-10T15:00:00Z",
        "retrieved_at_utc": "2026-09-09T10:00:00Z",
        "status": "scheduled",
        "record_hash": "b" * 64,
        "source_url": "https://example.org/target-1",
    }]


def _build(registry):
    return build_canonical_strength_of_schedule_report(
        _history(),
        _target(),
        registry,
        current_season_id="season1",
        previous_season_id="season0",
    )


def test_candidate_registry_links_do_not_emit_canonical_sos_features():
    report = _build(_registry(approved=False, reviewed=False, confirmed=False))

    assert report["status"] == "BLOCKED"
    assert report["summary"]["feature_count"] == 0
    assert report["summary"]["target_blocked_count"] == 1
    assert report["summary"]["history_projected_count"] == 0
    assert report["guardrails"]["identity_decisions_made"] == 0
    assert report["blocked_targets"][0]["blockers"] == [
        "home_team:SOURCE_LINK_NOT_APPROVED",
        "away_team:SOURCE_LINK_NOT_APPROVED",
    ]


def test_approved_exact_links_and_confirmed_memberships_project_canonical_ids():
    report = _build(_registry())

    assert report["status"] == "PARTIAL"
    assert report["summary"]["feature_count"] == 1
    feature = report["features"][0]["feature"]
    assert feature["home_team"]["team_id"] == TEAM_A
    assert feature["away_team"]["team_id"] == TEAM_B
    assert feature["home_team"]["weighted_strength_of_schedule"] is None
    assert feature["away_team"]["weighted_strength_of_schedule"] is None
    assert report["features"][0]["identity_namespace"] == IDENTITY_REGISTRY_VERSION
    assert report["guardrails"]["feature_activation_performed"] is False


def test_source_link_requires_evidence_reviewed_canonical_identity():
    report = _build(_registry(reviewed=False))

    assert report["status"] == "BLOCKED"
    assert report["blocked_targets"][0]["blockers"] == [
        "home_team:CANONICAL_IDENTITY_NOT_EVIDENCE_REVIEWED",
        "away_team:CANONICAL_IDENTITY_NOT_EVIDENCE_REVIEWED",
    ]


def test_source_link_requires_confirmed_competition_season_membership():
    report = _build(_registry(confirmed=False))

    assert report["status"] == "BLOCKED"
    assert report["blocked_targets"][0]["blockers"] == [
        "home_team:COMPETITION_SEASON_MEMBERSHIP_NOT_CONFIRMED",
        "away_team:COMPETITION_SEASON_MEMBERSHIP_NOT_CONFIRMED",
    ]


def test_exact_competition_and_season_scope_is_required():
    report = _build(_registry(season="season0"))

    assert report["status"] == "BLOCKED"
    assert all("NO_EXACT_SCOPED_SOURCE_LINK" in item for item in report["blocked_targets"][0]["blockers"])


def test_unmapped_history_is_excluded_without_blocking_approved_target_projection():
    history = _history()
    history[0]["away_team_id"] = "unmapped-native-id"
    report = build_canonical_strength_of_schedule_report(
        history,
        _target(),
        _registry(),
        current_season_id="season1",
        previous_season_id="season0",
    )

    assert report["summary"]["feature_count"] == 1
    assert report["summary"]["history_projected_count"] == 0
    assert report["summary"]["history_excluded_unapproved_or_unmapped_count"] == 1
    assert report["features"][0]["feature"]["home_team"]["weighted_strength_of_schedule"] is None


def test_mixed_source_namespaces_fail_closed():
    target = _target()
    target[0]["source_id"] = "other_source"
    import pytest

    with pytest.raises(ValueError, match="one source namespace"):
        build_canonical_strength_of_schedule_report(
            _history(),
            target,
            _registry(),
            current_season_id="season1",
            previous_season_id="season0",
        )
