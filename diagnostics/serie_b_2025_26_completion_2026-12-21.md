# Serie B 2025/26 recovery completion report

**Completed:** 2026-12-21  
**Neon target:** project `red-pond-93820022`, database `openfooty`, branch `rebuild-schema-dev`  
**Repository branch:** `fix/migration-013-fixture-identity`

## Final verified state

| Measure | Final |
|---|---:|
| Fixtures | 380 |
| Accepted regulation results | 380 |
| Provisional results | 0 |
| Fixtures with no result row | 0 |
| Exact kickoff timestamps | 380 |
| Completed lifecycle | 380 |
| Current schedule observations | 380 |
| Timezone conversion mismatches | 0 |

The current schedule view and underlying current schedule observations agree for every fixture. Every `kickoff_utc` equals the corresponding `local_kickoff AT TIME ZONE timezone_name`. Every fixture is completed and has an accepted result.

## Repairs performed

### A. Re-verified quarantined 0-0 draws

- 26 provisional 0-0 rows were checked against the independent TuttoMercatoWeb Serie B 2025/26 results archive.
- Official Lega B reports independently corroborated several examples, including Reggiana–Virtus Entella, Bari–Spezia, Südtirol–Monza, Modena–Palermo, and Catanzaro–Sampdoria.
- The existing result rows were promoted using `openfooty.resolve_fixture_result_conflict`; no duplicate result rows were inserted.
- All 26 now have accepted status and fixture-specific evidence.

### B. Recovered 71 missing results and their schedules

- Added 71 regulation results and 71 exact schedule observations through one atomic `neon-ai-ingestion-v1` batch.
- Batch ID: `96c99d47-994e-48e6-9425-41a4e9b383c6`.
- Batch status: `accepted`.
- 142/142 observations promoted.
- All 71 fixtures were moved to completed lifecycle using the evidence-backed lifecycle function.
- The 71-fixture result and schedule manifests are marked with the batch ID:
  - [Missing-result recovery manifest](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_2025_26_missing_result_recovery_manifest.csv)
  - [71-fixture schedule recovery manifest](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_2025_26_missing_schedule_recovery_manifest.csv)

### C. Recovered 130 remaining kickoff timestamps

- Backfilled 130 exact kickoff timestamps through a second atomic `neon-ai-ingestion-v1` batch.
- Batch ID: `ae056c94-cacd-4879-9632-798604818843`.
- Batch status: `accepted`.
- 130/130 schedule observations promoted.
- This covered Matchday 10's postponed Juve Stabia–Bari recovery, Matchdays 19–30, and the nine remaining Matchday 31 fixtures.
- The 130-fixture manifest is marked with the batch ID:
  - [130-fixture kickoff recovery manifest](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_2025_26_130_missing_kickoff_recovery_manifest.csv)

### D. Added an auditable bridge for legacy fixture keys

Many pre-existing fixture shells had no canonical fixture key, preventing normal ingestion promotion. Migration 020 adds `openfooty.register_existing_fixture_key`, which registers a stable internal `legacy-fixture:<fixture_uuid>` key, computes a SHA-256 snapshot fingerprint, and writes a canonical change-log entry. It does not create, merge, or delete fixture rows.

- Migration: [020_register_existing_fixture_keys.sql](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/migrations/020_register_existing_fixture_keys.sql)
- 189 legacy fixture keys registered: 71 for previously unkeyed missing-result fixtures and 118 for unkeyed fixtures missing kickoff. The other 12 fixtures in the 130-kickoff set already had a canonical key.
- Migration 020 is installed on `rebuild-schema-dev` and registered in `openfooty.schema_migrations`.

## Source basis

- Matchday 10 recovery: official Lega B notice confirms Juve Stabia–Bari was rescheduled to 4 December 2025 at 19:30.
- Matchdays 19–21: published match programme with fixture dates and kickoff times.
- Matchdays 22–29: official Lega B programme PDF.
- Matchdays 30–32: published programme with exact times, corroborated by Lega B's programme announcement.
- Matchdays 33–38: official Lega B programme PDF.
- Results: TuttoMercatoWeb's full Serie B 2025/26 matchday archive, with the postponed Catanzaro–Modena result cross-checked against the official match record.

## Data-quality issue

The `historical_results_incomplete` issue for Serie B 2025/26 is now resolved with internal evidence record `d099ed00-2322-4dd4-913e-f6594fabfb19`. The issue's resolution evidence records all 380 accepted results and the 71-fixture recovery batch.

## What remains open in Phase 1

The only open data-quality issue returned by the current live query is `team_identity_merge_evidence_missing`:
- 412 identity mapping rows;
- 230 old IDs still referenced by fixtures;
- 84 old IDs with team-statistic rows;
- 73 old IDs with tactical assessments;
- all 412 old IDs have season-membership rows;
- no per-mapping evidence or approval reference.

No team identity merge or team deletion has been performed. The exact row-level review remains in [team_identity_merge_review.csv](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/team_identity_merge_review_2026-12-21.csv).

## Safety and scope

- All changes were applied only to Neon `rebuild-schema-dev`.
- No main/production branch was modified.
- No fixture or team rows were deleted in this Serie B recovery.
- Results and schedules were promoted through the ingestion pipeline; lifecycle changes used the evidence-backed lifecycle function.
- The two recovery batches and per-fixture evidence are retained for audit.
