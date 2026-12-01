# Layer 7 technical completion review — 2 December 2026

## Decision

**P6 — Match statistics (Layer 7): TECHNICAL PIPELINE COMPLETE for the retained offline evidence scope.**

This is a bounded technical completion decision. It does not approve any metric for canonical feature use, training, scoring or prediction. Wider competition coverage, source lineage and metric-semantic qualification remain open.

## Repository evidence inspected

All evidence below was already present on the OpenFooty main branch before this review; this review does not recreate or duplicate the implementation.

- `src/openfooty/datasportsapi_fixture_statistics_snapshots.py` — preserves native metric observations including period, group, key/name, kind, higher-is, home/away display/value/total.
- `src/openfooty/layer7_comparison_raw_lineage.py` — joins comparison rows to immutable raw payloads using event ID, raw hash, metric key and home/away values; retains ambiguity rather than selecting a guess.
- `src/openfooty/layer7_metric_family_coverage.py` — aggregates retained comparison coverage by metric family, fixture and competition.
- `src/openfooty/layer7_metric_comparison_gate.py` — fail-closed semantic comparison requiring explicit approved mappings and evidence.
- `data/verification/layer7_metric_semantic_registry_2026-11-30.json`
- `data/verification/layer7_full_metric_raw_lineage_2026-11-30.json`
- `data/verification/layer7_raw_item_scope_summary_2026-11-30.json`
- `data/verification/layer7_official_source_lineage_2026-11-30.json`
- `docs/verification/LAYER7_FAIL_CLOSED_METRIC_COMPARISON_GATE_2026-12-01.md`
- Regression suites: `tests/test_layer7_comparison_raw_lineage.py`, `tests/test_layer7_metric_family_coverage.py`, `tests/test_layer7_metric_comparison_gate.py`, `tests/test_layer7_metric_semantic_registry.py`, and `tests/test_layer7_official_source_lineage.py`.

## Reproduced evidence totals

| Measure | Retained result |
|---|---:|
| Comparison fixtures | 11 |
| Competitions represented | 9 |
| Metric comparison records | 75 |
| Exact comparisons | 63 |
| Rounded comparisons | 4 |
| Conflicting comparisons | 8 |
| Raw response hashes verified | 11/11 |
| Raw metric-link rows | 73 |
| Unique raw-item links | 51 |
| Ambiguous raw-item links | 22 |
| Metric families inventoried | 17 |
| Snapshot-summary/raw-item-count mismatches | 8 |

The metric-family audit's regression test asserts the 11-fixture, 75-record, 63-exact, four-rounded, eight-conflict and 17-family denominators and verifies that the competition count matches the consolidated comparison report.

## Technical acceptance

1. **Native semantics and scope are retained.** Raw observations carry period, group, native metric key/name, kind, higher-is, home/away display and numeric values, and totals where supplied.
2. **Lineage is reproducible.** Raw response hashes are checked before linking. A unique match requires exact event/hash/key and both home/away numeric values.
3. **Ambiguity is preserved.** Multiple matching periods/groups remain ambiguous and all candidates are retained. The tool does not infer that the full-match period is intended.
4. **Metric comparisons are fail-closed.** A semantic mapping must include evidence, period, group, unit, kind, orientation and definition. Ratio metrics need separate denominator-equivalence evidence and numeric totals.
5. **Missingness and conflicts are explicit.** Missing values are not zero; existing conflicts are not overwritten; rounding requires an explicit tolerance.
6. **No unsupported metric is promoted.** xG remains excluded pending methodology equivalence; tacklesWon remains excluded while its denominator semantics are unresolved.

## Outstanding evidence limitations

- All 17 semantic families remain unapproved for model use.
- DataSportsAPI upstream publisher lineage and independence from the official publishers remain unresolved.
- 22/73 metric links are ambiguous because the comparison rows do not uniquely identify the raw period/group.
- Eight comparison conflicts and 13 scalar conflicts remain unresolved.
- Eight historical snapshot summaries disagree with the raw item counts. The raw response bodies and hashes remain authoritative retained evidence; neither is silently rewritten.
- The retained sample is not proof of broad multi-competition or season-wide field coverage.

These limitations are deliberately not treated as code failures. The technical pipeline now detects, records and blocks them. Resolving them requires additional source evidence or explicit review, not inference.

## Safety and model boundary

- No provider requests or natural collection were initiated.
- No raw artifacts, source ledgers or canonical records were modified.
- No metric was approved or activated for model use.
- No training, scoring, prediction or ledger write was performed.
- No model weights or the ten-match 60/40 history policy were changed.
- Unlimited fixture acceptance remains unchanged; this Layer 7 sample audit does not impose a fixture-volume target or catalogue cap.

## Validation

The current OpenFooty main commit reviewed was `75d7292b8bb284241b58d7fe333184595d07eee2`. GitHub Actions reported the main-branch Tests workflow successful for that SHA, and the repository's 1 December P5 completion record reports 1,648 passing tests, 87 subtests and Ruff passing.

## Next priority

P7 — Player availability (Layer 8), with the same distinction between technical pipeline completion and evidence/model readiness. The prediction app remains not prediction-ready.
