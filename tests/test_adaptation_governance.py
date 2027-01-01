import pytest

from openfooty.adaptation.governance import (
    ChallengerRegistry,
    ChallengerSpec,
    promotion_gate,
    rollback_criteria,
)
from openfooty.adaptation.retraining import evaluate_retraining_eligibility


def test_challenger_registry_register_and_list():
    registry = ChallengerRegistry()
    registry.register(ChallengerSpec(id="c1", version="1", description="opp-adjusted form"))
    assert registry.list()[0]["id"] == "c1"
    assert registry.list()[0]["status"] == "registered"


def test_challenger_registry_duplicate_rejected():
    registry = ChallengerRegistry()
    registry.register(ChallengerSpec(id="c1", version="1", description="x"))
    with pytest.raises(ValueError, match="already registered"):
        registry.register(ChallengerSpec(id="c1", version="1", description="y"))


def test_challenger_requires_approval_for_promotion():
    registry = ChallengerRegistry()
    registry.register(ChallengerSpec(id="c1", version="1", description="x"))
    registry.transition("c1", "validating")
    registry.transition("c1", "awaiting_approval")
    with pytest.raises(PermissionError, match="operator approval"):
        registry.transition("c1", "approved")
    registry.transition("c1", "approved", operator_approved=True)
    assert registry.get("c1").status == "approved"


def test_promotion_gate_rejects_worse_candidate():
    baseline = {"brier_score": 0.40, "log_loss": 1.10, "ece": 0.04}
    challenger = {"brier_score": 0.42, "log_loss": 1.12, "ece": 0.05}
    result = promotion_gate(baseline, challenger)
    assert result["passed"] is False
    assert result["decision"] == "retain_baseline"


def test_promotion_gate_passes_better_candidate():
    baseline = {"brier_score": 0.40, "log_loss": 1.10, "ece": 0.04}
    challenger = {"brier_score": 0.38, "log_loss": 1.08, "ece": 0.03}
    result = promotion_gate(baseline, challenger)
    assert result["passed"] is True
    assert result["decision"] == "candidate_promotable_pending_operator_approval"


def test_promotion_gate_tie_resolves_to_baseline():
    baseline = {"brier_score": 0.40, "log_loss": 1.10, "ece": 0.04}
    result = promotion_gate(baseline, dict(baseline))
    assert result["passed"] is False
    assert result["tie_resolves_to_baseline"] is True


def test_promotion_gate_requires_all_metrics():
    with pytest.raises(ValueError, match="Gate metrics missing"):
        promotion_gate({"brier_score": 0.4}, {"brier_score": 0.4})


def test_retraining_eligibility_requires_sample_and_protocol():
    decision = evaluate_retraining_eligibility(
        drift_signals={},
        degradation={"level": "ok"},
        data_quality={"alerts": []},
        evaluated_fixture_count=10,
        independent_protocol_eligible=True,
    )
    assert decision["eligible"] is False
    assert any("sample_size" in reason for reason in decision["reasons"])
    assert decision["auto_activated"] is False


def test_retraining_eligibility_requires_independent_window():
    decision = evaluate_retraining_eligibility(
        drift_signals={},
        degradation={"level": "ok"},
        data_quality={"alerts": []},
        evaluated_fixture_count=100,
        independent_protocol_eligible=False,
    )
    assert decision["eligible"] is False
    assert "no_independent_validation_window" in decision["reasons"]


def test_retraining_eligibility_blocks_on_drift_alarm():
    decision = evaluate_retraining_eligibility(
        drift_signals={"tactical_analysis": {"level": "alarm"}},
        degradation={"level": "ok"},
        data_quality={"alerts": []},
        evaluated_fixture_count=100,
        independent_protocol_eligible=True,
    )
    assert decision["eligible"] is False
    assert "drift_alarm" in decision["reasons"]


def test_retraining_eligibility_blocks_on_degradation():
    decision = evaluate_retraining_eligibility(
        drift_signals={},
        degradation={"level": "degraded"},
        data_quality={"alerts": []},
        evaluated_fixture_count=100,
        independent_protocol_eligible=True,
    )
    assert decision["eligible"] is False
    assert "degradation_alert" in decision["reasons"]


def test_retraining_eligibility_fully_satisfied():
    decision = evaluate_retraining_eligibility(
        drift_signals={"recent_form": {"level": "ok"}},
        degradation={"level": "ok"},
        data_quality={"alerts": []},
        evaluated_fixture_count=120,
        independent_protocol_eligible=True,
        require_drift_warning=False,
    )
    assert decision["eligible"] is True
    assert decision["action_required"] == "operator_decision"


def test_retraining_eligibility_drift_warning_default():
    decision = evaluate_retraining_eligibility(
        drift_signals={"recent_form": {"level": "warning"}},
        degradation={"level": "ok"},
        data_quality={"alerts": []},
        evaluated_fixture_count=120,
        independent_protocol_eligible=True,
    )
    assert decision["eligible"] is False
    assert "drift_review_required" in decision["reasons"]


def test_rollback_criteria_returns_explicit_targets():
    criteria = rollback_criteria("openfooty-weighted-model-scoring-v1")
    assert criteria["rollback_target"] == "openfooty-weighted-model-scoring-v1"
    assert criteria["criteria"]


def test_governance_never_activates():
    registry = ChallengerRegistry()
    registry.register(ChallengerSpec(id="c1", version="1", description="x"))
    assert all(s["status"] != "approved" for s in registry.list())
    registry.transition("c1", "approved", operator_approved=True)
    # Even an approved challenger is just recorded; nothing in this module runs it.
    assert registry.get("c1").status == "approved"
