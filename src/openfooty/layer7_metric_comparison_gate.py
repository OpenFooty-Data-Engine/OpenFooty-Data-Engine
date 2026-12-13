"""Fail-closed comparison gate for provider and official football metrics.

This module is diagnostic only. It does not approve mappings, create canonical features,
or enable model use. A comparison is evaluated only after a reviewer supplies an
explicit, evidence-backed equivalence mapping with matching scope metadata.

Metric definitions, units, and provider-native raw lineage are preserved. No unit
conversion, period inference, group inference, side swapping, denominator inference
or missing-value imputation is performed. Incomparable metrics and missing statistics
are explicitly marked and not coerced.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

APPROVED = "APPROVED_EQUIVALENT"
CONFLICT_STATUSES = {"CONFLICT", "CONFLICTING", "DISAGREEMENT"}


def _number(value: Any) -> Decimal | None:
    """Convert a finite numeric scalar to Decimal; booleans and missing values are invalid."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return number if number.is_finite() else None


def _result(status: str, reason: str, **details: Any) -> dict[str, Any]:
    return {
        "status": status,
        "reason": reason,
        "model_eligible": False,
        **details,
    }


def compare_metric_observations(
    provider: Mapping[str, Any],
    official: Mapping[str, Any],
    mapping: Mapping[str, Any],
    *,
    existing_status: str | None = None,
) -> dict[str, Any]:
    """Compare two metric observations only under an explicit approved mapping.

    The mapping must identify both native keys, exact periods/groups/units/kinds,
    home-away orientation, a semantic definition and evidence references. Ratio
    metrics additionally require an explicit denominator-equivalence decision and
    populated numerator/denominator values on both sides.

    No unit conversion, period inference, group inference, side swapping, denominator
    inference or missing-value imputation is performed.
    """
    if mapping.get("decision_status") != APPROVED:
        return _result(
            "SEMANTIC_UNRESOLVED",
            "No reviewer-approved semantic equivalence mapping was supplied.",
        )

    evidence_refs = mapping.get("evidence_refs")
    if (
        not isinstance(evidence_refs, list)
        or not evidence_refs
        or not all(isinstance(ref, str) and ref.strip() for ref in evidence_refs)
        or not str(mapping.get("semantic_definition") or "").strip()
    ):
        return _result(
            "SEMANTIC_UNRESOLVED",
            "An approved mapping requires a semantic definition and non-empty evidence references.",
        )

    required = (
        "provider_metric_key",
        "official_metric_key",
        "provider_period",
        "official_period",
        "provider_group_key",
        "official_group_key",
        "provider_unit",
        "official_unit",
        "provider_kind",
        "official_kind",
        "provider_side_order",
        "official_side_order",
    )
    missing = [key for key in required if key not in mapping or mapping[key] is None]
    if missing:
        return _result(
            "MAPPING_INCOMPLETE",
            "The equivalence mapping omits required scope fields.",
            missing_mapping_fields=missing,
        )

    if provider.get("metric_key") != mapping["provider_metric_key"]:
        return _result("METRIC_KEY_MISMATCH", "Provider metric key does not match the mapping.")
    if official.get("metric_key") != mapping["official_metric_key"]:
        return _result("METRIC_KEY_MISMATCH", "Official metric key does not match the mapping.")

    scope_pairs = (
        ("period", provider.get("period"), mapping["provider_period"], official.get("period"), mapping["official_period"]),
        ("group_key", provider.get("group_key"), mapping["provider_group_key"], official.get("group_key"), mapping["official_group_key"]),
    )
    for field, provider_value, provider_expected, official_value, official_expected in scope_pairs:
        if provider_value != provider_expected or official_value != official_expected:
            return _result(
                "SCOPE_MISMATCH",
                f"Provider or official {field} does not match the approved mapping.",
                scope_field=field,
            )

    if provider.get("unit") != mapping["provider_unit"] or official.get("unit") != mapping["official_unit"]:
        return _result("UNIT_MISMATCH", "Observed units do not match the approved mapping.")

    if (
        mapping["provider_side_order"] != "home_away"
        or mapping["official_side_order"] != "home_away"
        or provider.get("side_order") != mapping["provider_side_order"]
        or official.get("side_order") != mapping["official_side_order"]
    ):
        return _result(
            "SIDE_ORIENTATION_MISMATCH",
            "Only explicitly aligned home-away observations are supported; no side swapping is inferred.",
        )

    kind = str(mapping["provider_kind"])
    if kind != str(mapping["official_kind"]):
        return _result("KIND_MISMATCH", "Provider and official metric kinds differ.")

    if existing_status and existing_status.upper() in CONFLICT_STATUSES:
        return _result(
            "CONFLICT_PRESERVED",
            "The original comparison is marked conflicting and must remain unresolved.",
        )

    provider_home = provider.get("home") if isinstance(provider.get("home"), Mapping) else {}
    provider_away = provider.get("away") if isinstance(provider.get("away"), Mapping) else {}
    official_home = official.get("home") if isinstance(official.get("home"), Mapping) else {}
    official_away = official.get("away") if isinstance(official.get("away"), Mapping) else {}

    provider_values = (_number(provider_home.get("value")), _number(provider_away.get("value")))
    official_values = (_number(official_home.get("value")), _number(official_away.get("value")))
    if any(value is None for value in (*provider_values, *official_values)):
        return _result("MISSING_VALUE", "A home or away metric value is missing or non-numeric.")

    if kind == "ratio":
        if mapping.get("denominator_equivalence_status") != APPROVED:
            return _result(
                "DENOMINATOR_UNRESOLVED",
                "Ratio comparison requires a separate approved denominator-equivalence decision.",
            )
        provider_definition = str(mapping.get("provider_denominator_definition") or "").strip()
        official_definition = str(mapping.get("official_denominator_definition") or "").strip()
        denominator_refs = mapping.get("denominator_evidence_refs")
        if (
            not provider_definition
            or not official_definition
            or not isinstance(denominator_refs, list)
            or not denominator_refs
            or not all(isinstance(ref, str) and ref.strip() for ref in denominator_refs)
        ):
            return _result(
                "DENOMINATOR_UNRESOLVED",
                "Ratio comparison requires both denominator definitions and evidence references.",
            )
        if (
            provider.get("denominator_definition") != provider_definition
            or official.get("denominator_definition") != official_definition
        ):
            return _result(
                "DENOMINATOR_MISMATCH",
                "Observed ratio denominator definitions do not match the approved mapping.",
            )
        provider_totals = (_number(provider_home.get("total")), _number(provider_away.get("total")))
        official_totals = (_number(official_home.get("total")), _number(official_away.get("total")))
        if any(value is None for value in (*provider_totals, *official_totals)):
            return _result(
                "DENOMINATOR_MISSING",
                "Ratio numerator and denominator values must both be present for home and away.",
            )
        provider_values = (*provider_values, *provider_totals)
        official_values = (*official_values, *official_totals)
    elif kind != "value":
        return _result("KIND_UNSUPPORTED", f"Metric kind {kind!r} is not supported by this comparator.")

    differences = tuple(abs(left - right) for left, right in zip(provider_values, official_values, strict=True))
    tolerance = _number(mapping.get("rounding_tolerance"))
    if tolerance is not None and tolerance < 0:
        return _result("MAPPING_INCOMPLETE", "Rounding tolerance cannot be negative.")
    maximum_difference = max(differences)

    if maximum_difference == 0:
        status = "EXACT"
        reason = "All mapped home-away values match exactly."
    elif tolerance is not None and maximum_difference <= tolerance:
        status = "ROUNDED_EQUIVALENT"
        reason = "All mapped values are within the explicitly approved rounding tolerance."
    else:
        status = "CONFLICT"
        reason = "At least one mapped home-away value differs beyond the approved tolerance."

    return _result(
        status,
        reason,
        maximum_absolute_difference=str(maximum_difference),
        differences=[str(value) for value in differences],
    )


