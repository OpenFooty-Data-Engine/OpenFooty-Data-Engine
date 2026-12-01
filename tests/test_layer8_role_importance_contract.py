from __future__ import annotations

import pytest

from openfooty.layer8_role_importance_contract import (
    classify_player_importance_evidence,
    classify_role_evidence,
)

KICKOFF = "2026-12-05T15:00:00Z"
HASH = "a" * 64


def role_record(*, scope="match_tactical_role", mapping_status="approved", lineup_status="confirmed"):
    return {
        "player_identity": {
            "provider": "example_feed",
            "provider_player_id": "player:123",
            "provider_team_id": "team:456",
            "competition_id": "competition:789",
            "season_id": "season:2026-27",
        },
        "role_evidence": {
            "scope": scope,
            "source_role_code": "CM",
            "source_role_label": "Central Midfielder",
            "role_family": "central_midfield",
            "mapping_status": mapping_status,
            "lineup_status": lineup_status,
            "published_at_utc": "2026-12-05T13:00:00Z",
            "retrieved_at_utc": "2026-12-05T13:01:00Z",
            "source_reference": "https://example.test/team-sheet",
            "evidence_refs": ["official-team-sheet:123"],
            "raw_sha256": HASH,
            "reviewer": "reviewer-1",
            "reviewed_at_utc": "2026-12-05T13:10:00Z",
        },
    }


def test_namespaced_identity_and_approved_prematch_tactical_role_are_required():
    decision = classify_role_evidence(role_record(), kickoff_utc=KICKOFF)
    assert decision == {
        "status": "VERIFIED_PREMATCH_TACTICAL_ROLE",
        "role_family": "central_midfield",
        "tactical_role_usable": True,
    }


def test_missing_provider_scoped_identity_fails_closed():
    record = role_record()
    record["player_identity"]["provider_player_id"] = None
    decision = classify_role_evidence(record, kickoff_utc=KICKOFF)
    assert decision["status"] == "BLOCKED_INCOMPLETE_NAMESPACED_IDENTITY"
    assert decision["tactical_role_usable"] is False


def test_roster_position_does_not_establish_match_tactical_role():
    decision = classify_role_evidence(role_record(scope="roster_position"), kickoff_utc=KICKOFF)
    assert decision["status"] == "VERIFIED_ROSTER_POSITION_ONLY"
    assert decision["tactical_role_usable"] is False


def test_provider_position_code_alone_is_not_a_reviewed_role():
    record = role_record(mapping_status="candidate")
    decision = classify_role_evidence(record, kickoff_utc=KICKOFF)
    assert decision["status"] == "ROLE_MAPPING_PENDING_REVIEW"
    assert decision["tactical_role_usable"] is False


def test_post_kickoff_role_evidence_is_rejected_for_prematch_use():
    record = role_record()
    record["role_evidence"]["published_at_utc"] = "2026-12-05T15:01:00Z"
    decision = classify_role_evidence(record, kickoff_utc=KICKOFF)
    assert decision["status"] == "BLOCKED_POST_KICKOFF_EVIDENCE"


def test_predicted_lineup_is_not_mislabelled_as_confirmed():
    decision = classify_role_evidence(role_record(lineup_status="predicted"), kickoff_utc=KICKOFF)
    assert decision["status"] == "PREDICTED_PREMATCH_TACTICAL_ROLE"
    assert decision["tactical_role_usable"] is False


def test_approved_role_mapping_requires_auditable_reviewer():
    record = role_record()
    record["role_evidence"]["reviewer"] = None
    with pytest.raises(ValueError, match="reviewer"):
        classify_role_evidence(record, kickoff_utc=KICKOFF)


def test_minutes_and_starts_alone_are_participation_context_not_importance():
    role = classify_role_evidence(role_record(), kickoff_utc=KICKOFF)
    decision = classify_player_importance_evidence(
        {"historical_participation": {"minutes": 1200, "starts": 14}},
        kickoff_utc=KICKOFF,
        role_decision=role,
    )
    assert decision["status"] == "HISTORICAL_PARTICIPATION_CONTEXT_ONLY"
    assert decision["importance_score_generated"] is False


def test_role_evidence_is_required_before_importance_evidence():
    decision = classify_player_importance_evidence(
        {"historical_participation": {"minutes": 1200}},
        kickoff_utc=KICKOFF,
        role_decision={"status": "VERIFIED_ROSTER_POSITION_ONLY"},
    )
    assert decision["status"] == "BLOCKED_ROLE_EVIDENCE_NOT_VERIFIED"


