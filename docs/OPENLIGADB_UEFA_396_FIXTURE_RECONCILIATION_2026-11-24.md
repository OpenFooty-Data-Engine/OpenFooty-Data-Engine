# OpenLigaDB UEFA 2026/27 — 396-fixture reconciliation

**Audit timestamp:** 2026-11-24T12:10:22.758Z  
**Status:** Evidence reconciled; quarantines and corrections retained

## Scope and result

The live OpenLigaDB endpoints for the 2026/27 league phase were reconciled against ESPN's public 2026/27 season scoreboard. Official UEFA notices/results were used to adjudicate the one changed kickoff and two provider score discrepancies.

| Competition | Fixtures | Ordered pairings matched | Raw kickoff exact | Officially corrected | Completed results |
|---|---:|---:|---:|---:|---:|
| Champions League | 144 | 144 | 144 | 0 | 72 |
| Europa League | 144 | 144 | 143 | 1 | 72 |
| Conference League | 108 | 108 | 108 | 0 | 54 |
| **Total** | **396** | **396** | **395** | **1** | **198** |

All 396 ordered pairings matched a single ESPN reference event after a controlled bilingual club-name crosswalk. All 396 reference events had valid UTC timestamps. The one raw kickoff difference is the officially changed Celje–Olympiacos fixture, OpenLigaDB event 87865; the official notice sets 18:45 CET, equivalent to 17:45 UTC. The provider's 20:00 UTC value is stale. The correction is model-feature-only; the raw observation remains intact.


## Roster and lifecycle acceptance

| Competition | Provider teams | Reference teams | Identity outcome | Lifecycle |
|---|---:|---:|---|---|
| Champions League | 36/36 IDs | 36/36 IDs | 35 aligned; 1 teamId 356 conflict quarantined | 72 finished + 72 scheduled; 144/144 flags aligned |
| Europa League | 36/36 IDs | 36/36 IDs | 36/36 aligned | 72 finished + 72 scheduled; 144/144 flags aligned |
| Conference League | 36/36 IDs | 36/36 IDs | 36/36 aligned | 54 finished + 54 scheduled; 108/108 flags aligned |

All 396 provider match IDs and ordered pair keys are unique. No postponed or cancelled events occur in this snapshot. No extra-time or penalty result types occur in these league-phase rows, so completed scores are compared as regulation-time results. Every provider `matchIsFinished` flag agrees with the ESPN lifecycle state.

## Result and identity findings

- All 198 completed fixtures have an ESPN score and an OpenLigaDB `After90Minutes` record.
- Two single-value provider score discrepancies were corrected in model features using official UEFA match pages: events 88321 and 88328.
- The pre-existing duplicate-result anomalies remain visible and separately adjudicated: event 87412 (conflicting halftime rows), 87778 (conflicting After90Minutes rows), and 88290 (conflicting halftime rows). Existing correction entries preserve the raw duplicates.
- Eight Champions League rows carry OpenLigaDB team ID 356 labelled as Excelsior Rotterdam. The ordered reference fixtures identify Barcelona instead. These eight records are marked **identity-quarantined**; no global team-ID remap or raw provider rewrite is made. Issue #171 remains open pending provider clarification.

## Model-feature corrections added

1. **87865 — kickoff:** use the officially changed 17:45 UTC kickoff in `model_feature_kickoff_utc`; preserve raw `kickoff_utc`.
2. **88321 — score:** use the official UEFA result in the model feature; preserve the provider's raw result.
3. **88328 — score:** use the official UEFA result in the model feature; preserve the provider's raw result.
4. **Eight team-356 rows:** set `model_feature_status=identity_quarantined`; preserve the original provider team names and IDs.

The model-feature output now carries both `kickoff_utc` (raw) and `model_feature_kickoff_utc` (effective value). Corrections never overwrite provider-native rows.

## Source evidence and integrity

- OpenLigaDB: three live season endpoints, with SHA-256 payload digests recorded in the summary JSON and per-row manifest.
- ESPN: 2026 and 2027 calendar-year scoreboards filtered to season year 2026; payload digests and exact event IDs are recorded.
- Official UEFA evidence: kickoff-change notice and match pages for the two corrected scores.
- A pinned OpenMatchday snapshot (commit `96677da89111985ef0b445ba45012b00d60d0490`) was consulted privately as an additional non-commercial corroboration. Its published disclaimer prohibits redistribution; no source rows are copied into this repository. The public manifest contains only IDs, statuses, URLs and hashes.

## Remaining boundary

This completes the 396-row UEFA reconciliation, not the entire Priority 1. The eight team-356 records remain quarantined pending provider clarification. La Liga kickoff audit #88 and the not-yet-published 2. Bundesliga kickoff set remain separate Priority 1 work.

## Artifacts

- `diagnostics/openligadb_uefa_396_fixture_reconciliation_2026-11-24.csv` — redacted row-level manifest (396 IDs, outcomes, URLs and hashes).
- `diagnostics/openligadb_uefa_396_fixture_reconciliation_summary_2026-11-24.json` — aggregate results and source payload hashes.
