> **Superseded 30 November 2026:** this earlier checkpoint described 33 baseline records as aggregate-only. The original 27 November source reports were subsequently recovered into metric-level detail. The current authoritative result is [LAYER7_FULL_METRIC_RAW_LINEAGE_2026-11-30.md](LAYER7_FULL_METRIC_RAW_LINEAGE_2026-11-30.md) with the corresponding JSON report at data/verification/layer7_full_metric_raw_lineage_2026-11-30.json. It now covers all 75 comparison records across 11 fixtures, with 73 metric-family/period link rows.

# Full Layer 7 raw-lineage audit — 30 November 2026

**Decision: all 11 comparison-fixture raw hashes verified; 42 detailed comparison rows linked or explicitly ambiguous; 33 baseline rows remain aggregate-only. Layer 7 remains IN PROGRESS.**

## Evidence combined

This replay combines two existing comparison ledgers and two retained DataSportsAPI raw-response artifacts:

- The 27 November consolidated baseline contains six fixtures and 33 comparison records. It records fixture-level counts and raw hashes, but no per-metric values in its fixture rows.
- The 28 November expansion contains five fixtures and 42 per-metric comparison rows.
- Raw artifact 15178948035 supplies eight of the 11 comparison fixtures.
- Raw artifact 15250780488 supplies the other three comparison fixtures.

No provider requests were made. Raw payloads, archived snapshot summaries and the comparison ledgers were not modified.

## Full 11-fixture result

| Measure | Result |
|---|---:|
| Comparison fixtures | 11 |
| Raw response hashes verified | 11/11 |
| Missing raw fixtures | 0 |
| Raw hash mismatches | 0 |
| Comparison records reported | 75 |
| Comparison records with per-metric detail | 42 |
| Comparison records available only as aggregate counts | 33 |
| Aggregate-only baseline fixtures | 6 |
| Unique raw item links | 30 |
| Ambiguous multi-item matches | 12 |
| Snapshot-summary/raw count mismatches | 8 |

The six baseline fixtures are 201329, 237089, 236699, 1085943, 1059328 and 1065000. Their consolidated baseline reports 8, 6, 7, 4, 3 and 5 comparison records respectively. Their raw hashes are verified, but their 33 metric rows cannot be linked individually because the 27 November consolidated ledger contains no metric-level keys or provider home/away values for those rows. No individual metric references are inferred.

The five-fixture expansion retains 42 per-metric records. Thirty have one unique raw item whose provider event ID, SHA-256, metric key and numeric home/away pair match. Twelve have two raw items with the same numeric pair across periods or groups; all candidates remain ambiguous. The original EXACT, ROUNDED and CONFLICT statuses are unchanged.

## Snapshot-summary discrepancy

Eight of the 11 comparison fixtures are from raw artifact 15178948035. Their snapshots.json rows all report NO_STATISTIC_ENTRIES and zero entries, while the corresponding immutable raw bodies contain:

| Fixture ID | Raw item count | Snapshot summary |
|---|---:|---|
| 201329 | 140 | 0 / NO_STATISTIC_ENTRIES |
| 237089 | 128 | 0 / NO_STATISTIC_ENTRIES |
| 236699 | 133 | 0 / NO_STATISTIC_ENTRIES |
| 1085943 | 134 | 0 / NO_STATISTIC_ENTRIES |
| 1059328 | 135 | 0 / NO_STATISTIC_ENTRIES |
| 1065000 | 118 | 0 / NO_STATISTIC_ENTRIES |
| 237551 | 133 | 0 / NO_STATISTIC_ENTRIES |
| 1065024 | 125 | 0 / NO_STATISTIC_ENTRIES |

The other three comparison fixtures are from artifact 15250780488. Their summary counts agree with the raw bodies: fixture 235430 has 133, 237667 has 131 and 1221666 has 134.

This is a historical derived-summary discrepancy, not a raw-body hash failure. Issue #1045 tracks identifying the collector revision and cause. Historical raw and summary files remain immutable.

## Interpretation and controls

- Raw hash verification establishes byte identity against the retained manifest; it does not establish upstream independence.
- Unique raw-item links establish provenance/value correspondence only; they do not establish official metric-definition equivalence.
- The 33 aggregate-only comparison records remain unlinked individually until detailed comparison rows are recovered from their source reports.
- Twelve duplicate period/group matches remain ambiguous, even where one candidate appears under the all period.
- Ratio totals, provider kind, higherIs, displays and values are retained; no unit or denominator is inferred.
- xG remains excluded pending methodology equivalence.
- No conflict is corrected, no value is imputed, and no feature is activated for scoring, training or prediction.

## Reproduction

Use the companion offline module with both consolidated ledgers, the two extracted raw artifact directories, and their artifact IDs. Supply the 27 November aggregate ledger and the 28 November per-metric ledger as separate repeated ledger arguments. The output retains all 11 fixture rows and all per-metric ambiguity candidates.
