# Layer 7 fail-closed metric comparison gate — 1 December 2026

## Purpose

This is an offline engineering control for future official/provider metric comparisons. It does not qualify any existing metric, alter the 17-family semantic registry, repair the 8 comparison conflicts or 13 scalar conflicts, or enable prediction use.

The comparator returns a diagnostic classification only. Every result has `model_eligible=false`.

## Required evidence before numeric comparison

A mapping must be explicitly marked `APPROVED_EQUIVALENT` and include:

- provider-native and official metric keys;
- provider and official period scopes;
- provider and official group scopes;
- units and metric kinds;
- explicit home/away ordering;
- a semantic definition and non-empty evidence references.

The comparator does not infer a period, group, unit, ratio denominator, home/away orientation or conversion.

## Ratio handling

A ratio comparison requires a separate approved denominator-equivalence decision, both denominator definitions, denominator evidence references, and numeric numerator and denominator values for both home and away. It compares both values and totals. A formatted display string alone is never enough.

## Conflict and missingness handling

- Existing `CONFLICT` records return `CONFLICT_PRESERVED`; equality discovered later does not overwrite the original decision.
- Missing or non-numeric values return `MISSING_VALUE`, never zero.
- Ratio observations missing any denominator return `DENOMINATOR_MISSING`.
- Rounded equivalence is available only when a reviewer supplies an explicit non-negative tolerance in the approved mapping.
- No side swapping or implicit unit conversion is supported.

## Diagnostic statuses

`SEMANTIC_UNRESOLVED`, `MAPPING_INCOMPLETE`, `METRIC_KEY_MISMATCH`, `SCOPE_MISMATCH`, `UNIT_MISMATCH`, `SIDE_ORIENTATION_MISMATCH`, `DENOMINATOR_UNRESOLVED`, `DENOMINATOR_MISMATCH`, `DENOMINATOR_MISSING`, `MISSING_VALUE`, `CONFLICT_PRESERVED`, `EXACT`, `ROUNDED_EQUIVALENT` and `CONFLICT`.

## Validation coverage

Offline tests cover:
- unapproved and unreferenced mappings;
- exact counts;
- period and group mismatch;
- unit mismatch;
- percentages with and without explicit rounding tolerance;
- missing values;
- home/away orientation mismatch;
- preserved conflicts;
- ratio denominator approval, mismatch, missingness and numerator/denominator comparison.

The tests use synthetic fixtures. They are contract tests, not evidence that any DataSportsAPI metric is equivalent to an official metric.

## Current Layer 7 boundary

The retained 11-fixture sample remains 75 comparison records (63 exact, four rounded, eight conflicts) and 145 scalar values (124 exact, eight rounded, 13 conflicts). The 73 raw-link rows remain 51 unique and 22 ambiguous. All 17 semantic registry families remain unapproved for model use; xG and tacklesWon remain excluded. Upstream lineage and official-source independence remain unresolved.

No provider requests, natural collection, raw artifact edits, feature activation, training, prediction or model-weight changes were performed.
