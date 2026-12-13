# Layer 6 per-snapshot lineage and as-of register — 30 November 2026

## Purpose

This offline register makes the provenance and temporal limits explicit for every standings response in the retained DataSportsAPI 2026/27 artifact. It does not resolve the missing upstream publisher or reconstruct official publisher as-of timestamps.

## Result

- 13 retained standings responses.
- 282 standing rows.
- 13 unique raw response SHA-256 hashes, all retained in the source manifest.
- 13 HTTP 200 responses.
- 13 records with unresolved upstream publisher identity.
- 13 records without an exposed provider-table or official-publisher as-of timestamp.
- Zero official tie-break equivalence approvals.

## Interpretation rules

1. The retained manifest summary explicitly records `upstream_source = "UNKNOWN"`. No per-record upstream publisher or source marker is retained in this manifest; the register therefore leaves publisher identity null rather than inventing a generic marker.
2. `retrieved_at_utc` records when the API response was obtained. It is not treated as the table's as-of timestamp.
3. Provider-native `tieBreakRule` and `scoreUnit` are preserved per snapshot. Provider tie-break text is not treated as an official governing-body rule.
4. Competition/season provider IDs remain provider-native evidence; no canonical competition or season is promoted.
5. All 13 raw response hashes and the parent artifact hash are retained. No raw observation is modified.

## Status

**Layer 6 remains PARTIAL.** The register satisfies the offline per-snapshot metadata contract but leaves the substantive lineage and as-of questions unresolved. Official rule equivalence, points deductions, postponed-match timing, split/group-table semantics, and table scope still require separate competition- and season-scoped evidence.

## Reproducibility

- Source manifest: `data/verification/layer6_provider_standings_raw_manifest_2026-11-30.json`.
- Builder: `scripts/build_layer6_lineage_asof_register.py`.
- Output: `data/verification/layer6_lineage_asof_register_2026-11-30.json`.
- Test: `tests/test_layer6_lineage_asof_register.py`.

No natural collection, provider requests, database writes, canonical ingestion, feature activation, training, prediction, or model-weight changes were performed.