def test_post_kickoff_expected_minutes_cannot_be_used():
    role = classify_role_evidence(role_record(), kickoff_utc=KICKOFF)
    decision = classify_player_importance_evidence(
        {
            "expected_minutes_evidence": {
                "value": 90,
                "published_at_utc": "2026-12-05T15:01:00Z",
                "retrieved_at_utc": "2026-12-05T15:02:00Z",
                "source_reference": "post-match-lineup",
            }
        },
        kickoff_utc=KICKOFF,
        role_decision=role,
    )
    assert decision["status"] == "BLOCKED_POST_KICKOFF_EXPECTED_MINUTES"


def test_unapproved_metric_semantics_block_importance_packet():
    role = classify_role_evidence(role_record(), kickoff_utc=KICKOFF)
    decision = classify_player_importance_evidence(
        {
            "expected_minutes_evidence": {
                "value": 80,
                "published_at_utc": "2026-12-05T13:00:00Z",
                "retrieved_at_utc": "2026-12-05T13:01:00Z",
                "source_reference": "pre-match-projection",
            },
            "performance_metrics": [{"metric_key": "passes", "semantic_status": "candidate"}],
        },
        kickoff_utc=KICKOFF,
        role_decision=role,
    )
    assert decision["status"] == "BLOCKED_METRIC_SEMANTICS_UNAPPROVED"


def test_missing_replacement_context_blocks_importance_packet():
    role = classify_role_evidence(role_record(), kickoff_utc=KICKOFF)
    decision = classify_player_importance_evidence(
        {
            "expected_minutes_evidence": {
                "value": 80,
                "published_at_utc": "2026-12-05T13:00:00Z",
                "retrieved_at_utc": "2026-12-05T13:01:00Z",
                "source_reference": "pre-match-projection",
            },
            "performance_metrics": [{
                "metric_key": "passes",
                "semantic_status": "approved",
                "unit": "count",
                "denominator": "appearances",
                "source_reference": "approved-metric-registry",
            }],
        },
        kickoff_utc=KICKOFF,
        role_decision=role,
    )
    assert decision["status"] == "BLOCKED_REPLACEMENT_CONTEXT_MISSING"


def test_even_complete_packet_needs_prospective_multiround_validation_and_never_scores():
    role = classify_role_evidence(role_record(), kickoff_utc=KICKOFF)
    packet = {
        "expected_minutes_evidence": {
            "value": 80,
            "published_at_utc": "2026-12-05T13:00:00Z",
            "retrieved_at_utc": "2026-12-05T13:01:00Z",
            "source_reference": "pre-match-projection",
        },
        "performance_metrics": [{
            "metric_key": "passes",
            "semantic_status": "approved",
            "unit": "count",
            "denominator": "appearances",
            "source_reference": "approved-metric-registry",
        }],
        "replacement_evidence": {
            "provider_team_id": "team:456",
            "season_id": "season:2026-27",
            "role_family": "central_midfield",
            "source_reference": "same-team-role-review",
        },
    }
    blocked = classify_player_importance_evidence(
        packet, kickoff_utc=KICKOFF, role_decision=role
    )
    assert blocked["status"] == "PROSPECTIVE_MULTI_ROUND_VALIDATION_MISSING"

    packet["prospective_validation"] = {
        "status": "passed",
        "rounds": 2,
        "report_reference": "verification:multi-round-evaluation",
    }
    candidate = classify_player_importance_evidence(
        packet, kickoff_utc=KICKOFF, role_decision=role
    )
    assert candidate["status"] == "EVIDENCE_PACKET_READY_FOR_INDEPENDENT_METHOD_REVIEW"
    assert candidate["importance_score_generated"] is False
    assert candidate["model_feature_eligible"] is False


def test_invalid_timezone_or_role_family_is_rejected():
    with pytest.raises(ValueError, match="explicit UTC"):
        classify_role_evidence(role_record(), kickoff_utc="2026-12-05T18:00:00+03:00")
    record = role_record()
    record["role_evidence"]["role_family"] = "attacking_everywhere"
    with pytest.raises(ValueError, match="supported"):
        classify_role_evidence(record, kickoff_utc=KICKOFF)
