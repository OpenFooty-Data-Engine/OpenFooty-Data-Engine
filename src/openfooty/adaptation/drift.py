"""Feature-distribution drift detection (Population Stability Index).

Compares a reference distribution (the frozen training era) with a current
window (recent forecast-time input distribution) and classifies drift into
``ok`` / ``warning`` / ``alarm`` levels with default PSI thresholds. Purely
diagnostic: an alarm only affects retraining eligibility, never the live model.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

PSI_OK = 0.1
PSI_WARNING = 0.25


def psi_score(
    reference: Sequence[float],
    current: Sequence[float],
    bins: int = 10,
) -> dict[str, Any]:
    """Population Stability Index between two score distributions.

    Bins are fixed to the reference distribution's quantiles so the comparison
    is stable when the current distribution shifts; empty joint bins collapse
    to a single floor bucket but are reported transparently.
    """
    if not reference or not current:
        raise ValueError("reference and current must be non-empty sequences")
    if isinstance(bins, bool) or not isinstance(bins, int) or bins < 2:
        raise ValueError("bins must be an integer >= 2")
    if len(reference) < bins:
        bins = len(reference)

    ordered = sorted(reference)
    edges = []
    for index in range(1, bins):
        quantile = index / bins
        position = quantile * (len(ordered) - 1)
        lower = int(math.floor(position))
        upper = int(math.ceil(position))
        value = (
            ordered[lower]
            if lower == upper
            else (ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower))
        )
        edges.append(value)
    edges = sorted(set(edges))
    edges = edges[1:-1] if len(edges) > 1 else edges  # deduplicate ties

    def _binned(values: Sequence[float]) -> list[int]:
        counts = [0] * (len(edges) + 1)
        for value in values:
            index = 0
            for edge in edges:
                if value >= edge:
                    index += 1
                else:
                    break
            counts[index] += 1
        return counts

    ref_bins = _binned(reference)
    cur_bins = _binned(current)
    ref_total = len(reference)
    cur_total = len(current)

    psi = 0.0
    merged: list[dict[str, Any]] = []
    floor = 1e-6
    for index in range(len(edges) + 1):
        ref_rate = max(ref_bins[index] / ref_total, floor)
        cur_rate = max(cur_bins[index] / cur_total, floor)
        psi += (cur_rate - ref_rate) * math.log(cur_rate / ref_rate)
        merged.append(
            {
                "bin_index": index,
                "reference_count": ref_bins[index],
                "reference_rate": ref_bins[index] / ref_total,
                "current_count": cur_bins[index],
                "current_rate": cur_bins[index] / cur_total,
                "psi_share": (cur_rate - ref_rate) * math.log(cur_rate / ref_rate),
            }
        )

    return {
        "method": "population_stability_index",
        "psi": psi,
        "bins": len(edges) + 1,
        "bucket_counts": merged,
    }


def categorical_shift(
    reference_counts: Mapping[str, int],
    current_counts: Mapping[str, int],
) -> dict[str, Any]:
    """Frequency shift for categorical features (bounded KL divergence)."""
    if not reference_counts or not current_counts:
        raise ValueError("reference_counts and current_counts must be non-empty")
    keys = sorted(set(reference_counts) | set(current_counts))
    ref_total = max(sum(reference_counts.values()), 1)
    cur_total = max(sum(current_counts.values()), 1)
    floor = 1e-6
    divergence = 0.0
    per_key: dict[str, dict[str, Any]] = {}
    for key in keys:
        ref_rate = max(reference_counts.get(key, 0) / ref_total, floor)
        cur_rate = max(current_counts.get(key, 0) / cur_total, floor)
        contribution = cur_rate * math.log(cur_rate / ref_rate)
        divergence += contribution
        per_key[key] = {
            "reference_rate": reference_counts.get(key, 0) / ref_total,
            "current_rate": current_counts.get(key, 0) / cur_total,
            "shift": cur_rate - ref_rate,
        }
    return {
        "method": "bounded_kl_frequency_shift",
        "divergence": divergence,
        "per_key": per_key,
    }


def assess_drift(
    reference: Sequence[float],
    current: Sequence[float],
    *,
    feature: str,
    bins: int = 10,
    warning_threshold: float = PSI_WARNING,
    alarm_threshold: float = 1.0,
    warning_threshold_name: str = "warning",
    alarm_threshold_name: str = "alarm",
) -> dict[str, Any]:
    """Classify PSI drift for one feature into a discrete alert level.

    ``ok`` below the warning threshold, ``warning`` between the warning and
    alarm thresholds, ``alarm`` at/above the alarm threshold. Thresholds are
    passed in by the caller so they can be pre-registered per deployment.
    """
    if isinstance(warning_threshold, bool) or not isinstance(warning_threshold, (int, float)):
        raise ValueError("warning_threshold must be numeric")
    if isinstance(alarm_threshold, bool) or not isinstance(alarm_threshold, (int, float)):
        raise ValueError("alarm_threshold must be numeric")
    if alarm_threshold < warning_threshold:
        raise ValueError("alarm_threshold must be >= warning_threshold")
    score = psi_score(reference, current, bins=bins)
    psi = score["psi"]
    if psi >= alarm_threshold:
        level = "alarm"
    elif psi >= warning_threshold:
        level = "warning"
    else:
        level = "ok"
    return {
        "feature": feature,
        "psi": psi,
        "level": level,
        "warning_threshold": warning_threshold,
        "alarm_threshold": alarm_threshold,
        "bins": score["bins"],
        "action": "none",  # drift never mutates production by itself
    }
