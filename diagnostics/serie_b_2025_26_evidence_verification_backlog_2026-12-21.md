# Serie B 2025/26 evidence verification — completed 2026-12-21

**Database:** Neon `openfooty` / `rebuild-schema-dev`  
**DQ issue:** `serie_b_evidence_verification_backlog` — resolved.

## Final verified state

| Measure | Verified | Provisional | Total |
|---|---:|---:|---:|
| Accepted results | 380 | 0 | 380 |
| Current schedule observations | 380 | 0 | 380 |
| Exact kickoff timestamps | 380 | — | 380 |
| Completed lifecycle | 380 | — | 380 |

Source distribution:
- Results: 379 verified from TuttoMercatoWeb and 1 from official Lega B.
- Schedules: 321 verified from official Lega B and 59 from TuttoMercatoWeb.
- Provisional OpenFootball evidence remaining: zero.

## Result evidence verification

The 283 accepted results previously carrying provisional OpenFootball evidence were compared fixture by fixture with the [TuttoMercatoWeb Serie B 2025/26 matchday archive](https://www.tuttomercatoweb.com/calendario_classifica/serie_b/2025-2026).

- 283/283 exact score matches.
- Zero score mismatches.
- Zero unmatched fixtures.
- 283 fixture-specific evidence records created and attached through `openfooty.resolve_fixture_result_conflict`.
- Existing accepted result IDs and scores were retained.

See the [result verification report](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_2025_26_result_verification_2026-12-21.md) and [283-row evidence ledger](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_2025_26_283_results_full_archive_verification.csv).

## Schedule evidence verification and correction

The 179 provisional early-season schedules in Matchdays 1–18 were compared against official Lega B programme PDFs.

- All 179 fixture identities matched.
- All 179 local kickoff values were exactly 60 minutes early.
- All 179 UTC kickoff values were exactly 60 minutes early.
- Zero unmatched fixtures and zero other discrepancy patterns.
- Corrected all 179 local and UTC timestamps by +60 minutes.
- Promoted all 179 replacement schedule observations through one accepted `neon-ai-ingestion-v1` batch: `edc7e71c-398f-44f8-9cdc-e3fbb22abdde`.
- Old schedule observations remain preserved as non-current history.

Official programme PDFs:
- [Matchdays 1–3](https://tccdb-storage.tcccdn.com/storage/documenti/4e/4eb587665ef3f2c491bd4a4e40e060d8.pdf)
- [Matchdays 4–12](https://tccdb-storage.tcccdn.com/storage/documenti/8f/8f1aa8aa1460d85f744f27b7e1749235.pdf)
- [Matchdays 13–18](https://tccdb-storage.tcccdn.com/storage/documenti/92/92c4ca63fc86390e7f756421440549b1.pdf)

See the [179-row correction ledger](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_2025_26_179_early_schedule_corrections_executed.csv) and [schedule correction report](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_2025_26_early_schedule_correction_2026-12-21.md).

## Final integrity checks

- 380/380 fixtures have accepted results.
- 380/380 fixtures have exact current kickoffs.
- 380/380 fixtures are completed.
- 380/380 current schedule observations carry verified evidence.
- 380/380 accepted results carry verified evidence.
- Zero current schedule timezone mismatches.
- Zero provisional result evidence.
- Zero provisional schedule evidence.

The DQ issue was closed with resolution evidence `58e28885-e819-4dd1-b8cd-bbeb4b95e56b`. The season is now complete for result and schedule population, evidence classification, and lifecycle.
