# Layer 7 provider-native raw metric inventory — 30 November 2026

**Decision: raw inventory only. No metric is approved for model use.**

## Scope

The inventory was reconstructed offline from the 11 fixture payloads used in the official-statistics comparison set. It does not include every raw fixture response in the two broader artifacts.

| Measure | Result |
|---|---:|
| Comparison fixtures | 11 |
| Unique provider metric keys | 50 |
| Metric-item observations | 1,444 |
| Provider groups | 7 |
| Provider periods | all, period1, period2 |
| Comparison-ledger metric keys | 17 |
| Comparison-scope keys including the tacklesWon exclusion | 18 |
| Raw-only metric keys | 32 |
| Ratio-kind keys in raw payloads | 7 |
| Ratio-kind keys in comparison scope | 1 (tacklesWon) |
| Raw-only ratio-kind keys | 6 |

Machine-readable inventory: [layer7_raw_metric_inventory_2026-11-30.json](../../data/verification/layer7_raw_metric_inventory_2026-11-30.json).

## Semantic findings

### Ratios and percentages

Seven raw keys have provider kind=ratio:
- Comparison-scope exclusion: tacklesWon.
- Raw-only: accurateCrosses, accurateLongBalls, aerialDuelsWon, finalThirdPhaseStatistic, groundDuelsWon, successfulDribbles.

The ratio observations retain home and away totals in the raw payload. The numerator/denominator must not be discarded or reconstructed from the displayed percentage.

duelsWonPercentage is different: its provider kind is value, its display is a percentage, and neither side has a denominator total. A percent sign alone does not make an item a ratio.

finalThirdPhaseStatistic is ratio-kind but appears only in the all period; it has no period1/period2 observation in this retained fixture set.

### Group identity

The same native key appears in multiple provider groups:
- expectedGoals: matchOverview and shots.
- saves: matchOverview and goalkeeping.
- tackles: matchOverview and defending.
- totalShots: matchOverview and shots.

These are separate provider observations. Do not collapse them by key or select a group from the label alone.

### Period and direction

The provider exposes all, period1 and period2 for most keys, but some raw-only metrics appear only in all. The provider's higherIs value is display-direction metadata; it is not the model's feature utility or a scoring weight.

## Comparison-ledger linkage

The 75 official comparison records map to 73 metric-family/period link rows:
- 51 unique raw-item value matches;
- 22 ambiguous matches, for which no raw item is selected;
- only 6/73 link rows carry an explicit period;
- 67/73 do not specify a period;
- no group identity is stored in the comparison ledger for any of the 73 links.

The compact lineage JSON preserves the link status and summary counts, but not the full selected raw item or ambiguous candidate arrays. The offline detail builder supports selected_raw_item and raw_candidates; persisting that detailed output is still an outstanding gate.

## Source lineage

The two source archives and their downloaded ZIP hashes are pinned in the inventory. Per-fixture raw SHA-256, retrieval time, HTTP status and provider event ID are retained.

The raw payloads do not identify DataSportsAPI's upstream publisher. Independence from the official comparison sources is therefore NOT ESTABLISHED. No official publisher as-of timestamp is exposed.

## Safeguards

- All 32 raw-only keys remain un-compared and ineligible.
- All 17 comparison-ledger metrics remain candidate-only.
- tacklesWon remains excluded pending denominator/event-scope equivalence.
- xG remains excluded pending methodology equivalence.
- Missing values remain unknown; no imputation or zero-filling.
- No provider collection, feature activation, training, prediction, ledger write or model-weight change occurred.
