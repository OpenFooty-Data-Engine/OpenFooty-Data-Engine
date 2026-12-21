# Serie B 2025/26 evidence verification backlog — 2026-12-21

**Database:** Neon `openfooty` / `rebuild-schema-dev`  
**Current population:** 380 fixtures, 380 accepted results, 380 exact kickoffs, 380 completed lifecycle records.  
**DQ issue:** `serie_b_evidence_verification_backlog` (`7b83a4f8-5a95-42ad-968c-bee1caaff296`), severity `warning`, remains open.

## Evidence classification snapshot

| Data | Verified | Provisional | Total |
|---|---:|---:|---:|
| Accepted results | 97 | 283 | 380 |
| Current schedules | 201 | 179 | 380 |

Source distribution:
- Results: 96 verified from TuttoMercatoWeb, 1 verified from official Lega B, 283 provisional from `openfootball-football-json`.
- Schedules: 142 verified from official Lega B, 59 verified from TuttoMercatoWeb, 179 provisional from `openfootball-football-json`.

The 283 provisional result rows and 179 provisional schedule rows are populated and accepted/current, but their evidence classification is still provisional. They must not be relabelled verified without independent source checks.

## Provisional result distribution

All 283 provisional accepted results are from Matchdays 1–31. The counts by matchday are:

| MD | Count | MD | Count | MD | Count |
|---:|---:|---:|---:|---:|---:|
| 1 | 10 | 12 | 9 | 23 | 9 |
| 2 | 6 | 13 | 8 | 24 | 8 |
| 3 | 9 | 14 | 10 | 25 | 10 |
| 4 | 10 | 15 | 10 | 26 | 10 |
| 5 | 10 | 16 | 9 | 27 | 9 |
| 6 | 7 | 17 | 10 | 28 | 10 |
| 7 | 9 | 18 | 9 | 29 | 9 |
| 8 | 10 | 19 | 10 | 30 | 8 |
| 9 | 10 | 20 | 10 | 31 | 8 |
| 10 | 9 | 21 | 8 | | |

The full independent results archive is [TuttoMercatoWeb — Serie B 2025/26](https://www.tuttomercatoweb.com/calendario_classifica/serie_b/2025-2026). It should be used as the cross-check source for each accepted result; discrepancies must be resolved with the controlled evidence-backed result function, not direct result updates.

## Provisional schedule distribution

All 179 provisional current schedule observations are from Matchdays 1–18:
- 10 each in Matchdays 1–9;
- 9 in Matchday 10 (the postponed Juve Stabia–Bari fixture has already been replaced with official recovery-date evidence);
- 10 each in Matchdays 11–18.

Official programme PDFs for Matchdays 19–38 have already been collected and used for the schedule recovery. The next schedule-verification work is to locate and cross-check the official Lega B programme documents for Matchdays 1–18, then promote replacement schedule observations through `neon-ai-ingestion-v1`.

## Required workflow

1. Compare each of the 283 provisional result scores against the independent matchday archive.
2. Preserve matching accepted result IDs and attach fixture-specific verified evidence through `resolve_fixture_result_conflict`.
3. For mismatches, verify the correct score from an official or second independent source before resolving.
4. Cross-check the 179 early-season kickoff timestamps against official Lega B programmes.
5. Promote schedule evidence through the existing ingestion pipeline; preserve previous schedule observations as non-current history.
6. Close the DQ issue only when the provisional result and schedule counts reach zero and the final live checks pass.

## Current decision

The season is complete for population and lifecycle, but not fully source-verified. The evidence-quality DQ issue remains open. No provisional evidence has been silently upgraded.
