"""Challenger-model governance, promotion gate and rollback criteria.

This module models the lifecycle of an experimental challenger (a candidate
weight variant / calibration mapping) inside an isolated registry. Nothing here
activates a model: a challenger is written down, validated, and — only with an
explicit operator approval flag after passing the pre-registered gate — marked
``approved``. ``approved`` still requires a separate deployment action outside
this module.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

# Pre-registered promotion thresholds from the Phase-4 validation protocol.
DEFAULT_GATE = {
    "delta_brier_max": -0.005,  # challenger brier must be >= 0.005 better
    "delta_log_loss_max": -0.005,
    "delta_ece_max": 0.00,
}


@dataclass(frozen=True)
class ChallengerSpec:
    id: str
    version: str
    description: str
    weight_config_id: str | None = None
    calibration_transform: str | None = None
    created_utc: str = field(
        default_factory=lambda: (
            datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
        )
    )
    status: str = "registered"


class ChallengerRegistry:
    """Far-from-production registry of experimental candidates."""

    def __init__(self) -> None:
        self._challengers: dict[str, ChallengerSpec] = {}

    def register(self, spec: ChallengerSpec) -> None:
        if not spec.id or not spec.version:
            raise ValueError("Challenger id and version are required")
        if spec.id in self._challengers:
            raise ValueError(f"Challenger already registered: {spec.id}")
        self._challengers[spec.id] = spec

    def get(self, challenger_id: str) -> ChallengerSpec | None:
        return self._challengers.get(challenger_id)

    def list(self) -> list[dict[str, Any]]:
        return [
            {
                "id": spec.id,
                "version": spec.version,
                "status": spec.status,
                "description": spec.description,
            }
            for spec in self._challengers.values()
        ]

    def transition(
        self, challenger_id: str, target_status: str, *, operator_approved: bool = False
    ) -> None:
        if challenger_id not in self._challengers:
            raise ValueError(f"Unknown challenger: {challenger_id}")
        current = self._challengers[challenger_id]
        if target_status not in {"validating", "awaiting_approval", "approved"}:
            raise ValueError(f"Unknown target status: {target_status}")
        if target_status == "approved" and not operator_approved:
            raise PermissionError("Challenger promotion requires operator approval")
        self._challengers[challenger_id] = ChallengerSpec(
            id=current.id,
            version=current.version,
            description=current.description,
            weight_config_id=current.weight_config_id,
            calibration_transform=current.calibration_transform,
            created_utc=current.created_utc,
            status=target_status,
        )


def promotion_gate(
    baseline: Mapping[str, float],
    challenger: Mapping[str, float],
    *,
    thresholds: Mapping[str, float] | None = None,
    bootstrap_deltas: Mapping[str, Mapping[str, float]] | None = None,
) -> dict[str, Any]:
    """Apply the pre-registered comparison gate to a challenger.

    The gate requires the challenger to be better (lower) than the frozen V1
    baseline on Brier and log loss by the configured deltas, and no worse on
    ECE. ``bootstrap_deltas``, when supplied, must contain matching confidence
    intervals so the caller can attach statistical uncertainty (the decision
    still uses the point deltas; the interval is reported as evidence).
    """
    thresholds = dict(DEFAULT_GATE if thresholds is None else thresholds)
    required = {"brier_score", "log_loss", "ece"}
    missing = required - (set(challenger) | set(baseline))
    if missing:
        raise ValueError(f"Gate metrics missing: {sorted(missing)}")

    delta_brier = float(challenger["brier_score"]) - float(baseline["brier_score"])
    delta_log = float(challenger["log_loss"]) - float(baseline["log_loss"])
    delta_ece = float(challenger["ece"]) - float(baseline["ece"])

    results = {
        "delta_brier": {
            "challenger_minus_baseline": delta_brier,
            "threshold": thresholds["delta_brier_max"],
            "pass": delta_brier <= thresholds["delta_brier_max"],
        },
        "delta_log_loss": {
            "challenger_minus_baseline": delta_log,
            "threshold": thresholds["delta_log_loss_max"],
            "pass": delta_log <= thresholds["delta_log_loss_max"],
        },
        "delta_ece": {
            "challenger_minus_baseline": delta_ece,
            "threshold": thresholds["delta_ece_max"],
            "pass": delta_ece <= thresholds["delta_ece_max"],
        },
    }
    passed = all(criterion["pass"] for criterion in results.values())
    return {
        "passed": passed,
        "criteria": results,
        "tie_resolves_to_baseline": True,
        "bootstrap_deltas": dict(bootstrap_deltas or {}),
        "decision": "retain_baseline"
        if not passed
        else "candidate_promotable_pending_operator_approval",
    }


def rollback_criteria(model_version: str) -> dict[str, Any]:
    """Return the explicit rollback criteria for a production model version."""
    return {
        "model_version": model_version,
        "rollback_target": "openfooty-weighted-model-scoring-v1",
        "criteria": [
            "published_brier_exceeds_alert_threshold_for_consecutive_windows",
            "published_accuracy_drops_below_prior_baseline",
            "evidence_ingestion_or_validation_regression",
            "operator_initiated_incident_rollback",
        ],
        "rollback_path": "redeploy_prior_versioned_artifact",
    }
