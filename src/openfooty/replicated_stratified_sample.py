"""Replicated, direct stratified fixture sampling for Layer 9.

This module is deliberately separate from the historical two-stage sampler.
It never edits historical manifests. Sample sizes must be frozen explicitly
before selection; singleton strata are censused automatically.
"""
from __future__ import annotations

import math
import random
from collections import defaultdict
from statistics import variance
from typing import Any, Mapping, Sequence


def draw_replicated_stratified_sample(
    frame: Sequence[Mapping[str, Any]],
    *,
    seed: int,
    sample_sizes: Mapping[str, int],
) -> dict[str, Any]:
    """Draw SRSWOR directly from each stratum with known first-order pi.

    Required frame keys: event_id, stratum. sample_sizes is a pre-frozen
    allocation for non-singleton strata. Singleton strata are always census.
    """
    strata: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    seen: set[str] = set()
    for row in frame:
        if "event_id" not in row or "stratum" not in row:
            raise ValueError("Every frame row requires event_id and stratum")
        if row["event_id"] is None or row["stratum"] is None:
            raise ValueError("event_id and stratum must be non-null")
        event_id = str(row["event_id"]).strip()
        stratum = str(row["stratum"]).strip()
        if not event_id or not stratum:
            raise ValueError("event_id and stratum must be non-empty")
        if event_id in seen:
            raise ValueError(f"Duplicate event_id: {event_id}")
        seen.add(event_id)
        strata[stratum].append(row)

    unknown = set(sample_sizes) - set(strata)
    if unknown:
        raise ValueError(f"Allocation contains unknown strata: {sorted(unknown)}")

    rng = random.Random(seed)
    selected: list[dict[str, Any]] = []
    allocation: dict[str, dict[str, int]] = {}
    for stratum in sorted(strata):
        population = sorted(strata[stratum], key=lambda x: str(x["event_id"]))
        N_h = len(population)
        if N_h == 1:
            n_h = 1
        else:
            if stratum not in sample_sizes:
                raise ValueError(f"Missing frozen sample size for stratum {stratum}")
            n_h = sample_sizes[stratum]
            if isinstance(n_h, bool) or not isinstance(n_h, int):
                raise ValueError(f"Sample size for {stratum} must be an integer")
            if n_h < 2 or n_h > N_h:
                raise ValueError(f"Sample size for {stratum} must be in [2, {N_h}]")
        chosen = rng.sample(population, n_h)
        pi_h = n_h / N_h
        for row in sorted(chosen, key=lambda x: str(x["event_id"])):
            item = dict(row)
            item.update({
                "inclusion_probability": pi_h,
                "design_weight": 1.0 / pi_h,
                "stratum_population_size": N_h,
                "stratum_sample_size": n_h,
                "sampling_method": "direct_stratified_srswor",
            })
            selected.append(item)
        allocation[stratum] = {"population": N_h, "sample": n_h}
    return {
        "seed": seed,
        "frame_event_count": len(frame),
        "sample_event_count": len(selected),
        "strata_count": len(strata),
        "allocation": allocation,
        "sample": selected,
    }


def estimate_field_category_proportion(
    design: Mapping[str, Any],
    outcomes: Mapping[str, str | None],
    *,
    category: str,
    confidence_z: float = 1.959963984540054,
) -> dict[str, Any]:
    """Estimate a category proportion and stratified-SRSWOR variance.

    All sampled fixtures must have an adjudicated value for the field.
    Missing/unchecked values cause an explicit NOT_ESTIMABLE result rather
    than silently changing the denominator or assuming random nonresponse.
    """
    sample = design["sample"]
    if not sample:
        raise ValueError("Cannot estimate from an empty sample")
    missing = sorted(
        str(row["event_id"])
        for row in sample
        if str(row["event_id"]) not in outcomes
        or outcomes[str(row["event_id"])] is None
    )
    if missing:
        return {
            "status": "NOT_ESTIMABLE_INCOMPLETE_VERIFICATION",
            "category": category,
            "sampled_fixture_count": len(sample),
            "adjudicated_fixture_count": len(sample) - len(missing),
            "missing_event_ids": missing,
            "estimate": None,
            "variance": None,
            "standard_error": None,
            "confidence_interval_95": None,
        }

    by_stratum: dict[str, list[int]] = defaultdict(list)
    populations: dict[str, int] = {}
    samples: dict[str, int] = {}
    for row in sample:
        h = str(row.get("stratum_id", row["stratum"]))
        by_stratum[h].append(int(outcomes[str(row["event_id"])] == category))
        populations[h] = int(row["stratum_population_size"])
        samples[h] = int(row["stratum_sample_size"])

    total_N = sum(populations.values())
    estimate = 0.0
    total_variance = 0.0
    for h, values in by_stratum.items():
        N_h, n_h = populations[h], samples[h]
        W_h = N_h / total_N
        estimate += W_h * (sum(values) / n_h)
        if n_h < N_h:
            if n_h < 2:
                return {
                    "status": "NOT_ESTIMABLE_SINGLETON_NONCENSUS",
                    "category": category,
                    "estimate": None,
                    "variance": None,
                    "standard_error": None,
                    "confidence_interval_95": None,
                }
            s2_h = variance(values)
            total_variance += (W_h ** 2) * (1 - n_h / N_h) * s2_h / n_h

    se = math.sqrt(max(0.0, total_variance))
    # A zero plug-in variance in a small sample is not evidence of certainty.
    # Keep the design variance visible, but suppress a degenerate CI. The
    # normal approximation is also withheld until at least 30 observations.
    ci_supported = len(sample) >= 30 and se > 0.0
    ci = None
    if ci_supported:
        ci = [
            max(0.0, estimate - confidence_z * se),
            min(1.0, estimate + confidence_z * se),
        ]
    return {
        "status": "ESTIMABLE",
        "category": category,
        "population_fixture_count": total_N,
        "sampled_fixture_count": len(sample),
        "adjudicated_fixture_count": len(sample),
        "estimate": estimate,
        "variance": total_variance,
        "standard_error": se,
        "confidence_interval_95": ci,
        "confidence_interval_status": (
            "APPROXIMATE_NORMAL_CI" if ci_supported
            else "NOT_REPORTED_SMALL_SAMPLE_OR_ZERO_ESTIMATED_VARIANCE"
        ),
        "confidence_interval_method": "normal_approximation_95_percent",
        "variance_method": "stratified_srswor_with_finite_population_correction",
    }
