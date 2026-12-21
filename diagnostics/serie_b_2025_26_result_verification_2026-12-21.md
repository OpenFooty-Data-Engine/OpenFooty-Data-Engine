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

The 283-row evidence ledger is [here](https://github.com/OpenFooty-Data-Engine/OpenFooty-Autonomous-Agents/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_2025_26_283_results_full_archive_verification.csv).

## Final result evidence distribution

| Source | Verified accepted results |
|---|---:|
| TuttoMercatoWeb full-season archive | 379 |
| Official Lega B match record | 1 |
| Provisional OpenFootball evidence | 0 |
| **Total** | **380** |

## Remaining evidence backlog

Result evidence verification is complete. The remaining Serie B evidence issue concerns schedule observations only:

- 201 current schedule observations have verified evidence (142 official Lega B, 59 TuttoMercatoWeb).
- 179 current schedule observations still use provisional OpenFootball evidence.
- Those 179 are in Matchdays 1–18 (one Matchday 10 postponed fixture has already been replaced with official recovery-date evidence).

The DQ issue `serie_b_evidence_verification_backlog` remains open with `provisional_result_evidence=0` and `provisional_schedule_evidence=179`. Do not close it until the 179 early-season schedule observations are independently checked.
