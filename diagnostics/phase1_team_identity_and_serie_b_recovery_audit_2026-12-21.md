# Phase 1 continuation — team identity and Serie B recovery audit

**Audit date:** 2026-12-21  
**Database target:** Neon `openfooty`, branch `rebuild-schema-dev`  
**Repository branch:** `fix/migration-013-fixture-identity`  
**Scope:** read-only audit and recovery manifest preparation. No team IDs were merged, no fixture rows were deleted, and no Serie B results were promoted in this step.

## 1. Team identity map — current state

The existing `openfooty.team_identity_merges` table contains:

| Measure | Count |
|---|---:|
| Mapping rows | 412 |
| Distinct old team IDs | 412 |
| Distinct canonical team IDs | 266 |
| Old IDs still referenced by fixtures | 230 |
| Old IDs with team-statistic rows | 84 |
| Old IDs with tactical-assessment rows | 73 |
| Old IDs with season-membership rows | 412 |

The mapping table currently has only `old_team_id`, `canonical_team_id`, `old_name`, `canonical_name`, and `merged_at`. It has no per-mapping evidence ID, approval reference, reviewer, or decision status. The current data therefore cannot prove that every mapping was individually verified or approved.

### High-risk examples from the live database

| Old team name | Canonical name | Old fixture refs | Old team-stat rows | Old tactical rows |
|---|---|---:|---:|---:|
| Wrexham | Wrexham AFC | 46 | 140 | 48 |
| Norwich City | Norwich City FC | 46 | 140 | 48 |
| Watford | Watford FC | 46 | 140 | 48 |
| Birmingham City | Birmingham City FC | 46 | 140 | 48 |
| Sheffield United | Sheffield United FC | 46 | 140 | 48 |
| Bristol City | Bristol City FC | 46 | 136 | 48 |
| Burnley | Burnley FC | 46 | 136 | 48 |
| Derby County | Derby County FC | 46 | 136 | 48 |
| Swansea City | Swansea City AFC | 46 | 136 | 48 |
| Charlton Athletic | Charlton Athletic FC | 46 | 136 | 48 |
| Millwall | Millwall FC | 46 | 136 | 48 |
| Portsmouth | Portsmouth FC | 46 | 136 | 48 |
| Southampton | Southampton FC | 46 | 136 | 48 |
| Middlesbrough | Middlesbrough FC | 46 | 136 | 48 |

These are not automatically safe to merge merely because the names are similar. The rows have material fixture, statistics, and tactical dependencies. A merge would need a dependency-by-dependency transfer and conflict check, plus evidence for the identity itself.

### Additional map integrity flags

- 198 old-team records have no country code.
- 393 canonical-team records have no country code.
- 208 old IDs still appear in fixtures from season label `2026/27`.
- The live map has no evidence/approval columns.
- No fixture in the current audit was found with both a mapped old ID and its mapped canonical ID in opposing slots; this does not establish that all mappings are correct.

**Decision:** keep all 412 mappings in review-only status. Do not execute a bulk merge. The existing CSV review extract remains the row-level reference.

## 2. Serie B 2025/26 missing results

The live database currently contains 380 Serie B fixtures:

| State | Fixtures |
|---|---:|
| Accepted results after re-verification | 309 |
| Provisional results | 0 |
| No result row | 71 |
| Total without an accepted result | 71 |

Before the latest repair, 26 provisional 0-0 rows and 71 absent result rows accounted for the 97 fixtures without accepted results. The 26 provisional rows have now been independently re-verified and restored as accepted; 71 fixtures remain without any result row.

The 71 completely unscored fixture shells that remain are concentrated in:
- one postponed Matchday 31 fixture: Catanzaro–Modena;
- all ten fixtures in each of Matchdays 32–38.

All 71 no-result fixture shells have no exact kickoff in the prediction view and have lifecycle status `unknown`. Their schedule observation is linked to the OpenFootball 2025/26 dataset record `11234304-e2d6-46b4-85c5-a7b5e16cefca`, whose structured claim explicitly says 283 scored and 97 unscored. That dataset is therefore the source of the completeness gap, not a reason to infer the missing outcomes.

### Recovery research

A match-by-match results archive was located at:
- [TuttoMercatoWeb — Serie BKT 2025/26 calendar and results](https://www.tuttomercatoweb.com/calendario_classifica/serie_b/2025-2026)

It lists the results for Matchdays 31–38, including the postponed Catanzaro–Modena 2–2 and all matches in Matchdays 32–38. The 71 fixture IDs, team pairings, round labels, and researched scores have been reconciled into:

- [Serie B 2025/26 missing-result recovery manifest](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_2025_26_missing_result_recovery_manifest.csv)

The manifest is marked `RESEARCHED_NOT_PROMOTED`. It is not canonical data and must not be treated as promoted results. Separately, the 26 previously quarantined 0-0 draws have now been re-verified against the independent TMW matchday archive and promoted through the controlled evidence-backed result-resolution function; see [the execution report](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_quarantined_zero_zero_reverification_2026-12-21.md).

### Why the results have not yet been promoted

The current ingestion promotion function resolves result observations through `canonical_entity_keys` using the fixture's canonical `fixture_key`. The live audit found only 26 fixture-key registry entries for the entire Serie B 2025/26 season, so the existing promotion route cannot resolve the 71 unscored fixture shells by their current IDs. Bypassing this by directly inserting accepted results would undermine the ingestion/evidence trail.

A safe next step is to add an auditable legacy-fixture key registration mechanism for existing fixture IDs, validate all 71 target fixtures against their season/team/round identity, and then submit the result observations through the existing evidence-bound ingestion batch and promotion flow. Exact kickoff and lifecycle repair must be handled separately through schedule evidence; matchday result listings alone are not enough to invent kickoff timestamps.

## 3. Phase 1 status

| Workstream | State |
|---|---|
| Approved Scottish Premiership duplicate fixture reconciliation (44 excess shells) | Complete and verified |
| Three source-conflict groups (Casa Pia, Moreirense, Charlton) | Repaired with verified evidence |
| Five Championship playoff result-conflict groups | Verified/correct |
| Team identity map review | Extract prepared; all merges held |
| Serie B missing-result research | 26 quarantined 0-0 results restored; 71-row recovery manifest prepared, not promoted |
| Serie B exact kickoff/lifecycle repair | Open |
| Remaining fixture anomaly/deletion manifest | Open |
| Migration-history/function reproducibility audit | Open |

**Safety boundary:** no team merge, no unapproved fixture deletion, and no direct canonical result or lifecycle update was performed during this audit.
