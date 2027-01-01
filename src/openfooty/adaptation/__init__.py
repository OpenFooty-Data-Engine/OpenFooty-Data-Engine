"""Isolated, read-only experimental adaptive-learning framework.

Every module in this package is diagnostic by design: it computes drift,
data-quality and performance-degradation signals and eligibility decisions, but
it can never activate a model, change weights or touch production storage. Any
candidate needs an operator-approved promotion gate (see ``governance.py``).
"""

from openfooty.adaptation.degradation import (
    assess_degradation,
    ewma,
    rolling_window_metrics,
)
from openfooty.adaptation.drift import assess_drift, psi_score
from openfooty.adaptation.governance import (
    ChallengerRegistry,
    ChallengerSpec,
    promotion_gate,
    rollback_criteria,
)
from openfooty.adaptation.monitoring import coverage_trend
from openfooty.adaptation.retraining import evaluate_retraining_eligibility

__all__ = [
    "assess_drift",
    "psi_score",
    "ewma",
    "rolling_window_metrics",
    "assess_degradation",
    "coverage_trend",
    "evaluate_retraining_eligibility",
    "ChallengerRegistry",
    "ChallengerSpec",
    "promotion_gate",
    "rollback_criteria",
]
