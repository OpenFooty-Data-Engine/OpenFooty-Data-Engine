"""Retraining eligibility decision for the experimental adaptive-learning loop.

Combines drift, data-quality, degradation and validation-protocol signals into
a single eligibility decision. The decision is advisory: returning ``eligible``
never causes a model to be retrained, activated or promoted. Only an operator
can start a retraining round, and any result still has to pass the independent
chronological validation gate before promotion.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

DEFAULT_MIN_EVALUATED_FIXTURES = 30


def evaluate_retraining_eligibility(
    *,
    drift_signals: Mapping[str, Mapping[str, Any]],
    degradation: Mapping[str, Any],
    data_quality: Mapping[str, Any],
    evaluated_fixture_count: int,
    independent_protocol_eligible: bool,
    min_fixtures: int = DEFAULT_MIN_EVALUATED_FIXTURES,
    require_drift_warning: bool = True,
) -> dict[str, Any]:
    """Compute a retraining eligibility decision from monitoring signals.

    Rules (all configurable, none silently bypassed):
    - at least ``min_fixtures`` evaluated fixtures with resolved outcomes;
    - an untouched independent validation window must be available so any
      retrained candidate can be gated without reusing development evidence;
    - at most warning-level drift (an alarm blocks retraining until reviewed);
    - no active degradation alert;
    - no sustained data-quality alert (e.g. blocked-fraction above threshold).
    """
    if not isinstance(min_fixtures, int) or min_fixtures < 1:
        raise ValueError("min_fixtures must be an integer >= 1")

    reasons: list[str] = []
    eligible = True

    if evaluated_fixture_count < min_fixtures:
        eligible = False
        reasons.append(f"sample_size:{evaluated_fixture_count}<{min_fixtures}")
    if not independent_protocol_eligible:
        eligible = False
        reasons.append("no_independent_validation_window")

    drift_alarm = any(signal.get("level") == "alarm" for signal in drift_signals.values())
    drift_warning = any(
        signal.get("level") in {"warning", "alarm"} for signal in drift_signals.values()
    )
    if drift_alarm:
        eligible = False
        reasons.append("drift_alarm")
    if require_drift_warning and drift_warning and not drift_alarm:
        eligible = False
        reasons.append("drift_review_required")

    if (degradation or {}).get("level") == "degraded":
        eligible = False
        reasons.append("degradation_alert")

    sustained_quality_alert = bool((data_quality or {}).get("alerts"))
    if sustained_quality_alert:
        eligible = False
        reasons.append("data_quality_alert")

    return {
        "eligible": eligible,
        "sample_size": evaluated_fixture_count,
        "drift_alarm": drift_alarm,
        "drift_warning": drift_warning,
        "degradation_level": (degradation or {}).get("level"),
        "data_quality_alert_count": len((data_quality or {}).get("alerts") or []),
        "reasons": reasons,
        "action_required": "operator_decision",
        "auto_activated": False,
    }
