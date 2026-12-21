# Serie B 2025/26 — full accepted-result evidence verification

**Executed:** 2026-12-21  
**Database:** Neon `openfooty` / `rebuild-schema-dev`  
**Repository branch:** `fix/migration-013-fixture-identity`

## Result

All 283 accepted results that previously relied on provisional OpenFootball evidence were cross-checked fixture by fixture against the [TuttoMercatoWeb Serie B 2025/26 matchday archive](https://www.tuttomercatoweb.com/calendario_classifica/serie_b/2025-2026).

| Measure | Count |
|---|---:|
| Provisional-evidence accepted results checked | 283 |
| Exact score matches | 283 |
| Score mismatches | 0 |
| Unmatched fixtures | 0 |
| New fixture-specific verified evidence records | 283 |
| Controlled result resolutions | 283 |

The comparison covered every provisional result in Matchdays 1–31. The 26 previously quarantined 0–0 draws and the 71 previously missing results had already been separately re-verified or promoted, so all 380 accepted results now have verified evidence.

## Controlled evidence update

For each of the 283 matching fixtures:
- retained the existing accepted result row and result ID;
- created a fixture-specific evidence record with fixture ID, result ID, matchday, teams, regulation score, source URL, and SHA-256 content fingerprint;
- classified the new evidence as `verified` with confidence 0.97;
- attached the new evidence using `openfooty.resolve_fixture_result_conflict`;
- did not change any score.

The 283-row evidence ledger is [here](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_2025_26_283_results_full_archive_verification.csv).

## Final result evidence distribution

| Source | Verified accepted results |
|---|---:|
| TuttoMercatoWeb full-season archive | 379 |
| Official Lega B match record | 1 |
| Provisional OpenFootball evidence | 0 |
| **Total** | **380** |

## Schedule evidence verification completed

The remaining 179 early-season schedules were checked against official Lega B programme PDFs. All 179 fixture identities matched; every stored local and UTC kickoff was exactly 60 minutes early. All were corrected through the accepted ingestion batch `edc7e71c-398f-44f8-9cdc-e3fbb22abdde`, with previous observations preserved as non-current history. See the [early schedule correction report](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_2025_26_early_schedule_correction_2026-12-21.md) and [179-row correction ledger](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_2025_26_179_early_schedule_corrections_executed.csv).

The DQ issue `serie_b_evidence_verification_backlog` is resolved with zero provisional result or schedule evidence. Final verified totals: 380/380 accepted results and 380/380 current schedules.
