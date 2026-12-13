# Layer 7 comparison-to-raw lineage audit — 30 November 2026

**Decision: raw lineage recovered for the five-fixture comparison expansion; 12 metric rows remain ambiguous. No semantic or model-feature approval follows.**

## Scope and retained evidence

This is an offline join of the five fixture records in the consolidated 28 November official-comparison ledger to the exact DataSportsAPI raw response bodies retained in two previously captured workflow artifacts:

- Artifact 15178948035: two relevant raw fixtures, retrieved 27 November 2026.
- Artifact 15250780488: three relevant raw fixtures, retrieved 28 November 2026.

All five expected ledger SHA-256 values match the downloaded raw response bodies. No network requests were made. The raw bodies and original comparison ledger were not modified.

## Result

| Measure | Result |
|---|---:|
| Comparison fixtures in the five-fixture expansion | 5 |
| Raw response hashes verified | 5/5 |
| Metric comparison rows | 42 |
| Unique raw item links | 30 |
| Ambiguous multi-item matches | 12 |
| Missing raw fixture or hash mismatch | 0 |
| Snapshot-summary/raw item-count mismatches | 2 |

A unique link is emitted only when the provider event ID and raw hash match and exactly one raw item has the same provider-native metric key and the same numeric home/away pair as the comparison ledger. For those 30 rows, the selected item retains period, group key/name, metric name, kind, higherIs, and both sides' display/value/total.

The other 12 rows have two raw items with the same numeric pair. This occurs because the same metric can repeat across all, period1 and period2, and some keys also occur in more than one group. All candidates are retained; no period or group is selected. The affected event/metric pairs are:

- 237551: offsides
- 1065024: saves, yellowCards, offsides, totalShots
- 235430: totalShots, bigChances, saves, offsides, yellowCards
- 1221666: totalShots, saves

## Snapshot-summary discrepancy found

For event IDs 237551 and 1065024, the 27 November artifact's snapshots.json says NO_STATISTIC_ENTRIES and reports zero extracted statistic entries. The corresponding immutable raw response bodies contain 133 and 125 metric items respectively. Their raw hashes match the comparison ledger. The linker reads the raw response bodies directly and flags this summary/raw discrepancy rather than treating the aggregate summary as authoritative or changing either artifact.

The other three fixtures agree between the snapshots.json summary and raw payload item counts: 133, 131 and 134.

This is a separate extraction/reporting inconsistency to investigate in the snapshot pipeline. It does not change the comparison values or status.

## Interpretation and limits

- The original ledger statuses are copied unchanged, including CONFLICT and ROUNDED.
- A unique raw-item link is evidence of provenance and value correspondence only. It does not establish that the provider metric is semantically equivalent to the official statistic.
- Multiple matching raw items remain ambiguous, even when one appears under the all period.
- The raw kind, higherIs, display strings and ratio totals are preserved; no denominator or unit is inferred.
- expectedGoals remains excluded pending model-methodology equivalence.
- No conflict is corrected, no missing value is imputed, and no statistic is activated for prediction, training or scoring.

## Reproduction

Run the module with the consolidated ledger, the two extracted raw artifact directories, and their GitHub artifact IDs. It is offline and does not modify source artifacts or the comparison ledger.
