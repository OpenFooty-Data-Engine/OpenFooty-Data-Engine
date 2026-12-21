# Serie B 2025/26 evidence verification backlog — 2026-12-21

**Database:** Neon `openfooty` / `rebuild-schema-dev`  
**Current population:** 380 fixtures, 380 accepted results, 380 exact kickoffs, 380 completed lifecycle records.  
**DQ issue:** `serie_b_evidence_verification_backlog` (`7b83a4f8-5a95-42ad-968c-bee1caaff296`), severity `warning`, remains open.

## Evidence classification snapshot

| Data | Verified | Provisional | Total |
|---|---:|---:|---:|
| Accepted results | 380 | 0 | 380 |
| Current schedules | 201 | 179 | 380 |

Source distribution:
- Results: 379 verified from TuttoMercatoWeb, 1 verified from official Lega B, 0 provisional.
- Schedules: 142 verified from official Lega B, 59 verified from TuttoMercatoWeb, 179 provisional from `openfootball-football-json`.

The 283 previously provisional results were all cross-checked against the full TMW matchday archive: 283/283 exact score matches, zero mismatches, zero unmatched fixtures. They now carry fixture-specific verified evidence. The remaining backlog is schedule evidence only.

## Result verification completed

All 380 accepted results now have verified evidence. The 283 previously provisional OpenFootball scores were matched one by one to the TMW archive; see the [283-row evidence ledger](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_2025_26_283_results_full_archive_verification.csv) and [verification report](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_2025_26_result_verification_2026-12-21.md).

## Provisional schedule distribution

All 179 provisional current schedule observations are from Matchdays 1–18:
- 10 each in Matchdays 1–9;
- 9 in Matchday 10 (the postponed Juve Stabia–Bari fixture has already been replaced with official recovery-date evidence);
- 10 each in Matchdays 11–18.

Official programme PDFs for Matchdays 19–38 have already been collected and used for the schedule recovery. The next schedule-verification work is to locate and cross-check the official Lega B programme documents for Matchdays 1–18, then promote replacement schedule observations through `neon-ai-ingestion-v1`.

## Required workflow

1. Cross-check the 179 early-season kickoff timestamps against official Lega B programmes.
2. Promote schedule evidence through the existing ingestion pipeline; preserve previous schedule observations as non-current history.
3. Close the DQ issue only when the provisional schedule count reaches zero and the final live checks pass.

## Current decision

The season is complete for result population, exact kickoff coverage, and lifecycle. All result evidence is verified. The evidence-quality DQ issue remains open only because 179 current early-season schedule observations still rely on provisional OpenFootball evidence. No provisional schedule evidence has been silently upgraded.
