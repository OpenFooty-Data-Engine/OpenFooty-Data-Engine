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
| Accepted results | 380 |
| Provisional results | 0 |
| No result row | 0 |
| Total without an accepted result | 0 |

All 380 fixtures now have accepted results. The 26 previously provisional 0-0 draws were re-verified, and the 71 previously unscored fixtures were populated through an evidence-bound ingestion batch.

The 71 previously unscored shells were the postponed Catanzaro–Modena fixture plus all fixtures in Matchdays 32–38. They have since been populated through the evidence-bound ingestion path. All 380 fixtures now have exact kickoff timestamps, accepted regulation results, and completed lifecycle status.

### Recovery research

A match-by-match results archive was located at:
- [TuttoMercatoWeb — Serie BKT 2025/26 calendar and results](https://www.tuttomercatoweb.com/calendario_classifica/serie_b/2025-2026)

It lists the results for Matchdays 31–38, including the postponed Catanzaro–Modena 2–2 and all matches in Matchdays 32–38. The 71 fixture IDs, team pairings, round labels, and researched scores have been reconciled into:

- [Serie B 2025/26 missing-result recovery manifest](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_2025_26_missing_result_recovery_manifest.csv)

The manifest is marked `RESEARCHED_NOT_PROMOTED`. It is not canonical data and must not be treated as promoted results. Separately, the 26 previously quarantined 0-0 draws have now been re-verified against the independent TMW matchday archive and promoted through the controlled evidence-backed result-resolution function; see [the execution report](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_quarantined_zero_zero_reverification_2026-12-21.md).

### Recovery implementation and final verification

Migration 020 added `openfooty.register_existing_fixture_key`, an auditable bridge for pre-existing fixture shells without canonical keys. 189 legacy fixture keys were registered. The 71-result recovery batch promoted 71 result observations and 71 schedule observations; a second batch promoted 130 additional schedule observations. Final live checks show 380/380 accepted results, 380/380 exact kickoffs, 380/380 completed lifecycle records, and zero timezone mismatches. See the [Serie B completion report](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_2025_26_completion_2026-12-21.md).

## 3. Phase 1 status

| Workstream | State |
|---|---|
| Approved Scottish Premiership duplicate fixture reconciliation (44 excess shells) | Complete and verified |
| Three source-conflict groups (Casa Pia, Moreirense, Charlton) | Repaired with verified evidence |
| Five Championship playoff result-conflict groups | Verified/correct |
| Team identity map review | Extract prepared; all merges held |
| Serie B missing-result and kickoff recovery | Complete: 380/380 accepted results, exact kickoffs, completed lifecycle |
| Serie B exact kickoff/lifecycle repair | Complete: 380/380 exact kickoffs and completed lifecycle |
| Remaining fixture anomaly/deletion manifest | Open |
| Migration-history/function reproducibility audit | Verified through migration 020 |

**Evidence-quality backlog:** resolved. All 380 accepted results and all 380 current schedule observations now have verified evidence, with 0 provisional rows. See the [completed evidence verification report](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/serie_b_2025_26_evidence_verification_backlog_2026-12-21.md). The [team identity risk audit](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/team_identity_merge_risk_audit_2026-12-21.md) details the remaining merge evidence gap.

**Safety boundary:** no team merge or unapproved fixture deletion was performed. Result and schedule repairs used the controlled evidence-backed resolution functions and ingestion pipeline; no ad hoc direct SQL canonical result or lifecycle updates were made.


## Final continuation status

- Serie B 2025/26 is complete and source-verified: 380/380 accepted results, 380/380 exact kickoff timestamps, 380/380 completed lifecycle records, 380/380 verified schedule evidence, and 380/380 verified result evidence. The early-season 179 kickoff times were corrected by +60 minutes against official Lega B programme PDFs; the old schedule observations remain non-current history.
- The Serie B evidence-verification DQ issue is resolved.
- The only remaining open DQ issue is `team_identity_merge_evidence_missing`.
- The full 412-row mapping review is [here](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/team_identity_merge_review_2026-12-21.csv); the 81 low-dependency exact-name subset is [here](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/team_identity_low_dependency_exact_name_candidates_2026-12-21.csv); the risk audit is [here](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/fix/migration-013-fixture-identity/diagnostics/team_identity_merge_risk_audit_2026-12-21.md).
- No team merge or unapproved fixture deletion was performed. Team consolidation remains gated on independent mapping evidence and explicit approval.
