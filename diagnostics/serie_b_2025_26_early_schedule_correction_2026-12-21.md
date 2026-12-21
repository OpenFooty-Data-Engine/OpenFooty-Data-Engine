# Serie B 2025/26 early-season kickoff correction — 2026-12-21

**Database:** Neon `openfooty` / `rebuild-schema-dev`  
**Repository branch:** `fix/migration-013-fixture-identity`

## Finding

The 179 current early-season schedule observations (Matchdays 1–18, excluding the postponed Juve Stabia–Bari fixture whose recovery date had already been corrected) were compared fixture by fixture with official Lega B matchday programme PDFs.

- 179/179 fixture identities matched.
- 179/179 stored local kickoff times were exactly 60 minutes earlier than the official programme.
- 179/179 stored UTC kickoff timestamps were exactly 60 minutes earlier than the official programme.
- 0 unmatched fixtures.
- 0 fixtures with a different offset or a different discrepancy.

This was a systematic one-hour error in the provisional OpenFootball schedule data.

## Correction

All 179 fixtures were corrected by adding 60 minutes to both the local kickoff and UTC timestamp, using the exact official programme value. The corrections were submitted through one atomic `neon-ai-ingestion-v1` batch; the existing schedule observations were retained as non-current history.

- Batch ID: `edc7e71c-398f-44f8-9cdc-e3fbb22abdde`
- Batch status: `accepted`
- Schedule observations: 179
- Promoted: 179/179
- Evidence classification: `verified`
- Confidence: 0.99
- Method version: `phase1-serie-b-early-schedule-official-pdf-v1`

The row-level correction ledger, including old and corrected local/UTC values and the new evidence IDs, is [here](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_2025_26_179_early_schedule_corrections_executed.csv).

## Official Lega B programme documents

- Matchdays 1–3: [official programme PDF](https://tccdb-storage.tcccdn.com/storage/documenti/4e/4eb587665ef3f2c491bd4a4e40e060d8.pdf)
- Matchdays 4–12: [official programme PDF](https://tccdb-storage.tcccdn.com/storage/documenti/8f/8f1aa8aa1460d85f744f27b7e1749235.pdf)
- Matchdays 13–18: [official programme PDF](https://tccdb-storage.tcccdn.com/storage/documenti/92/92c4ca63fc86390e7f756421440549b1.pdf)

The postponed Juve Stabia–Bari fixture was excluded from the 179-row correction because its current schedule had already been replaced with the official 4 December recovery date.

## Final season evidence verification

| Measure | Final |
|---|---:|
| Accepted results with verified evidence | 380/380 |
| Current schedules with verified evidence | 380/380 |
| Current schedules with provisional evidence | 0 |
| Exact kickoff timestamps | 380/380 |
| Completed lifecycle | 380/380 |
| Current schedule timezone mismatches | 0 |

Current schedule source distribution: 321 official Lega B records and 59 TuttoMercatoWeb records. Accepted result source distribution: 379 TuttoMercatoWeb records and 1 official Lega B record.

The DQ issue `serie_b_evidence_verification_backlog` is now resolved with evidence record `58e28885-e819-4dd1-b8cd-bbeb4b95e56b`.

No fixture rows were deleted or recreated. No direct SQL update was used to alter canonical kickoff fields; all schedule corrections were promoted through the ingestion pipeline.
