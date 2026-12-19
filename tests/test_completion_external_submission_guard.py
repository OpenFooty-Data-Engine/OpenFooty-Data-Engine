"""Regression tests for the external CSV submission evidence boundary.

A manual CSV submission is untrusted input. It must not be able to declare its
own validation or verification and reach canonical promotion. The internal
candidate path must keep its existing behaviour.
"""
from __future__ import annotations

from openfooty.completion_promotion import (
    EXTERNAL_SUBMISSION_SOURCE,
    assess_completion_promotion,
)
from openfooty.completion_promotion_controller import (
    apply_completion_promotion,
    evaluate_completion_promotion,
)
from openfooty.csv_store import CsvStore
from openfooty.schemas import SCHEMAS

CUTOFF = "2026-12-10T00:00:00Z"
NOW = "2026-12-14T00:00:00Z"


def _external(**overrides):
    candidate = {
        "candidate_id": "external-1",
        "dataset": "fixtures",
        "entity_key": "openfootball:fixture:1",
        "field_name": "venue",
        "proposed_value": "Example Stadium",
        "source_url": "https://www.premierleague.com/fixtures/1",
        "quoted_evidence": "Venue: Example Stadium",
        "retrieved_at_utc": "2026-12-01T00:00:00Z",
        "confidence": 0.9,
        "model_id": "manual-ai",
        "prompt_sha256": "a" * 64,
        "response_sha256": "b" * 64,
        "submission_source": EXTERNAL_SUBMISSION_SOURCE,
        "evidence_id": "EV001",
        "validator_outcome": "ACCEPT",
    }
    candidate.update(overrides)
    return candidate


def _fixture_row(**overrides):
    row = {column: "" for column in SCHEMAS["fixtures"]}
    row.update({
        "fixture_id": "openfootball:fixture:1",
        "competition_id": "eng-premier-league",
        "season_id": "eng-premier-league:2026-27",
        "home_team_id": "home",
        "away_team_id": "away",
        "kickoff_date": "2026-12-20",
        "status": "scheduled",
        "source_id": "openfootball",
        "source_url": "https://github.com/openfootball",
        "retrieved_at_utc": "2026-12-15T00:00:00Z",
        "parser_version": "openfootball-v1",
        "source_record_id": "1",
    })
    row.update(overrides)
    return row


def test_external_self_certified_accept_is_blocked():
    # Declared ACCEPT, but the host is not allowlisted and the quote does not
    # contain the value. Re-validation must override the declaration.
    decision = assess_completion_promotion(
        _external(
            source_url="https://attacker.example/not-official",
            quoted_evidence="This page says nothing relevant.",
        ),
        cutoff_utc=CUTOFF,
        now_utc=NOW,
    )
    assert decision["status"] == "BLOCKED"
    assert decision["promotable"] is False
    assert "validator_accepted" in decision["blockers"]


def test_external_submission_requires_engine_evidence_id():
    decision = assess_completion_promotion(
        _external(evidence_id=""),
        cutoff_utc=CUTOFF,
        now_utc=NOW,
    )
    assert decision["status"] == "BLOCKED"
    assert "external_evidence_id" in decision["blockers"]


def test_external_submission_with_supported_evidence_is_promotable():
    decision = assess_completion_promotion(_external(), cutoff_utc=CUTOFF, now_utc=NOW)
    assert decision["status"] == "PROMOTABLE"
    assert decision["blockers"] == []


def test_internal_candidate_path_is_unchanged():
    # The internal path is produced by the engine validator, so a declared
    # ACCEPT remains sufficient there. This guards against a behavioural change.
    internal = {
        "candidate_id": "candidate-1",
        "field_name": "venue",
        "validator_outcome": "ACCEPT",
        "source_url": "https://example.com/fixture",
        "quoted_evidence": "Venue: Example Stadium",
        "retrieved_at_utc": "2026-12-01T00:00:00Z",
        "reviewer_status": "PENDING",
    }
    decision = assess_completion_promotion(internal, cutoff_utc=CUTOFF, now_utc=NOW)
    assert decision["status"] == "PROMOTABLE"


def test_external_self_attested_verification_is_blocked_by_controller():
    candidate = _external()
    decision = evaluate_completion_promotion(
        candidate,
        cutoff_utc=CUTOFF,
        evidence_verification={"status": "VERIFIED"},
        now_utc=NOW,
    )
    assert decision["status"] == "BLOCKED"
    assert "EXTERNAL_VERIFICATION_NOT_ENGINE_ISSUED" in decision["blockers"]
    assert decision["stage"] != "PROMOTION_READY"


def test_external_engine_verified_candidate_is_promotable():
    candidate = _external()
    decision = evaluate_completion_promotion(
        candidate,
        cutoff_utc=CUTOFF,
        evidence_verification={"status": "VERIFIED", "verified_by": "engine"},
        now_utc=NOW,
    )
    assert decision["status"] == "PROMOTABLE"
    assert decision["stage"] == "PROMOTION_READY"


def test_unsupported_external_claim_cannot_reach_canonical(tmp_path):
    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [_fixture_row()])
    candidate = _external(
        proposed_value="Fake Stadium",
        source_url="https://attacker.example/not-official",
        quoted_evidence="This page says nothing relevant.",
    )
    decision = evaluate_completion_promotion(
        candidate,
        cutoff_utc=CUTOFF,
        evidence_verification={"status": "VERIFIED", "verified_by": "engine"},
        now_utc=NOW,
    )
    result = apply_completion_promotion(
        decision,
        candidate,
        store,
        promotion_dir=tmp_path / "promotions",
        expected_previous="",
        now_utc=NOW,
    )
    assert result["status"] == "NOT_APPLIED"
    assert store.read("fixtures")[0]["venue"] == ""