def generate_layer7_readiness_report(
    workstream: str,
    generated_at_utc: datetime | None = None,
    status: str = "PENDING",
    verified_coverage: list[dict[str, Any]] | None = None,
    blockers: list[dict[str, Any]] | None = None,
    test_commands: list[str] | None = None,
    test_results: list[dict[str, Any]] | None = None,
    owned_paths: list[str] | None = None,
    limitations: list[str] | None = None,
) -> dict[str, Any]:
    """Generate a deterministic, machine-readable Layer 7 statistics readiness report.

    The report contains only verified facts. Missing evidence is marked as BLOCKED
    or PARTIAL with explanations. No imputation or live data collection is performed.
    """
    if generated_at_utc is None:
        generated_at_utc = datetime.now(timezone.utc)
    if verified_coverage is None:
        verified_coverage = []
    if blockers is None:
        blockers = []
    if test_commands is None:
        test_commands = []
    if test_results is None:
        test_results = []
    if owned_paths is None:
        owned_paths = []
    if limitations is None:
        limitations = []

    return {
        "schema_version": 1,
        "workstream": workstream,
        "generated_at_utc": generated_at_utc.isoformat(timespec="seconds"),
        "status": status,
        "verified_coverage": verified_coverage,
        "blockers": blockers,
        "test_commands": test_commands,
        "test_results": test_results,
        "owned_paths": owned_paths,
        "limitations": limitations,
    }
