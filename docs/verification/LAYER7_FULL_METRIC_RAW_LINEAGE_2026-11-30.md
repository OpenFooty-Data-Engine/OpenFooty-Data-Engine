# Layer 7 full metric-to-raw lineage — 30 November 2026

**Decision: all 75 official comparison records recovered with source references; all 11 fixture raw hashes verified; 51 unique raw-item links and 22 explicit ambiguities. Layer 7 remains IN PROGRESS for semantic qualification and upstream independence.**

## Scope and source recovery

The full audit combines the 27 November six-fixture baseline with the 28 November five-fixture expansion. The baseline's original consolidated summary had only fixture-level counts, but the individual source reports were still retained. The baseline metric detail recovery file reconstructs its 33 comparison records from those original reports without adding or changing values.

The six recovered baseline source groups are:

- Newcastle United–Arsenal (provider event 201329): six period/metric comparisons plus two match-total comparisons from the FPL addendum.
- Real Madrid–Celta Vigo (237089) and Napoli–Torino (236699): the two-fixture official statistics expansion.
- Al-Ahli–Al-Nassr (1085943): four directly comparable field mappings.
- FC St. Pauli–VfL Bochum (1059328): one yellow-card metric family with three scalar comparisons (home, away and match total); all three original scalar statuses are retained.
- CD Tenerife–RCD Mallorca (1065000): five comparison fields.

The 28 November five-fixture ledger contributes another 42 metric comparison rows. All source report paths, raw hashes, official/provider values and original statuses are retained in the baseline detail file and existing expanded ledger.

## Full replay result

| Measure | Result |
|---|---:|
| Comparison fixtures | 11 |
| Raw response hashes verified | 11/11 |
| Comparison scalar records | 75 |
| Metric-family/period link rows | 73 |
| Unique raw-item links | 51 |
| Ambiguous raw-item links | 22 |
| Links with explicit period in ledger | 6 |
| Links without explicit period in ledger | 67 |
| Links with group identity stored in ledger | 0 |
| Missing raw fixtures / hash mismatches | 0 / 0 |
| Comparison records without detail | 0 |
| Historical snapshot-summary/raw count mismatches | 8 |

The difference between 75 comparison scalar records and 73 link rows is intentional: the St. Pauli yellow-card audit contains three scalar comparisons (home split, away split and match total) represented by one raw metric-family link. Its two split conflicts and exact match-total status are preserved separately; the raw values are not corrected.

## Linkage rules

A raw-item link requires the exact provider event ID and SHA-256, matching provider-native metric key, and matching numeric home/away values. When the source comparison explicitly specifies a period, candidate matching is restricted to that period. Otherwise, all periods/groups remain in scope.

- 51 rows have one unique matching raw item; the offline detail builder can return its exact period/group/raw item.
- 22 rows have multiple matching raw items across periods/groups; no item is selected.
- The committed compact JSON currently retains link status and period but not the full `selected_raw_item` or `raw_candidates` objects. The detail builder supports them; a durable detailed report is still required.
- Only 6 of 73 link rows carry an explicit period in the comparison ledger; 67 do not. No group identity is stored in the comparison ledger for any link row.
- All 75 comparison statuses remain unchanged (EXACT, ROUNDED or CONFLICT).
- expectedGoals is explicitly marked excluded from model semantic eligibility pending methodology equivalence.

## Historical snapshot-summary discrepancy

All 11 raw responses in artifact #15178948035 have snapshots.json entries reporting NO_STATISTIC_ENTRIES / zero even though their immutable raw bodies contain 118–140 statistic items. Eight of those 11 fixtures belong to the 11-fixture comparison set. All 12 raw responses in the later artifact #15250780488 have snapshot-summary counts matching their raw bodies; the other three comparison fixtures come from that archive.

Issue #1045 was closed as a duplicate. The historical discrepancy remains recorded here; no correction overlay has been generated, and neither raw response bodies nor historical snapshots.json files were modified. The current collector's later artifact is consistent with raw body counts.

## Guardrails and remaining Layer 7 work

This report establishes raw provenance/value correspondence, not metric-definition equivalence or upstream independence. DataSportsAPI's retained raw payloads do not identify the underlying publisher, so independence from official comparison sources is NOT ESTABLISHED. It does not approve any metric for prediction or training. Ratio denominators, provider-native group labels and higherIs semantics remain separately qualified. xG remains excluded. No conflict correction, missing-value imputation, model-weight change, feature activation, training or prediction was performed.

Remaining Layer 7 work is to complete source-backed metric definitions and period/unit/scope semantics, determine whether official comparison sources share upstream feeds with DataSportsAPI, and resolve the historical snapshot-summary generation discrepancy.

## Reproduction

Run the offline linker with both the recovered 27 November baseline detail ledger and the 28 November per-metric ledger, plus extracted raw artifacts 15178948035 and 15250780488. The full output retains every candidate for ambiguous links.
