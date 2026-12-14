"""Tests for the D16 completion promotion gate."""
from __future__ import annotations

import pytest

from openfooty.completion_promotion import (
    CompletionPromotionError,
    assess_completion_promotion,
    build_promotion_report,
    category_for,
    readiness_delta,
    record_promotion_decision,
    record_promotion_report,
)

CUTOFF = "2026-12-10T00:00:00Z"
NOW = "2026-12-14T00:00:00Z"


def candidate(**overrides):
    record = {
        "candidate_id": "candidate-1",
        "field_name": "venue",
        "validator_outcome": "ACCEPT",
        "source_url": "https://example.com/fixture",
        "quoted_evidence": "Venue: Example Stadium",
        "retrieved_at_utc": "2026-12-01T00:00:00Z",
        "reviewer_status": "PENDING",
    }
    record.update(overrides)
    return record


def assess(**overrides):
    return assess_completion_promotion(candidate(**overrides), cutoff_utc=CUTOFF, now_utc=NOW)


def test_automated_venue_is_promotable():
    decision = assess()
    assert decision["category"] == "schedule"
    assert decision["field_name"] == "venue"
    assert decision["status"] == "PROMOTABLE"
    assert decision["promotable"] is True
    assert decision["blockers"] == []


def test_identity_requires_explicit_approval():
    decision = assess(field_name="canonical_fixture_id", identity_evidence="registry match")
    assert decision["status"] == "NEEDS_APPROVAL"
    assert decision["blockers"] == ["reviewer_approved"]


def test_approved_identity_is_promotable():
    decision = assess(
        field_name="canonical_fixture_id",
        identity_evidence="registry match",
        reviewer_status="APPROVED",
    )
    assert decision["status"] == "PROMOTABLE"


def test_evidence_after_cutoff_is_blocked():
    decision = assess(retrieved_at_utc="2026-12-11T00:00:00Z")
    assert decision["status"] == "BLOCKED"
    assert "evidence_before_cutoff" in decision["blockers"]


def test_unknown_field_has_no_gate():
    with pytest.raises(CompletionPromotionError, match="no promotion gate"):
        category_for("made_up_field")


def test_statistics_require_definition_and_fixture_verification():
    decision = assess(field_name="shots_on_target")
    assert decision["status"] == "BLOCKED"
    assert "metric_definition" in decision["blockers"]
    assert "fixture_verified" in decision["blockers"]


def test_availability_requires_known_fresh_status():
    decision = assess(field_name="player_status", status="out", freshness_hours=90)
    assert decision["status"] == "BLOCKED"
    assert "fresh_enough" in decision["blockers"]


def test_tactical_requires_formula_and_rules_versions():
    decision = assess(field_name="playing_style")
    assert decision["status"] == "BLOCKED"
    assert "formula_version" in decision["blockers"]
    assert "rules_version" in decision["blockers"]


def test_kickoff_conflict_needs_approval_and_resolution():
    decision = assess(field_name="kickoff_conflict", conflict_resolved=True)
    assert decision["status"] == "NEEDS_APPROVAL"


def test_decision_artifact_refuses_overwrite(tmp_path):
    decision = assess()
    path = record_promotion_decision(decision, tmp_path)
    assert record_promotion_decision(decision, tmp_path) == path
    tampered = dict(decision)
    tampered["status"] = "BLOCKED"
    with pytest.raises(FileExistsError):
        record_promotion_decision(tampered, tmp_path)


def test_promotion_report_shows_a_resolved_blocker():
    decision = assess()
    report = build_promotion_report(
        decision,
        applied=True,
        before_readiness={"status": "BLOCKED", "blockers": ["NO_CONFIRMED_XI"], "feature_eligible": False},
        after_readiness={"status": "LIMITED", "blockers": [], "feature_eligible": True},
    )
    assert report["readiness_changed"] is True
    assert report["reason"] == "readiness_changed"
    assert report["delta"]["resolved_blockers"] == ["NO_CONFIRMED_XI"]
    assert report["delta"]["before_status"] == "BLOCKED"
    assert report["delta"]["after_status"] == "LIMITED"


def test_promotion_report_is_honest_when_nothing_changed():
    decision = assess()
    readiness = {"status": "LIMITED", "blockers": ["few_matches"], "feature_eligible": True}
    report = build_promotion_report(
        decision, applied=True, before_readiness=readiness, after_readiness=readiness
    )
    assert report["readiness_changed"] is False
    assert report["reason"] == "no_readiness_change"
    assert report["delta"]["resolved_blockers"] == []


def test_promotion_report_without_after_evidence_is_not_a_success():
    decision = assess()
    report = build_promotion_report(
        decision,
        applied=True,
        before_readiness={"status": "BLOCKED", "blockers": ["NO_CONFIRMED_XI"]},
    )
    assert report["readiness_changed"] is False
    assert report["reason"] == "readiness_evidence_missing"


def test_not_applied_or_not_promotable_report_is_explicit():
    decision = assess()
    assert build_promotion_report(decision, applied=False)["reason"] == "not_applied"
    blocked = assess(retrieved_at_utc="2026-12-11T00:00:00Z")
    assert build_promotion_report(blocked, applied=True)["reason"] == "decision_not_promotable"


def test_readiness_delta_treats_unknown_as_unknown():
    delta = readiness_delta({"status": "UNKNOWN"}, {"status": "LIMITED", "blockers": []})
    assert delta["changed"] is True
    assert delta["before_status"] == "UNKNOWN"


def test_promotion_report_artifact_refuses_overwrite(tmp_path):
    report = build_promotion_report(
        assess(),
        applied=True,
        before_readiness={"status": "BLOCKED", "blockers": ["NO_CONFIRMED_XI"]},
        after_readiness={"status": "LIMITED", "blockers": []},
    )
    path = record_promotion_report(report, tmp_path)
    assert record_promotion_report(report, tmp_path) == path
    path.write_text("{}\n", encoding="utf-8")
    with pytest.raises(FileExistsError):
        record_promotion_report(report, tmp_path)
