## 2 December 2026 — offline fixture review packet expanded

- Main-branch workflow [#46813587182](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46813587182) successfully rebuilt the existing retained-artifact fixture review packet and exported the human-review worksheet. It used the exact retained OpenFootball artifact (run #46219666784, artifact #15293800014); no provider requests or source collection were performed.
- The expanded worksheet contains **2,916 unique fixture rows across eight competitions**: 30 previously audited rows preserved unchanged and 2,886 explicitly unaudited rows appended. Competition counts: Bundesliga 306, Championship 552, Premier League 380, La Liga 380, Ligue 1 306, Serie A 380, Eredivisie 306, Primeira Liga 306.
- All 2,916 rows remain `selection_ready=false`, identity review pending, schedule lifecycle unknown and confirmation unconfirmed. All require current-schedule reconfirmation; all 2,916 source timezone fields are blank. All review decision fields are blank. No canonical fixture/team IDs, mappings or schedule approvals were created.
- The 30 audited rows retain 30/30 official fixture-identity corroborations, 29 official kickoff-time verifications and one broadcaster-only time. OpenFootball clock outcomes: 9 match, 12 mismatch, 8 missing and 1 broadcaster-only match. These are historical cross-check results, not current schedule confirmation.
- Raw source status counts across the 2,916 rows: 441 completed and 2,475 unknown. The packet has 2,916 unique review keys and no missing source record/team hashes.
- Artifact #15572103647 contains the original 30-row packet, the 2,916-row expanded packet and `fixture_human_review.csv`. The CSV preserves evidence and leaves reviewer/decision fields blank.

## 2 December 2026 — P12.2 retained fixture audit and SoS recheck

- **Engine PR #1120 merged**: added an offline integration regression test for the committed cross-source fixture candidate snapshot. It validates all 380 rows against the build report: 329 exact-kickoff candidates, 51 blocked kickoff conflicts, 0 approved links, 380 unreviewed timezone assumptions, both source namespaces, record hashes, null canonical fixture IDs and absent review metadata. Engine tests and Ruff passed in workflow run [#46813183292](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46813183292); offline qualification passed in [#46813183230](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46813183230).
- **Latest canonical SoS offline build** [run #46812832011](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46812832011) used the already-retained 11footy artifact only. It reports 760 history inputs, 0 projected history rows, 270 target fixtures, 270 blocked targets and 0 emitted features. The registry itself validates (156 canonical teams, 294 source links, 156 memberships), but the selected 11footy namespace has 0 approved exact-scope links. This confirms the current identity-link blocker; it does not indicate a producer or bundle-transport failure.
- The OpenFootball README and dataset document date/time fields but do not define a timezone for the source records. Therefore the candidate builder's Europe/London interpretation remains explicitly an assumption, not an independently source-reported timezone. All 380 rows remain `UNREVIEWED`; the 51 kickoff conflicts remain blocked.
- No provider calls, new collection, identity approvals, canonical fixture IDs, predictions or training were performed.

## 2 December 2026 — P12.1 catalogue pin and P12.3 identity review gate

- **App PR #711 merged**: corrected the P12.1 candidate queue's engine scope-catalogue path to the committed `diagnostics/competition_season_scope_catalogue_2026-12-01.json`, refreshed its exact Git blob SHA (`c61859fb3af7e872056ec23a9fb7b6cc63a6edbb`) and generated timestamp, and rebuilt the three embedded rows from the current engine catalogue. App Python 3.11 compile, full unit tests and entrypoint/import smoke-check passed in workflow run [#46812282950](https://github.com/OpenFooty-Data-Engine/football-prediction-app/actions/runs/46812282950). Superseded app PR #706 was closed.
- **Engine PR #1118 merged**: the provider-neutral identity-registry schema and validator now require two distinct reviewer IDs for any future approved `11footy` source link; whitespace-normalized duplicate identities are rejected and the legacy primary reviewer must be one of the two. Candidate links cannot carry approval reviewer metadata. Existing non-11footy source-link approvals retain their prior single-reviewer contract.
- P12.3 tests now verify the official-membership evidence file's Git blob SHA, exact canonical-team/competition/season membership decision joins for all 20 11footy candidates, and that no 11footy link has been inserted into the identity registry. Engine tests/lint and offline qualification passed in workflow runs [#46812745460](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46812745460) and [#46812745514](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46812745514).
- **Data state unchanged**: 20 11footy source links remain candidates, zero are approved, and the 24 November archive remains stale for current fixture selection. No new collection, registry mutation, approvals, predictions or training occurred.

## 2 December 2026 — P12 coordinated two-repository implementation update

- **P12 overall: TECHNICAL INTERFACES AND VALIDATORS ADVANCED; prediction readiness remains BLOCKED.** No source-to-canonical mapping has been approved and no fixture-scoped optional feature payload is currently eligible.

### P12.1 — app-to-engine competition/season crosswalk

- App PRs #700 and #703/#704 added a read-only CockroachDB evidence exporter and a manual export workflow. Export run [#46771807843](https://github.com/OpenFooty-Data-Engine/football-prediction-app/actions/runs/46771807843) succeeded; artifact #15553431176 contains 4 leagues, 7 seasons, 168 provider links and 3 legacy approval-audit rows. Export JSON SHA-256: `77cb8a86bb7b2fda949463cc17951e12b29f7243bc60a9d5ed131b4a55fa7375`.
- App PRs #705/#707 added a separate review queue with 3 competition candidates and 3 current-season candidates: app repository IDs `sportmonks:8`, `sportmonks:564`, `sportmonks:384` mapped only as candidates to engine `eng-pl`, `es-laliga`, `it-serie-a`, with their 2026/27 season candidates. The engine scope catalogue remains 0/8 prediction-ready and explicitly says no approved app join.
- La Liga 2 remains unmapped; all three 2025/26 app seasons remain unmapped because no corresponding engine 2025/26 scope was found in retained reviewed material.
- The three legacy API-Football audit rows are competition-only and contain no reviewer identity. There are zero season audit rows. They are not two-person approvals.

- Latest live read-only readiness audit [run #46773794280](https://github.com/OpenFooty-Data-Engine/football-prediction-app/actions/runs/46773794280), archived on `diagnostics-reports`: **7/7 competition-season rows `not_ready`, 0 partially ready, 0 prediction-ready and 0 verified upcoming fixtures**. The companion engine bridge reports 0 approved crosswalk mappings and 0 prediction-ready rows; all seven app rows have `MISSING_APP_CANONICAL_IDENTITY`.
- Stored fixture row counts in that audit: Premier League 2025/26 380; Premier League 2026/27 380; Serie A 2025/26 380; Serie A 2026/27 0; La Liga 2025/26 380; La Liga 2026/27 380; La Liga 2 2026/27 11. These are repository row counts, not readiness or daily-volume targets. The La Liga 2 row also reports 22 participating teams and remains blocked.
- Archived report: [competition readiness latest](https://github.com/OpenFooty-Data-Engine/football-prediction-app/blob/diagnostics-reports/reports/competition_readiness/latest.md) and [engine bridge latest](https://github.com/OpenFooty-Data-Engine/football-prediction-app/blob/diagnostics-reports/reports/competition_readiness/engine_bridge_latest.md).

- App PR #708 enforces two distinct reviewer IDs, retained evidence and an explicit UTC review time for approved app-to-engine crosswalk mappings. The pinned crosswalk blob hash was refreshed. The approved crosswalk remains empty.

### P12.2 — additive cross-source fixture identity

- Engine PR #1108 added a versioned schema and fail-closed validator that preserves both source namespaces, source fixture IDs, record hashes, source competition/season IDs, canonical fixture/team/scope and exact UTC kickoff. App PR #698 added the corresponding consumer without weakening P11's exact same-source binding.
- Engine PR #1109 and app PR #699 added the two-distinct-reviewer requirement. Engine PR #1112 and app PR #708 normalize reviewer IDs before uniqueness checks.
- Retained comparison: 329 exact kickoff candidates and 51 kickoff conflicts. None is approved; the exact matches remain candidates and the conflicts remain blocked.

### P12.3 — 11footy source-to-canonical team candidates

- Engine PR #1110 added a non-approving queue of 20 current-season 2026/27 Premier League candidates, each linked to existing canonical team UUID and official membership evidence references with source row hashes.
- All 20 remain `NOT_APPROVED`; exact name equality is a discovery aid, not identity proof. The 11footy snapshot was retrieved 24 November and is stale for current fixture selection. No 2025/26 membership is inferred.

### P12.4 — SoS freshness

- App PR #701 enforces ADP-01's 24-hour maximum age across selected fixture source provenance, schedule evidence, SoS target fixture, home/away history provenance and nested opponent provenance. Missing/invalid, future or stale timestamps block readiness.
- The selected v2 source-record hash must also match the source hash in the approved cross-source registry. The retained 11footy snapshot is stale under ADP-01.

### P12.5 — four fixture-scoped feature contracts

- The P10 bundle continues to publish all four contract entries with explicit `NOT_SUPPLIED`, invalid, mismatched, not-pre-kickoff or scope-unverified states. No missing payload is fabricated.
- **Actual payload delivery remains blocked:** the retained SoS artifact has 0 projected history rows and 0 emitted features; the standings-family scope has no approved app-to-engine crosswalk. No fixture currently satisfies the P12 wrapper acceptance gate.

### P12.6 — bundle-bound registry integration

- Engine PR #1111 embeds the versioned cross-source identity registry in every feature bundle and covers it with the bundle SHA-256. App PR #702 validates and consumes only that bundle-bound registry; a different external registry or external contract payload cannot override it.
- The committed registry currently has zero links. This is intentional and keeps SoS fail-closed.

### Current acceptance blockers

1. Two-person review and approval of the 3 competition and 3 season crosswalk candidates; resolve La Liga 2 and the three prior-season scope gaps with retained evidence.
2. Two-person review of 20 11footy team-link candidates and 329 exact fixture-link candidates; keep 51 kickoff conflicts blocked.
3. A fresh, ADP-01-compliant source snapshot and complete ten-match history evidence.
4. At least one fully reviewed fixture-scoped SoS, standings reconstruction, official standings comparison and table-ranking wrapper, all bound to exact canonical fixture/team/competition/season IDs and provenance.
5. Successful coordinated engine bundle and app readiness validation on a genuinely evidence-complete retained fixture.

No natural collection, provider data writes, crosswalk approvals, predictions, training, ledger writes, TVD changes, model-weight changes or ten-match recency changes were performed in this work.

---

## 2 December 2026 — P11 source-native SoS fixture identity bridge completed

- **P11 — Source-native SoS fixture binding: TECHNICAL IDENTITY BRIDGE COMPLETE; SoS data coverage remains BLOCKED.**
- Engine PR #1106 adds source namespace and source-native fixture ID to the bundle identity; SoS matching checks these against v2 `source_identity`, separately from canonical fixture and team IDs.
- App PR #696 validates the same dual identity against the v2 response and adapted fixture context.
- Engine validation: **1,663 tests + 87 subtests; Ruff passed**. App validation: **1,399 tests passed**.
- Offline inspection of existing canonical SoS workflow artifact #46688352293: 760 history inputs, 0 projected history rows, 0 approved source links, 270 target fixtures, 0 emitted SoS features, 270 blocked targets.
- The existing competition-season catalogue still reports no approved app-to-engine crosswalk. No source links or mappings were fabricated and no natural collection was initiated.
- Detailed review: [P11 source-native SoS fixture binding review](verification/P11_SOURCE_NATIVE_SOS_FIXTURE_BINDING_2026-12-02.md).
- **Next priority: P12 — canonical competition-season crosswalk and retained contract population.**

---

## 2 December 2026 — P10 engine-to-app feature bundle integration completed

- **P10 — Cross-repository evidence bundle and app consumer: TECHNICAL INTERFACE COMPLETE; optional evidence coverage remains BLOCKED.**
- Engine PR #1104 merged: versioned `openfooty-prediction-feature-bundle-v1`, schema, offline builder/CLI, fixture-scoped wrapper lookup, pre-kickoff and exact identity binding, per-payload hashes and explicit missing/invalid/mismatched/not-pre-kickoff/scope-unverified statuses.
- App PR #694 merged: validates bundle schema, request correlation, fixture identity, envelope SHA-256, payload SHA-256 and status/payload coherence; passes contracts through existing consumers into the evidence snapshot before the standard prediction gate.
- Workflow publishes `prediction_feature_contract_bundle_v1.json` alongside unchanged v1/v2 response artifacts. No provider fallback, provider request, prediction, ledger write, imputation or model-weight change is introduced by this interface.
- Engine PR validation: 1,662 tests + 87 subtests; Ruff passed. App PR validation: 1,397 tests passed. App deployment verification: 105 checks passed. Post-merge checks tracked separately.
- **Coverage blocker:** the engine fixture-scoped contract directory currently has no payload wrappers. All four optional entries therefore remain `NOT_SUPPLIED`; standings-family labels remain `SCOPE_UNVERIFIED` until canonical competition/season IDs are independently resolved.
- Detailed review: [P10 feature-bundle integration review](verification/P10_FEATURE_BUNDLE_V1_2026-12-02.md).
- **Next priority: P11 — populate fixture-bound evidence contracts from retained approved artifacts.**

---

## 2 December 2026 — P9 technical controls completed

- **P9 — Prediction ledger, result reconciliation and evaluation integrity: TECHNICAL CONTROLS COMPLETE; actual calibration remains blocked.**
- App PR #692 requires timezone-aware source timestamps and rejects boolean probabilities/scores; naive source kickoffs cannot be treated as UTC.
- App PR #693 persists the standard prediction-action decision and component-readiness evidence with each new prediction record; both join the immutable merge set.
- Existing JSONB ledger writer persists the full record object, including model version, feature snapshot and readiness decision.
- Repository-visible ledger audit: 9 rows; 4 non-empty kickoff values (all naive), 5 missing, 0 timezone-aware; 3 legacy pre-kickoff flags; 2 verified-result rows and 2 score pairs. All nine are ineligible for pre-match evaluation under the strict timestamp rule.
- No retained calibration report; no accuracy/Brier/log-loss conclusion and no model-weight changes.
- Detailed review: [P9 ledger/evaluation integrity review](https://github.com/OpenFooty-Data-Engine/football-prediction-app/blob/main/docs/verification/P9_PREDICTION_LEDGER_EVALUATION_INTEGRITY_2026-12-02.md).
- **Next priority: P10 — cross-repository evidence bundle and release acceptance.**

---

## 2 December 2026 — P8 app feature integration completed

- **P8 — App feature adapter and standard readiness: TECHNICAL INTEGRATION COMPLETE for published OpenFooty v1/v2 contracts; prediction readiness remains BLOCKED.**
- App PR #690 merged: deterministic `openfooty-model-evidence-snapshot-v1`, strict schema, exact fixture/request identity, v1/v2 history aliases, statistics/availability/provenance preservation, v2 home/away evidence and optional contract validation.
- Selected-fixture path archives evidence before the OpenFooty prediction gate. Incomplete or invalid optional contracts force readiness false. No provider fallback, prediction or ledger write.
- Standalone strength-of-schedule, standings-reconstruction, official-standings-comparison and table-ranking artifacts remain `NOT_SUPPLIED` by the current selected-fixture response wrapper. The app records these blockers; no local substitution.
- App main commit `2fe0f8b394f5fdb8ac04dc3da33467f7aef60c4d`: 1,391 Python tests and 105 deployment-verification checks passed.
- Model weights, TVD and 10-match 60/40 recency policy unchanged. All component scores remain null; no partial prediction.
- Detailed evidence: [P8 app completion review](https://github.com/OpenFooty-Data-Engine/football-prediction-app/blob/main/docs/verification/OPENFOOTY_FEATURE_EVIDENCE_SNAPSHOT_V1_COMPLETION_2026-12-02.md).
- **Next priority: P9 — prediction ledger, result reconciliation and evaluation integrity.**

---

## 2 December 2026 — Layer 8 technical controls completed

- **P7 — Player availability (Layer 8): TECHNICAL CONTROLS COMPLETE for retained evidence scope; data coverage and feature readiness remain PARTIAL.**
- Reused existing FPL snapshot collector, pre-kickoff consumer, availability timeline, DataSportsAPI aggregate audit, role/importance evidence contract and player-impact readiness builder.
- Merged fixes: PR #1098 aligned raw status/chance vocabularies; PR #1099 preserved missing counts instead of defaulting to zero; PR #1100 rejected boolean team/player IDs and boolean chance values.
- Retained evidence: five FPL snapshots, 675 unique players, 3,371 records, 275 latest missing news timestamps; four DataSportsAPI team/fixture audits across four competitions, 118 squad records, 17 injury objects, 101 without, zero suspension entries.
- Remaining blockers: FPL EPL-only scope; selected four-team DataSportsAPI sample; missing news timestamps; unreported missing-chance count; canonical player/team/season mapping gaps; no official tactical-role join; no validated expected-minutes, replacement-adjusted or prospective player-impact method; suspension completeness and upstream lineage unresolved.
- Validation on OpenFooty main `29a7483a2bec7fce8c1f03a5e660f2b8dbc46cb8`: 1,655 tests, 87 subtests and Ruff passed.
- 5% model weight unchanged; no score, feature activation, training or prediction. No new player-availability source collection or snapshot write was initiated.
- Detailed evidence: [Layer 8 technical completion review](verification/LAYER8_TECHNICAL_COMPLETION_REVIEW_2026-12-02.md).
- **Next priority: P8 — App feature adapter and standard readiness.**

---

## 2 December 2026 — Layer 7 technical completion

- **P6 — Match statistics (Layer 7): TECHNICAL PIPELINE COMPLETE for retained offline evidence scope.** This is not metric approval or model readiness.
- Reused existing main-branch implementations; no duplicate collector, comparator, lineage linker or coverage audit was created.
- Retained evidence: 11 fixtures across nine competitions; 75 comparison records (63 exact, four rounded, eight conflicts); 11/11 raw hashes verified; 73 raw-item links (51 unique, 22 ambiguous); 17 metric families inventoried.
- Existing raw lineage and comparator preserve period/group, provider-native key/name, kind, higher-is, home/away values and ratio totals; require explicit evidence-backed semantic mappings; preserve ambiguity, missingness and conflicts.
- Remaining blockers: all 17 families unapproved for model use; upstream lineage/official-source independence unresolved; 22 ambiguous raw links; eight comparison conflicts; 13 scalar conflicts; eight historical snapshot-summary/raw-count discrepancies. No metrics activated.
- Validation: OpenFooty main `75d7292b8bb284241b58d7fe333184595d07eee2` has a successful Tests workflow; the current recorded suite is 1,648 tests + 87 subtests with Ruff passing.
- No provider calls, natural collection, canonical writes, feature activation, training, predictions, ledger writes or model-weight changes.
- Detailed evidence: [Layer 7 technical completion review](verification/LAYER7_TECHNICAL_COMPLETION_REVIEW_2026-12-02.md).
- **Next priority: P7 — Player availability (Layer 8).**

---

## 1 December 2026 — coordinated two-repository execution update

- **Governing rule:** ADP-08 records the project owner's blanket authorization for intended project uses of publicly accessible material, including collection, retention, canonical ingestion, analytics, research, training, evaluation, prediction, public-facing app use, redistribution and commercial use. The project owner makes legal/rights decisions; development agents handle technical work only. Technical access controls remain mandatory.
- **Fixture acceptance:** engine PR [#1088](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/1088) merged as `5afb0cae`; the catalogue fixture-count cap is removed. Accept zero or any number of valid fixtures. There is no minimum/maximum daily count, target volume or highlight cap. Quality gates, not fixture volume, govern validation and promotion.
- **Shared contract/read-only adapter:** engine PR [#1089](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/1089) merged as `d3845b8`; app PR [#684](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/684) merged as `be2d48b`. The v2 integration enforces independent 24-hour freshness for fixture observations and reviewed schedule evidence, schedule-derived kickoff, timezone/DST validation and source/schedule conflict handling. Engine CI: 1,596 tests + 87 subtests; app CI: 1,355 tests + 105 deployment smoke checks.
- **As-of standings event safety:** engine PR [#1090](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/1090) merged as `7f992608`. Points deductions now require official primary evidence, exact as-of and knowledge cutoffs, complete-register evidence before absence can mean no deduction, and no-look-ahead handling. Retrospective reconstructions are explicitly not model-feature eligible. CI: 1,610 tests + 87 subtests; Ruff passed.
- **Important operational distinction:** the technical v2 adapter is complete, but the reviewed schedule-evidence v2 snapshot and approved canonical fixture/team/scope registries are still absent; live credential smoke testing remains pending. Fixture selection therefore remains fail-closed. Layer 6 technical deduction processing is complete, but official event adjudication remains partial: 11footy observations are not official disciplinary decisions, the Juve Stabia as-of evidence gap remains, and nine Saudi postponements remain unresolved.
- **Next priority:** P4 — offline audit and technical completion of historical results/form (Layer 5), using retained evidence only. Validate season scope, completed lifecycle, exact identity, scores, chronology, duplicates, corrections, provenance and the last-ten window with latest-five 60% / preceding-five 40%. No new natural collection is required for this work.
- **Other remaining layers:** Layer 6 official standings reconciliation, Layer 7 metric definitions/lineage, Layer 8 player availability, then app feature readiness, ledger and chronological evaluation. See [Execution Priorities — 1 December 2026](EXECUTION_PRIORITIES_2026-12-01.md).
- No natural collection or provider calls were initiated for these code/policy changes. No canonical data was promoted, no predictions or ledger writes were made, and no model weights were changed.

---

## 28 November 2026 — GOAL API multi-competition technical collection enabled

- PR [#877](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/877) merged as [44cb192](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/commit/44cb192d0c0ea97714e484a2e7d69db657317ce3).
- Added `src/openfooty/goal_api_fixture_collection.py`, offline tests, and a daily workflow at 03:47 UTC (06:47 EAT). It searches all 20 configured target competitions, requiring exact competition-name and configured-region matches.
- The seven-day look-ahead covers eight UTC calendar dates. Baseline is 180 requests (20 league lookups + 160 date queries), with a 220-request hard cap, pacing, pagination integrity checks, raw JSON retention, SHA-256 manifests and no automatic retries.
- Ambiguous/unresolved leagues, missing pagination metadata, malformed responses, HTTP errors and incomplete date pages remain explicit. Provider-native IDs and lifecycle values are preserved; no fuzzy mapping or inferred fixture absence.
- First natural capture is scheduled for 29 November at 06:47 EAT. No live multi-competition result exists yet. The previous bounded Ligue 2 trial remains the only live GOAL evidence (9 fixtures; 9/9 official ordered pairings; 8/8 shared Highlightly kickoff matches).
- GOAL is now enabled for recurring **technical fixture collection**, while observations remain quarantined. This workflow does not write to canonical tables, alter provider priority, grant independent-corroboration credit, train the model or create predictions. Legal/publication review is handled separately by the project owner and is not performed by this technical collector.
- Validation on PR #877: 1,089 pytest tests passed; Ruff passed after two formatting fixes; API provider technical qualification and all applicable Buildkite/GitHub checks passed. No live GOAL calls were made by CI.

### Updated execution priorities

1. Inspect the first natural GOAL multi-competition artifact (29 November, 06:47 EAT): resolved competitions, coverage, fixture counts, lifecycle, pagination, UTC/date consistency, duplicate IDs and raw hashes.
2. Inspect the first natural post-merge Layer 4 lifecycle reconciliation run (06:17 EAT) and compare it with GOAL's quarantined capture without treating the latter as independent corroboration.
3. Inspect Layer 8's 28-team adjacent squad audit (07:00 EAT), preserving unknown/stale availability states.
4. Inspect Layer 7 statistics snapshot (07:30 EAT) and continue metric-definition/official comparison.
5. Continue technical GOAL coverage, repeated-snapshot freshness, fixture lifecycle and identity assessment. Do not hold technical collection pending legal review; keep the user's separate legal decision outside the collector.
6. Keep canonical ingestion, training and prediction activation gated until the relevant technical/data-quality criteria are met. Preserve agreed model weights and no-imputation rules.

---

## 28 November 2026 — GOAL API Ligue 2 bounded trial audited

- Manual workflow [#46128369947](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46128369947) completed successfully; artifact [15256249078](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46128369947/artifacts/15256249078). 11/20 requests returned HTTP 200. Exact competition/country resolution selected French Ligue 2 2026/27 after distinguishing three exact-name Ligue 2 leagues across France, Algeria and Tunisia.
- Nine fixture observations, nine unique provider IDs, zero duplicate IDs, zero missing required fields, zero invalid/non-UTC kickoffs, zero query-date mismatches and zero truncated date pages. All nine raw response SHA-256 hashes were independently recomputed and matched the manifest. Artifact ZIP SHA-256 also matches GitHub's artifact digest.
- The official LFP 2026/27 Matchday 14 schedule lists nine ordered pairings; GOAL returned all nine (9/9), including Rodez–Reims, which was absent from the retained Highlightly capture.
- GOAL and Highlightly share eight ordered pairings; all eight UTC kickoff instants match exactly (8/8). GOAL's additional Rodez–Reims observation reports 2026-12-07 19:45Z. The cited LFP schedule confirms the pairing and matchweek, but does not independently establish that exact kickoff.
- This is positive single-competition technical evidence, not broad provider qualification. Upstream lineage/independence remains unknown. GOAL's terms say the service does not grant rights in underlying sports data and users must obtain any required rights-holder authorization; public-app permission is not established.
- Report: [GOAL API Ligue 2 trial audit](verification/GOAL_API_LIGUE2_TRIAL_2026-11-28.md); machine ledger: [JSON](../data/verification/goal_api_ligue2_trial_2026-11-28.json). Raw payloads and response headers remain in GitHub Actions artifact 15256249078.
- **Decision: QUARANTINED_TECHNICAL_CANDIDATE.** No canonical ingestion, provider-priority change, independent-corroboration credit, training, prediction use or model-weight change.

### Next execution priorities

1. Inspect the first natural post-merge Layer 4 run on 29 November for lifecycle-aware reconciliation, per-date coverage, pagination, exact identities, conflicts, raw hashes and publication. The 28 November capture predates PR #857; do not manually dispatch the daily workflow.
2. Inspect the first natural 28-team Layer 8 snapshot and adjacent audit on 29 November. Preserve unknown/stale injury and suspension states; do not infer player clearance from absent records.
3. Inspect the next Layer 7 fixture-statistics snapshot and continue official field-definition and upstream-lineage validation. The 10-fixture/eight-competition sample-size milestone is met, not full Layer 7 qualification.
4. Keep GOAL API quarantined while researching upstream feed lineage, repeated-snapshot freshness/lifecycle, coverage beyond Ligue 2, and rights-holder/publication authorization. Do not spend more requests on this bounded trial.
5. Continue Football Charts qualification against retained official/provider evidence, especially timezone/date-boundary handling, lifecycle and exact fixture identity. Exclude provider model predictions.
6. Keep model integration disabled until all applicable data, chronology, calibration and governance gates pass. Preserve the agreed weights and ten-match latest-five 60% / preceding-five 40% tactical split; no imputation or missing-component weight renormalization.

---

## 28 November 2026 — Football Charts free-tier fixture candidate: first natural capture

- Natural scheduled run [#46120703887](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46120703887) completed successfully; artifact [15253072821](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46120703887/artifacts/15253072821), SHA-256 `96b1bb43e89f8f2bd7227d706440a1cd934cea442f87e8627c725169c60d657d`.
- The no-key collector made 15/15 successful requests across 15 domestic competitions, retaining 248 scheduled fixtures; 138 fall within the next seven source-calendar dates. Duplicate fixture rows: zero. This is descriptive candidate discovery only; no daily fixture minimum applies.
- The provider's documented UTC contract was used to derive normalized kickoff UTC for all 248 rows because no row supplied a provider-native `kickoff_utc`. Cross-competition/date-boundary empirical timezone validation remains pending; original date/time values remain preserved.
- 240 raw fixture rows contain provider model predictions; those values were not imported or used.
- The provider catalogue omits five project targets: UEFA Champions League, UEFA Europa League, UEFA Conference League, FIFA World Cup and AFCON. It also advertises the no-key free tier as personal/research only, not for public apps/sites/bots/channels; public deployment therefore requires separate permission/plan or a different eligible source.
- Raw responses and response headers are retained on the private `source-archive` branch at `football-charts/fixtures/2026-11-28/`. Dated report: [Markdown](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/diagnostics-reports/diagnostics/football-charts/fixtures_2026-11-28_run_46120703887.md) and [JSON](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/diagnostics-reports/diagnostics/football-charts/fixtures_2026-11-28_run_46120703887.json).
- Status remains **CANDIDATE_ONLY**. No canonical ingestion, provider promotion, training, prediction or use of provider model probabilities. Next qualification work: compare exact ordered team pairings and kickoff instants against existing provider/official observations; empirically validate timezone handling across competitions and date boundaries; assess lifecycle/freshness and source lineage; resolve the five missing targets. Respect the provider's no-key limits (25 requests/day/IP, 20/minute; this collector used 15 requests, four-second spacing, no retries).

### Updated execution priorities

1. User launches the bounded GOAL API Ligue 2 manual trial; inspect raw evidence, hash manifest, exact Rodez–Reims coverage and stop/error behavior. GOAL remains a candidate until lineage, quality and competition scope are qualified.
2. Inspect the first natural post-merge Layer 4 run and artifact for lifecycle-aware reconciliation; the 28 November capture predates PR #857.
3. Qualify Football Charts against retained official/provider observations, especially UTC/date-boundary behavior, exact fixture identity, lifecycle and freshness. Keep it quarantined and exclude provider model predictions.
4. Inspect the first 28-team Layer 8 natural snapshot and adjacent audit; then extend official injury/suspension and timestamp validation.
5. Continue Layer 7 metric-definition and upstream-lineage work after the 10-fixture/eight-competition sample milestone; keep xG definitions separate unless equivalence is demonstrated.
6. Keep all source observations quarantined and prediction/training disabled until every applicable quality and governance gate passes.

---

## 28 November 2026 — GOAL API Ligue 2 bounded trial harness

- Added a manual, quarantine-only technical trial for the GOAL API Ligue 2 candidate.
- The trial resolves Ligue 2 by exact competition name and France country, then queries a bounded 7/10/14-day UTC date window.
- It preserves raw response bodies/hashes and provider-native IDs, validates UTC kickoff/date consistency and status, and stops on 401/403/429 or local request cap without retry.
- The Actions workflow requires the repository secret GOAL_API_KEY. If it is absent, the script emits SKIPPED_MISSING_API_KEY and makes zero requests.
- No live provider requests have been made; GitHub secret presence has not been inspected; the 20-competition scope remains unqualified. No canonical ingestion, provider promotion, independent-corroboration credit or prediction use.

## 28 November 2026 — GOAL API discovered for Layer 4 source gap

- GOAL API is recorded as a technical candidate, not a qualified provider.
- Its public France Ligue 2 coverage page lists 224 upcoming 2026/27 fixtures; this is a reason to test the source against the missing Rodez–Reims observation, not proof that this fixture is returned.
- The official API documents league lookup, date-filtered fixtures, UTC kickoffUtc, status and pagination. The provider advertises a free 1,000-request/day plan.
- No live API requests were made because GOAL_API_KEY is not configured. Upstream lineage/independence and full 20-competition coverage remain unverified.
- Discovery report: [GOAL API Layer 4 source discovery](verification/GOAL_API_FIXTURE_SOURCE_DISCOVERY_2026-11-28.md).
- Next step: run the bounded manual trial once GOAL_API_KEY is configured. No canonical ingestion, provider promotion or prediction use.

## 28 November 2026 — Bundesliga xG model-definition comparison expanded

- Added a second official Bundesliga xGoals comparison: Werder Bremen 3–3 Borussia Mönchengladbach.
- DataSportsAPI expectedGoals: 1.47–2.71; official Bundesliga xGoals: 2.52–3.09.
- Combined with Schalke–Stuttgart, two fixtures show differing values; the xG model definitions are not proven equivalent. This is not an adjudicated provider error or a direct accuracy score.
- Report: [two-fixture xG model-definition comparison](verification/DATASPORTSAPI_BUNDESLIGA_XG_TWO_FIXTURE_COMPARISON_2026-11-28.md).
- No xG feature activation, training, prediction or model-weight change.

## 28 November 2026 — Layer 8 squad sampling and audit automation

- PR [#865](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/865) merged: DataSportsAPI squad sampling now defaults to two teams per competition (28 sampled teams from the current 14 alias-register groups), with a 54-request local cap and unchanged 6.1-second pacing/no-retry rate-limit handling.
- PR [#866](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/866) merged: aggregate-only adjacent squad audit module and tests.
- PR [#867](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/867) automates the comparison against the latest prior snapshot in the append-only archive, and includes JSON/Markdown diagnostics in the Actions artifact and archive.
- No player-level identifiers or free-text injury descriptions are emitted by the audit. Provider injury/suspension observations remain unverified; no prediction/training use or canonical ingestion.

## 28 November 2026 — DataSportsAPI adjacent squad snapshot audit

- Compared 27 November and 28 November snapshots for the same 14 sampled teams: 403→404 player records, 403 matched, one added, none removed.
- Listed injury records changed 34→33; 18 matched players had an injury-record change (13 listed→listed, three listed→none, two none→listed). One status transition was `out → dayToDay`.
- Suspension entries changed 1→0; one matched player's suspension record changed.
- Latest injury timestamps: all 33 present; no future timestamps, missing expected-return values or expected-return dates before the snapshot.
- Aggregate-only audit emits no player IDs, names or free-text injury descriptions. These remain provider observations, not verified availability.
- Script and tests: `scripts/datasportsapi_squad_change_audit.py`, `tests/test_datasportsapi_squad_change_audit.py`. Report: [DataSportsAPI squad change audit](verification/DATASPORTSAPI_SQUAD_CHANGE_AUDIT_2026-11-28.md).
- No canonical ingestion, impact scoring, training or prediction use.

## 28 November 2026 — Layer 7/8 recurring snapshot review

- FPL adjacent snapshots: 674/674 player records matched, 77 had tracked changes, missing news timestamps 283→280, zero future-dated news timestamps and zero validation errors. Aggregate-only; no names, IDs or free-text news emitted.
- DataSportsAPI squad/standings: 40/40 requests; standings 13/13 mapped leagues; sampled squads 14/14 teams; 404 players, 33 with listed injury, zero suspension entries. One sampled squad per selected competition is not full coverage.
- DataSportsAPI fixture statistics: 12/12 responses, 12 fixtures across 12 competitions, 1,565 statistic entries and 51 provider-native fields. This is field availability, not official metric validation.
- Reports: [Layer 7/8 snapshot review](verification/LAYER7_8_SNAPSHOT_REVIEW_2026-11-28.md) and machine-readable evidence JSON.
- No canonical ingestion, prediction activation, training use or model-weight change. Missing values remain missing.

## 28 November 2026 — Layer 7 and Layer 8 natural collection evidence

### DataSportsAPI standings and squad snapshots

Scheduled run [#46109721054](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46109721054) completed at 04:55 UTC. It used 40/40 bounded requests: 13 current-season lookups, 13 standings snapshots and 14 squad snapshots. All 13 mapped competitions returned a standings snapshot; 14 sampled teams returned squads containing 404 player records, 33 listed injury entries and zero suspension entries. This is a one-team-per-competition sample, not complete squad coverage. A missing injury entry is not a fitness clearance; zero suspension entries does not prove absence of suspensions. No canonical ingestion, player-impact score, training or prediction use occurred. Artifact [15248712565](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46109721054), SHA-256 `38e4c9434c7335416e74e986b0fad2eeb35435de8c8627f23fe9cd704e5b4790`.

### DataSportsAPI match-statistics snapshots

Scheduled run [#46112318603](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46112318603) completed at 05:29 UTC. It used 12/12 requests across 12 recent finished fixtures, returning 1,565 provider-native statistic entries and 51 distinct metric keys. Coverage includes possession, shots, passing, defensive actions, goalkeeper metrics and expected-goal fields where supplied. These remain provider observations; this run did not independently validate metric definitions or official values. The existing official-validation ledger remains separate and still needs the 10-fixture/five-competition target. No canonical ingestion or prediction use occurred. Artifact [15250780488](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46112318603), SHA-256 `0fa7c493e854216ab593587a67de3116f8f00a3e3ff6ecaab06bddf10c8f9dcf`.

### FPL availability snapshots

Latest scheduled FPL collection [#46083824704](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46083824704), retrieved 27 November at 23:40 UTC, retained 674 player records across 20 Premier League teams. Adjacent-snapshot comparison matched all 674 records, with 77 records showing at least one tracked field change, zero additions/removals, 13 status changes, 14 next-round chance changes, six news timestamp changes and 280 missing news timestamps in the newer snapshot. No future news timestamps or validation errors were found. The report is aggregate-only and does not emit player IDs, names or free-text news. Changes are source observations, not verified availability. Artifact [15238646262](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46083824704), SHA-256 `68eb941fec91ddbb3b7f67b5af7c114ffa6c72dac9a8f713bb354aa1597bec9e`.

### Layer 4 lifecycle implementation — live verification pending

The 28 November free-tier qualification [#46106135919](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46106135919) ran before lifecycle-aware reconciliation PR [#857](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/857) was merged. Its 480-row evidence base is therefore a pre-implementation capture. The active-only classifier and tests are now on `main`; the next scheduled qualification is the first live post-merge validation. Until that run succeeds and its artifact is inspected, classify the code as merged/unit-tested but live-verified pending.

### Next work

1. Inspect the next post-merge Layer 4 qualification artifact and verify active/postponed/unknown lifecycle totals against raw rows.
2. Extend player availability beyond the current one-team-per-competition DataSportsAPI sample; separately validate injury and suspension evidence and timestamp freshness.
3. Expand official statistics validation toward at least 10 fixtures across five competitions, keeping provider-native metric definitions distinct.
4. Keep all observations quarantined until identity, provenance, freshness and quality gates pass.

## 28 November 2026 — source replacement and natural collection reliability recheck

### ESPN seven-competition quarantine run

PR [#659](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/659) is merged: the adapter, tests, source controls, target inventory, capability matrix and documentation were updated together to add Bundesliga `ger.1` and UEFA Champions League `uefa.champions`. Bounded official sample checks remain 57/57 ordered pairings and 57/57 published kickoff instants across the seven configured slugs. Additional samples: `ger.1` 8/8, `ned.1` 8/8, `sco.1` 6/6, `tur.1` 7/7, `uefa.champions` 9/9, `eng.2` 8/8 (published sample only), and `esp.1` / `ita.1` 9/9 pairings each with timezone unresolved. These are bounded samples, not full-season or lifecycle qualification.

Natural ESPN run [#46070395524](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46070395524) completed on 27 November at commit `ee2c2c9217193321e1a2e3a6a3208863dff0beb5`, job `140745682956`, runner `blacksmith-2vcpu-ubuntu-2604-an6mmwu6xb445pxh`. It made 49 requests for the seven-day look-ahead (hard ceiling 50 per run) and returned 68 fixtures / 68 unique event IDs, zero duplicate event IDs, zero duplicate natural keys and 68/68 timezone-valid kickoffs. Status counts were 1 completed, 4 live and 63 scheduled. No `uefa.champions` event appeared in this particular seven-day window; the earlier official 9/9 UCL sample remains bounded evidence, not a coverage failure or full-season claim.

The same-scope snapshot comparison moved from 67 to 68 fixtures: 1 added, 0 missing from the current window, 5 status changes, 0 kickoff changes, 0 time-validity changes and 0 identity changes. Missing rows are not treated as cancellations and no source value was auto-corrected. Raw ESPN payload retention is false; storage is quarantine-only; canonical ingestion, training and prediction are false. Artifact [15233175473](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46070395524) is retained for 90 days; ZIP SHA-256: `f4af585f7a989a4342262680ca2e8c22a2b114884bac6f86c0373d3608909fe0`. Append-only JSON, Markdown and metadata are on `diagnostics-reports` under `diagnostics/espn/runs/2026/11/27/run_46070395524_attempt_1.*`.

The 50-request limit is enforced per seven-day look-ahead run. The workflow is scheduled daily, so this is a per-run ceiling, not a separate rolling 50-calls-per-calendar-week ledger.

### OpenFootball baseline and two subsequent natural comparisons

The first post-change natural OpenFootball run [#45721787817](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45721787817) on 25 November had no restored OpenFootball cache: `baseline_available=false`, 2,916 fixture records and no change counts. It established the baseline. The next natural run [#45911886284](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45911886284) restored that baseline and performed a genuine same-scope comparison: 2,916 unchanged identities, zero payload-hash changes and zero duplicate fixture IDs. The following natural run [#46083064277](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46083064277) restored the 26 November snapshot and again compared 2,916 current fixtures against 2,916 previous fixtures: 2,916 unchanged, zero changed identities, zero payload-hash changes, zero duplicate IDs and zero requests made by the diff.

Run #46083064277 completed on commit `ee2c2c9217193321e1a2e3a6a3208863dff0beb5`, job `140786274830`, runner `blacksmith-2vcpu-ubuntu-2604-4vv67y3cjcwabnry`. OpenFootball succeeded for all 8 files: 2,916 fixtures, 441 results, 156 teams and 394,101 raw bytes; no source file failed. OpenLigaDB was skipped with `SKIPPED_SOURCE_SWITCH_OFF` and `provider_requests_attempted=0`. Artifacts [15238175603](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46083064277) (ZIP SHA-256 `f50a2ee2e9393725703746b6e61e98dce0177d441055fbd23ce4ec8bbf3f39ba`) and [15238200574](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46083064277) (source-switch skips) are retained for 90 days. Durable JSON/Markdown are on `diagnostics-reports` at `diagnostics/runs/2026/11/27/run_46083064277.{json,md}`; publication commit: `de969527f6f4211c1068514bd4b5f07f1a1a38f7`.

The combined run's overall report is `PARTIAL` because the local current-season coverage summary contained zero normalized rows; this does not negate the successful OpenFootball collection and snapshot comparison. The run started about 52m39s after its 22:40 UTC schedule, marginally beyond the 46–52 minute inspection target. No manual dispatch or rerun was used. OpenLigaDB history and correction overlays remain untouched.

### 20-competition coverage and source boundaries

The primary 28 November DataSportsAPI / Highlightly / football-data.org capture observed future records in 14/20 targets. It retained 10,394 provider observations; 480 identity/time-valid future observations entered reconciliation, of which 470 were active scheduled and 10 were provider-marked postponed. After lifecycle filtering, 393 active identity groups comprised 72 exact cross-provider matches, 2 kickoff-conflict groups, 319 source-only groups and 0 ambiguous duplicate groups. The two Serie B kickoff conflicts were checked against the official Lega B calendar: DataSportsAPI matches both official UTC instants; Highlightly conflicts. Raw provider values remain unchanged. The official Saudi Pro League schedule matches all 12 active DataSportsAPI `notstarted` rows; nine additional rows remain postponed, not upcoming.

The official LFP Ligue 2 Matchday 14 calendar lists nine fixtures. Eight Highlightly pairings match; Rodez Aveyron Football–Stade de Reims is the one official fixture absent from the provider capture. The LFP listing does not publish exact kickoff times, so no kickoff adjudication is claimed. Ligue 2 remains single-provider in the primary capture. See [the 28 November coverage report](verification/LAYER4_FREE_TIER_PROVIDER_COVERAGE_2026-11-28.md) and [machine-readable matrix](../data/verification/layer4_free_tier_provider_coverage_2026-11-28.json).

The report's 15/20 combined figure includes a separate historical API Ninjas trial sample. For this checkpoint the primary three-provider figure remains 14/20; the API Ninjas trial is retained as historical evidence only, is not a reusable feed approval, and was not repeated. No paid or trial API call was made by this review. Scheduled free-tier qualification run [#46106135919](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46106135919) used existing configured DataSportsAPI (45), Highlightly (44) and football-data.org (3) requests; it retained 10,394 observations and a 480-row future reconciliation subset. No new account, key or secret was created or changed. StrikerAPI was not queried. Cross-provider agreement is not proof of independent upstream lineage.

A read-only screen found [Reep's CC0 register](https://reep.football/data/) as a possible identity crosswalk only: its published release is a provider-ID bridge register, not a fixture/score feed, and its own licence notes that CC0 can waive only rights Reep holds. No Reep download or API request was made; it is not counted as an independent fixture source. football-data.org Free and StrikerAPI Free remain candidates only; neither is promoted.

### Official schedule checks still held

- CAF's official material still distinguishes the 2027 finals from the qualifiers. The qualifiers draw was held in May 2026 and qualifier windows run September–October, November and March 2027. CAF's 19 June announcement says the finals draw host was still to be determined for March 2027; no finals draw or match-by-match finals schedule was found in the official CAF updates reviewed through 28 November. Do not treat qualifier fixtures as AFCON finals fixtures. References: [CAF AFCON news](https://www.cafonline.com/afcon) and [CAF one-year countdown](https://www.cafonline.com/afcon2025/news/one-year-to-kick-off-countdown-to-totalenergies-caf-africa-cup-of-nations-ke-tz-ug-27/).
- The latest dated official Bundesliga scheduling announcement found (5 November 2026) confirms exact dates and kick-off times only through Matchday 18. No official Matchday 24 exact-date/time publication was found; all nine existing Matchday 24 differences remain unverified. Do not auto-correct them. Reference: [Bundesliga fixture-time announcement](https://www.bundesliga.com/en/bundesliga/news/confirmed-kick-off-times-dates-2026-27-fixtures-23955/).

### CI and current decision

PRs [#657](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/657) and [#660](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/660) are merged; the test/lint pilot and daily collection/ESPN runner migration are operationally verified. Current main test run [#46113433683](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46113433683) on SHA `0ee4518d6fa9372eb00beb37c110745df0d4dd70`, job `140881833942`, used `blacksmith-2vcpu-ubuntu-2604-6dwwlrado7yv7d72`: 1,061 pytest tests passed, Ruff passed, and artifact `15250133624` (SHA-256 `c491712fcf232866756bdd6aa2230edae2cae7e099f2628b5e06883003edc337`) was published. Fork PRs still use `ubuntu-latest`; the test workflow retains its fallback. PR #856 keeps API-provider PR qualification offline-only and the API Ninjas live probe manual-only. PR #857 adds lifecycle-aware reconciliation; unknown and non-active states fail closed while raw statuses remain preserved.

Blacksmith runner dispatch and repository connection are proven by actual jobs, but the organization's Free quota and remaining minutes are not visible in the dashboard evidence available here. Do not claim zero billing. Keep fallbacks and schedules; do not select paid usage, overages or upgrades. The free-tier provider-qualification workflow remains on GitHub-hosted Ubuntu pending quota confirmation. CircleCI remains inert; PR #653 remains stale/open and untouched.

**Layer 4 remains IN PROGRESS.** The 20-target matrix, bounded official samples, natural snapshot comparisons and lifecycle-aware matching are stronger evidence, but they do not establish full-season coverage, two independent upstream origins, full lifecycle qualification, or all freshness/identity/kickoff/status acceptance gates. No source was promoted; no model weights, training or prediction changed.

---

## 28 November 2026 — Ligue 2 official calendar cross-check

- The official LFP 2026/27 calendar lists nine Matchday 14 fixtures for the weekend of 4 December.
- Highlightly supplied eight ordered pairings; all eight appear in the official calendar. Rodez Aveyron Football–Stade de Reims is the one official pairing not observed in the provider capture.
- The LFP calendar listing does not adjudicate exact kickoff timestamps. Ligue 2 remains single-provider in the primary capture.
- Evidence is included in the merged Layer 4 coverage report: [LFP calendar cross-check](verification/LAYER4_FREE_TIER_PROVIDER_COVERAGE_2026-11-28.md).

## 28 November 2026 — lifecycle-aware fixture reconciliation

- Evidence from the 28 November free-tier capture shows 480 future identity/time-valid observations, of which 470 are active scheduled and 10 are provider-marked postponed (nine Saudi Pro League, one Scottish Premiership).
- Active-only matching yields 393 identity groups: 72 exact cross-provider matches, two kickoff conflicts, 319 source-only groups and zero ambiguous duplicate groups. The all-observation group count (403) remains separately visible.
- This change preserves every raw provider lifecycle value and row-level provenance, but only recognized active scheduled states enter the upcoming-fixture matching catalogue. Postponed, cancelled, abandoned, suspended, live, completed and unknown states are held; unknown states fail closed.
- Implementation: PR [#857](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/857). Supporting official schedule and lifecycle evidence: merged PR [#854](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/854).

## 28 November 2026 — CI repair applied to Layer 4 evidence PR

- PR [#856](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/856) merged successfully after all GitHub Actions and Buildkite checks passed.
- API provider pull-request qualification is now offline-only; the bounded API Ninjas live probe and artifact upload are isolated in a manual workflow.
- Revalidation of this report PR is being triggered against the updated base. No fixture evidence or conclusions changed.

## 28 November 2026 — lifecycle-aware fixture counts and Saudi schedule check

- The 480 future identity/time-valid observations include 10 provider-marked postponed rows: nine Saudi Pro League and one Scottish Premiership. Active scheduled subset is 470.
- Excluding postponed rows from active-fixture matching yields 393 active identity groups: 72 exact cross-provider groups, two kickoff conflicts, 319 source-only groups and zero ambiguous duplicates.
- The official Saudi Pro League schedule verifies all 12 DataSportsAPI `notstarted` rows in the capture window by ordered pairing and exact UTC kickoff. Nine additional Saudi rows are marked `postponed` and remain history/evidence, not upcoming fixtures.
- Next implementation priority: lifecycle-aware reconciliation. Preserve provider-native statuses, count active scheduled separately, exclude postponed/cancelled/abandoned and unknown states from the active fixture catalogue, and retain all raw provenance.
- Official schedule: [Saudi Pro League fixtures](https://www.spl.com.sa/en/fixtures-results) and [2026/27 Matchweek 14 PDF](https://images.spl.com.sa/image/private/fl_attachment/prd/m54jmnwpd2embhoz8bvb.pdf).

## 28 November 2026 — official Serie B kickoff adjudication

- The two raw DataSportsAPI/Highlightly kickoff conflicts in the 28 November qualification report were checked against the official Lega B Matchday 15 calendar.
- Juve Stabia–Benevento: official 5 December 19:30 CET = 18:30 UTC; DataSportsAPI matches exactly, Highlightly is 4h30 early.
- Pisa–Sampdoria: official 4 December 20:30 CET = 19:30 UTC; DataSportsAPI matches exactly, Highlightly is 18h30 late.
- Raw provider observations remain unchanged. The official adjudication is record-specific and does not change global provider priority.
- Official sources: [Lega B Matchday 15](https://www.legab.it/seriebkt/calendario/2026-2027/stagione-regolare/15), [Juve Stabia schedule](https://www.legab.it/seriebkt/calendario/2026-2027/stagione-regolare/juve-stabia).

## 28 November 2026 — API Ninjas / TFF Süper Lig cross-check

- The primary DataSportsAPI/Highlightly/football-data.org eight-day capture has zero Süper Lig observations.
- A separate retained API Ninjas trial returned seven scheduled Süper Lig fixtures for 28–30 November. All seven ordered pairings and UTC kickoff instants match the official TFF Matchweek 13 schedule after explicit team-name variant review and Türkiye UTC+3 conversion.
- This raises combined retained fixture-observation coverage to 15/20 targets while leaving the primary three-provider matrix at 14/20. No canonical team IDs were assigned and no provider/source priority was changed.
- Evidence: API Ninjas run [#46052427098](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46052427098), artifact [15224309620](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46052427098); official [TFF Matchweek 13 fixture list](https://www.tff.org/Default.aspx?hafta=1&hafta=15&hafta=17&hafta=18&hafta=19&hafta=29&hafta=34&hafta=5&hafta=6&hafta=7&hafta=8&hafta=9&kulupID=3604&pageId=198).

## 28 November 2026 — 20-competition free-tier fixture coverage

- Scheduled qualification run [#46106135919](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46106135919) completed successfully for the 28 November–6 December UTC window.
- The run queried DataSportsAPI, Highlightly and football-data.org. Initial qualification retained 10,394 observations with unique provider IDs and valid identity/time fields; 480 future target observations entered reconciliation.
- The 20-competition matrix reports future observations in **14/20** targets, with 403 exact fixture identity groups, 72 exact cross-provider match groups, two kickoff conflict groups, 329 source-only groups and zero ambiguous duplicate groups.
- The two Serie B kickoff conflicts (Juve Stabia–Benevento and Pisa–Sampdoria) remain held. Exact cross-provider matches are corroboration candidates, not official schedule verification or proof of independent upstream lineage.
- UEFA Champions League, Europa League and Conference League had no observations in this capture window; FIFA World Cup 2026 is complete; AFCON 2027 finals fixtures await publication. Süper Lig also had no observations and remains an unresolved coverage question pending official-calendar review.
- No daily fixture minimum applies. No canonical ingestion, source-priority change, training or prediction activation occurred.
- Durable report: [Layer 4 20-competition coverage](verification/LAYER4_FREE_TIER_PROVIDER_COVERAGE_2026-11-28.md); machine-readable matrix: [JSON](../data/verification/layer4_free_tier_provider_coverage_2026-11-28.json). Raw response bodies and hashes remain in artifact [15247049886](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46106135919).

## 27 November 2026 — Football Charts / ESPN candidate reconciliation

- PR [#849](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/849) merged to `main` as `9a283599b28378af6f9631be793e4a594c78b25d`. The durable report is [Football Charts–ESPN reconciliation](FOOTBALL_CHARTS_ESPN_RECONCILIATION_2026-11-26.md), with machine-readable evidence at `data/verification/football_charts_espn_candidate_reconciliation_2026-11-26.json`.
- Football Charts natural run [#45775326885](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45775326885): 15/15 competition requests succeeded; 221 unique fixture slugs; 130 source-date rows in the seven-day window; peak daily count 57, so the 90-per-day target was not met. No verified UTC kickoff exists for any of the 221 rows.
- Fourteen Football Charts rows have a source-slug date / `match_date` discrepancy (six Segunda División, eight Saudi Pro League). These are unresolved metadata differences; no rescheduling or lifecycle change is inferred.
- Comparison with ESPN natural run [#45704665610](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45704665610) found 20 strict ordered-name matches and 47 non-accepted candidate correspondences across six shared competitions. Five candidate pairs have differing source-calendar / ESPN UTC dates, all in Serie B. Football Charts has not yet been independently checked against official schedules in this audit.
- Combined artifacts represent 16/20 target competition names; UEFA Europa League, UEFA Conference League, FIFA World Cup and AFCON remain absent. ESPN still has five unknown lifecycle rows pending post-fix natural confirmation.
- Both feeds remain quarantine-only. No canonical team IDs, fuzzy links, source promotion, training or prediction were enabled. Football Charts provider model probabilities remain excluded.
- **Next:** inspect subsequent naturally scheduled Football Charts and ESPN artifacts; establish Football Charts timezone semantics; adjudicate slug/date and Serie B date discrepancies against official schedules; expand official reconciliation and measure deduplicated per-day fixture coverage. Do not manually dispatch collectors as acceptance evidence.

> **Current policy and status — 30 November 2026:** The project owner explicitly authorizes redistribution and commercial use in addition to the blanket public-access rule. Publicly accessible sources are within the owner's authorization when public-access evidence is recorded. Do not bypass technical access controls. Source lifecycle labels and model_readiness flags remain distinct from record-level quality; source switches gate new network retrieval only; explicit excluded operations, provenance, identity, freshness, completeness and model-readiness checks remain enforced. Current policy: `docs/PUBLIC_ACCESSIBILITY_COLLECTION_POLICY.md`; controls: `config/source_controls.json` and `docs/source_capability_matrix.v2.json`. OpenFootball football.json (`openfootball`) and Football.TXT (`openfootball_football_txt`) remain separate source IDs; Football.TXT is still quarantined for freshness/quality reasons.

## 27 November 2026 — source replacement and collection reliability

- **ESPN seven-competition expansion:** PR [#659](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/659) is merged. The adapter, request-budget tests, source controls, capability matrix and competition documentation include Bundesliga `ger.1` and UEFA Champions League `uefa.champions`. The seven-competition official sample is 57/57 ordered pairings and 57/57 published kickoff instants, including `ger.1` 8/8 and `uefa.champions` 9/9. These remain bounded samples, not full-season or lifecycle qualification. The seven-day window is 49 requests under the 50-request hard cap.
- **Natural ESPN run inspected:** run [#45704665610](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45704665610), job `139523442640`, succeeded on commit `3d7507e8f58ffa1022436f8cba9750e5d11cdfeb` on Blacksmith. It made 49 requests and returned 72 fixtures / 72 unique event IDs: 6 completed, 2 live, 59 scheduled, 5 unknown. Artifact `15064821538` (7,418 bytes; ZIP SHA-256 `69ec322b1e59ec574d3d0428fc94433c74d2b76fddd0364d65869c408d0f4d1c`) has 90-day retention. Its previous snapshot was the five-competition run #45510064083, so the reported 19 additions, 6 missing-from-window rows, 4 status changes and zero kickoff/time-validity/identity changes are preserved as a **cross-scope historical diff**, not accepted as a seven-competition baseline or same-scope change measure. The five unknown rows were UCL `STATUS_SECOND_HALF`; PR #705 corrected the parser's state-based live fallback, but post-fix natural confirmation remains pending.
- **Durable ESPN publication and snapshot restoration:** the reliability branch adds append-only JSON/Markdown/metadata publication to `diagnostics-reports` for natural `schedule` runs on `main`. It also resolves the actual unexpired previous artifact name (including attempt suffix) instead of assuming an unsuffixed name, and compares only matching season/competition/window scopes. These changes are not deployed until reviewed and merged; later natural publication and a genuine seven-competition diff remain pending.
- **Daily combined collection:** the natural collection schedule remains 22:40 UTC / 01:40 EAT. Inspect only after the 46–52 minute delivery lag. The private workflow-run list was inaccessible in this review; the latest combined-run ID, SHA, jobs, artifact and durable publication are therefore **unverified**, not assumed failed or absent. No workflow was dispatched or rerun.
- **Open-matchday:** owner-directed `HELD` / switch `OFF`. No scheduled or manual fixture CSV requests. Preserve historical snapshots, declarations, hashes and correction overlays; do not revisit Issue #115 or count the aggregator as independent.
- **Blacksmith:** actual runner eligibility is evidenced by the successful natural ESPN job. Remaining Free quota is not visible through the connected GitHub integration and remains unverified; no paid plan, overage, upgrade or GitHub billing claim is made. CircleCI remains inert and is not the migration target.
- **Independent-source screen:** no new independent free source cleared lineage, rights and coverage gates. football-data.org Free and StrikerAPI Free remain candidates only; their upstream provenance/aggregation and reuse rights remain unresolved, so neither receives independent-source credit. SportStatsAPI is also an aggregator with confidential upstream suppliers. The screen itself created no account/key and made no new request; the separate scheduled qualification run #45939359065 recorded three football-data.org calls, which do not change its candidate-only status. Details: [free-source screen](FREE_SOURCE_SCREEN_2026-11-27.md).
- No model weights, canonical source promotions, training or prediction were changed. **Layer 4 remains IN PROGRESS.**

## 26 November 2026 — Understat tactical archive retrieved, audited and retained

- **Merged changes:** PR [#746](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/746) added bounded archive retrieval; PR [#749](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/749) corrected the details-ZIP audit and added offline re-audit/archival. PR #749 merge commit: `a240cb4815cd7b20d3832ae58fc34dbf5a5bef6d`.
- **Retrieval evidence:** GitHub Actions run [#45814481608](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45814481608) fetched the pinned 2025/26 Understat archive index once and 15 files (fixtures, shots, details ZIP for five top domestic leagues): 16 total requests, all HTTP 200, zero retries, no access-control bypass, 10,413,242 bytes. Index SHA-256 matched `069180b493837dda7dcd83e7f353790e4338bc500461418d66918680cc0d835f`; all 15 file SHA-256 values and sizes match metadata.
- **Corrected structural audit:** the details ZIPs contain README + 10 CSV datasets (not JSON). The corrected re-audit passed ZIP CRC, required-member, CSV schema, file hash/size, index-count and identity checks: 1,752/1,752 fixtures, 44,138/44,138 shots, zero orphan shots, duplicate shot keys, missing shot keys, duplicate fixture IDs/keys, or fixtures without shot maps. Status is **CANDIDATE_ONLY**, not feature/model qualification.
- **Permanent private retention:** workflow [#45815956808](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45815956808) reused the existing artifact with zero provider requests, force-added the 15 raw files to `source-archive/xgtables/understat/files/2025/2026-11-26/raw/`, and published the corrected report to `diagnostics-reports/diagnostics/xgtables/understat_files_2026-11-26_reaudited.json` and `.md`.
- **Historical feature coverage:** 22,254 match events; 3,504/3,504 team-match-log rows (100%); 1,440/1,752 match-statistics rows (82.19%, complete within returned rows); 51,924 player-match histories; 159 formation rows (EPL only); 33 team-tactical-breakdown rows (La Liga only); zero player-profile breakdown rows. Empty optional datasets and event-specific missingness remain explicit.
- **xG qualification:** team-level xG/xGA/npxG/npxGA/xpts/PPDA/deep fields are complete in team-match logs. Fixture/team-log xG agrees exactly for 1,750 unflagged matches. Two matches (Real Oviedo–Villarreal and Lorient–Lille) have missing fixture xG and `totals_unreliable=true`; do not backfill them. Per-shot `understat_xg` differs from team totals by more than 0.02 in 588 fixtures; do not promote shot-level xG until explained/validated.
- **Model boundary:** the archive is 2025/26 only. It can support scoped historical research, but it does not supply uniform formation/tactical coverage or a qualified 2026/27 replacement. No canonical ingestion, feature promotion, training, scoring or prediction activation. Original weights and the latest-five 60% / previous-five 40% split remain unchanged.
- **Completed-results row classification:** the four excess Football Charts rows are now classified against official competition reports: one Bundesliga relegation-playoff leg, two Ligue 1 relegation-playoff legs, and one Red Star–Rodez Ligue 2 playoff row mislabelled as Ligue 1. Preserve source rows but exclude playoff/misclassified rows from regular-season league features. See Issue [#160](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/160).
- **Fixture-source screening:** API Ninjas is rejected because its free terms prohibit storage and use to operate a competing software/database/service. football-data.org is a 12-competition free-tier candidate only; it requires a token and further rights/coverage/official-sample qualification. No adapter added. See Issue [#654](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/654).
- **CI caveat:** the GitHub Actions archive job succeeded, but the separate Buildkite check for that custom archive workflow reported “Exited with status 1”; its Buildkite log page is inaccessible through the current integration. The discrepancy is recorded on PR [#653](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/653). The pytest/Ruff parity checks and GitHub Actions main test passed; do not treat the Buildkite workflow-check discrepancy as resolved.

## 26 November 2026 — governance, historical-source and tactical-source follow-up

- **Private-use policy consistency:** PR [#719](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/719) corrected collection report semantics. PR [#741](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/741) aligned the README and OpenFootball promotion documentation with the governing blanket private-use policy and restored the missing offline Understat archive audit module already imported by the test suite. PR #741 passed its pull-request test/Ruff checks and was merged as `ed470c1b62b703671c9d23c87663b10f807af167`; post-merge main CI was still running at this checkpoint. No source switch, canonical dataset, model weight or prediction behavior changed.
- **Understat/xGTables index evidence:** the one-request index probe returned HTTP 200, 19,490 bytes, SHA-256 `069180b493837dda7dcd83e7f353790e4338bc500461418d66918680cc0d835f`, and 321 archive paths. Exact 2025/26 target coverage is 30 paths (six each) across Premier League, La Liga, Serie A, Bundesliga and Ligue 1. Raw index and report are archived at `source-archive/xgtables/understat/index/2026-11-26/`. No historical data files were downloaded; per-file hashes, row counts, identity, chronology, missingness and official samples remain outstanding. Candidate remains quarantine-only.
- **Football Charts historical snapshot replay:** the pinned 2026.10 CSV (76,991 rows) was replayed offline. Its five top-flight 2025/26 target subsets contain 1,756 rows with no duplicate date/ordered-pair keys, no full-time score arithmetic errors and parseable supplied kickoff UTC values. Bundesliga (307) and Ligue 1 (309) exceed their standard 306-match schedules by four rows combined and need explicit fixture-stage classification. Goal-time values are missing on 116 rows in this subset. This is not an official validation sample or independent upstream corroboration. Issue [#160](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/160) tracks source qualification; Issue [#712](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/712) records its potential role as a 2025/26 results replacement candidate.
- **Frozen reconciliation:** Issue #712's original 139-row alias dictionary and exact row membership were not recoverable from tracked repository artifacts. The 241-row exploratory roster-alias comparison remains separate; the frozen 139/102 baseline is unchanged. Do not fabricate an alias map to reproduce the count.
- **Model boundary:** no feature promotion, canonical result promotion, training, weighted scoring or prediction activation. Original weights and the last-ten 60/40 recency split remain unchanged.

## 26 November 2026 — Open-matchday collector status (superseded 27 November: HELD/OFF)

- Open-matchday's existing collector was already implemented for 17 allowlisted 2026/27 competition files. It fetches only public GitHub CSV/metadata files, does not call upstream providers, preserves raw payloads and SHA-256 hashes, and leaves native fixture IDs, status and kickoff UTC null when the source does not provide them.
- The source's public-access evidence remains recorded, but the owner's later explicit operational direction is to keep the collector HELD with its network switch OFF. No new fixture CSV requests are authorized; retained snapshots and correction overlays remain available offline.
- The collector still writes quarantine snapshots only. No canonical ingestion, feature activation, training or prediction is triggered. Public redistribution and commercial use remain separate.
- Kickoff convention remains a material quality limitation: publisher documents fixed CET-1 (UTC+1), while fixture files do not supply a timezone ID. Preserve source date/time and do not derive UTC until independently validated.
- **Next Open-matchday collection:** none while the owner-directed HOLD/OFF remains in force. Do not dispatch or call its fixture CSV endpoints. Reconsider only after explicit owner reauthorization.

## 26 November 2026 — latest priority progress
- **Completed-score cross-check:** 139 completed results matched between Open-matchday and the separate OpenFootball/Football.TXT dataset across five competitions; 139/139 full-time scores agreed. The matched Open-matchday result rows expose per-row source tags (110 fixturedl, 29 openligadb). OpenFootball's files were last committed 22 September, and 102 OpenFootball completed rows did not match under the strict key and remain unresolved. This is historical consistency evidence, not live freshness or complete upstream independence.

- **Official fixture reconciliation:** PR research branch now records 47 upcoming fixtures across five competitions matched against official Premier League, DFB, Ligue 1, Liga Portugal and LALIGA schedules. All 47 ordered pairings and official kickoff instants matched. The publisher's fixed UTC+1 clock is consistent in this sample: 28 rows equal official CET local time; 19 rows are one hour ahead of official GMT/WET. A separate correction overlay preserves raw source values and records verified UTC instants. This is a bounded overlay only; no source-wide promotion or model activation.


- **Bounded ESPN/11footy fixture reconciliation:** PR [#702](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/702) merged as `b8e1ead6da1aa827f5f467fbaf4779b88270c719` after successful GitHub Actions tests. Ten Premier League scheduled fixtures matched 10/10 ordered pairings and 10/10 exact UTC kickoffs. This remains a single-competition, ten-fixture sample—not full source qualification. 11footy upstream lineage remains unproven; its played slice is stale after 8 November and its scheduled rows are not prediction-ready.
- **Player-availability role context:** PR [#703](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/703) merged as `f27f472fab7c28825b3b21130493fb9860878dee`; GitHub Actions run [#45705594487](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45705594487) passed tests and Ruff. Team aggregates now expose season minutes/starts by next-round availability chance and position, plus missingness counts. These are descriptive role/context proxies only; no expected minutes, player-impact score or prediction input is emitted.
- **Next source priority:** inspect the next natural seven-competition ESPN artifact after its normal schedule; verify its snapshot diff and durable diagnostics publication. The first post-expansion natural run is already recorded above. Do not manually dispatch collectors.
- **Next feature priorities:** broaden fixture/result reconciliation, then design and validate tactical compatibility and availability impact using eligible pre-kickoff data. The current 11footy played archive and FPL bootstrap snapshot do not provide the historical freshness/availability evidence needed to calibrate those scores. Keep original weights unchanged and scoring/training/prediction disabled.

## Current Priority 1 — Replace unreliable fixture sources and move daily collection to Blacksmith (25 November 2026)

- **Governing permission rule (updated 30 November 2026):** public accessibility = blanket project-owner authorization for discovery, collection, retention, canonical ingestion, analytics, research, training, evaluation, prediction, redistribution and commercial use. Do not bypass technical access controls; preserve provenance and apply record-level data-quality checks.
- **Active data scope:** current season plus immediately preceding season only. Previous-season completed results may supply team/opponent strength, home/away baselines and form features. Prediction fixture requests remain current-season only. Keep the last-10 form window (latest five 60%, preceding five 40%); do not extend into older seasons or impute missing coverage.
- **OpenLigaDB retired for new network collection.** Its source switch is OFF. Historical observations, provider IDs, hashes and correction overlays remain unchanged. Natural combined collection run [#45510528068](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45510528068) confirmed the switch OFF and zero provider requests.
- **Natural ESPN baseline verified:** run [#45510064083](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45510064083) succeeded on five competitions with 35 date-scoped requests, 59 fixtures and 59 unique event IDs (53 scheduled, 6 completed). Snapshot comparison recorded 33 additions, one event missing from the current window (not treated as cancellation), zero kickoff/status/identity changes and 26 time-validity changes. This is a successful sample, not full-season qualification.
- **ESPN expansion:** PR [#659](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/659) is merged. Bundesliga and UEFA Champions League are included in the seven-competition quarantine adapter, with a 49-request seven-day window under the 50-request cap. The first natural post-expansion artifact is run #45704665610; its 72 unique event IDs and snapshot diff are recorded above. ESPN remains quarantine-only; full-season coverage and lifecycle qualification are not established.
- **Blacksmith runner migration:** PRs [#657](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/657), [#658](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/658) and [#660](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/660) are merged. The ESPN natural run #45704665610 confirms a Blacksmith runner was eligible and executed. The actual Free quota balance remains unverified because the dashboard is not accessible here; no overage/upgrade is authorized. The current workflow runner labels and fallback remain in place.
- **StrikerAPI Free:** remains a candidate only. No account/key has been created and no API request is authorized by the current direction. Its public rights page permits storage and model research while an account is open, but it describes combined public sources and archives without a per-dataset source list; do not count it as independent corroboration. Existing manual-only qualification scaffolding does not activate the source.
- **Reporting:** the combined collector's durable diagnostics branch remains the expected publication path, but the latest natural run is unverified. ESPN artifact retention is 90 days; append-only ESPN branch publication is pending review/merge of the reliability branch and a successful later natural run.
- Do not manually dispatch or rerun scheduled collectors, create duplicate schedules, purchase credits or upgrade plans. CircleCI configuration remains inert and is not the migration target; use the configured Blacksmith managed-runner path only after Free quota is verified.

## Current model-feature engineering priorities (25 November 2026)

- **Pre-match team form / goals / venue features:** PR [#662](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/662) is merged. The reusable `pre-match-team-features-v1` builder enforces current+previous-season scope, strict kickoff and source-retrieval as-of boundaries, last-ten form with latest five 60% / preceding five 40%, goals for/against, home/away venue splits, provenance and explicit incomplete coverage. Post-merge Blacksmith CI run [#45614407204](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45614407204) passed 782 tests and Ruff.
- **Strength of schedule / opponent strength:** PR [#664](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/664) is merged. The versioned builder rates each historical opponent strictly as of that historical match's kickoff, then aggregates the target team's ten opponent ratings using 60% / 40%. Post-merge Blacksmith CI run [#45615449717](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45615449717) passed 791 tests and Ruff. It remains a feature module, not yet wired into production prediction.
- **Tactical profiles:** PRs [#675](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/675) and [#687](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/687) are merged. Playing-style, defensive-activity and attacking-profile metrics are implemented from distinct measurement layers, with 60/40 last-ten aggregation and strict pre-kickoff selectors. Tactical compatibility remains descriptive (home/away contrasts and directional attack-versus-defence context); no scalar compatibility score is emitted until its interaction formula is documented, validated and calibrated. The retained 11footy played slice ends 8 November, so it is stale for later targets; do not claim prediction readiness from it.
- **Player availability:** PR [#688](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/688) adds leakage-safe Premier League FPL snapshot observations. It records status, position, chance-of-playing, news timestamps and season minutes/starts as context only; no team-impact score is emitted. FPL does not provide a historical availability archive in this implementation, and other competitions are unsupported/unknown. The next diagnostic increment groups season minutes and starts by next-round availability chance and position to expose role-importance context without scoring or activating the 5% weight.
- **Unified feature record:** PR [#690](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/690) is merged. It joins temporal, opponent-strength, tactical and optional availability components for one exact fixture, retains source hashes and missingness, and fails closed. Weighted scoring, training and prediction remain disabled. Preserve the original weights and do not activate them until feature completeness, freshness, chronology and calibration are evidenced.

## Historical OpenLigaDB LaLiga 2026/27 fixture identity status (24 November 2026; source retired)

- The 380-row `la1/2026` payload contains 240 ordered pairings corroborated against the official La Liga calendar and 140 rows with at least one out-of-roster Dutch participant. Four official clubs are missing from the provider roster: Athletic Club, Atlético de Madrid, CA Osasuna and FC Barcelona. Four foreign clubs appear: AFC Ajax, AZ Alkmaar, Excelsior Rotterdam and SC Cambuur.
- Fixture-level audit statuses are now `ROSTER_MATCH` for 240 rows and `OUT_OF_ROSTER_TEAM` for 140 rows. The aggregate `ROSTER_MISMATCH` status is descriptive data-quality metadata only; it does not globally hold the 240 identity-matched rows or impose a private-use permission gate. Raw observations remain preserved.
- The provider snapshot is missing 140 official La Liga fixture pairings. The 140 out-of-roster OpenLigaDB event IDs are recorded in `data/corrections/openligadb_laliga_fixture_identity_overlay_2026-11-24.json`, with disjoint outcomes: 1 wrong La Liga identity (event 85382), 127 unresolved other-competition rows, 11 schedule-pairing mismatches and 1 provisional Eredivisie candidate (event 85670).
- The adapter now writes 380 `provider_fixture_identity_audits` and 140 separate OpenFootball CC0 `model_feature_fixture_additions`. The reference additions include 32 explicit local-time strings with timezone unverified and 108 date-only rows; no UTC conversion or raw-provider mutation occurs.
- The identity reconciliation portion of Issue #77 is complete. The separate 240-fixture kickoff audit remains open in Issue #88.
- Kickoff audit: 83 exact raw-provider kickoff instants are verified; 17 additional official scheduled-time corrections are represented in the separate model-feature overlay (10 Matchdays 14–15, six Matchday 16, one Matchday 23); 140/240 rows still lack exact official kickoff evidence. The 17 overlay rows are not considered durably persisted until the natural scheduled collector run. No time is imputed.
- The secondary OpenFootball CC0 comparison found 55 shared explicit kickoff times matching and zero mismatches. Sixteen date-only reference rows differ by one day; they are not treated as verified provider errors. OpenFootball is not ground truth for La Liga fixture identity.
- The official LALIGA terms are retained as source context; under the project rule, public accessibility covers private internal use. Public redistribution and commercial use remain separate. The official calendar was used for internal identity verification; its full fixture list is not reproduced in this repository.
- Current project policy is public accessibility = blanket permission for private internal use. Technical access controls gate new retrieval only; lifecycle labels and model_readiness flags are informational, not private-use blockers. Record-level identity, freshness, completeness, score, kickoff and leakage checks determine usable rows/features. Public redistribution and commercial use remain separate.

## Historical OpenLigaDB UEFA correction and coverage status (24 November 2026; source retired)

- The Champions League collector now uses the correct `ucl` shortcut. The incorrect `ucl2026` shortcut returned 32 rows all dated 8 September; the correct endpoint returns 144 unique fixtures (72 completed, 72 upcoming), with no missing league-phase fixtures.
- Regulation-time result extraction is strict; ambiguous or duplicate result kinds remain quality flags. Match-specific model-feature corrections are separate from raw observations.
- EPL stale lifecycle and Bournemouth–Brentford score corrections remain model-feature overlays; raw provider observations are preserved.
- No model weights were changed and no prediction was run.

## Archived OpenLigaDB publication-dependent checks (superseded 25 November 2026)

- La Liga: 163 exact kickoff instants remain unverified; retain unknowns without imputation.
- 2. Bundesliga: 144 exact kickoff times are absent from the current OpenLigaDB snapshot. The [Bundesliga/DFL legal notice](https://www.bundesliga.com/en/bundesliga/info/legal-notices) prohibits automated access, analysis and downloads, particularly for AI training; do not scrape it or use it as a model-training feed. Keep times unknown until they arrive from OpenLigaDB or another source whose terms permit the intended use. This is an external publisher-term constraint, not a project-level permission gate.

## Official schedule date-only updates — 24 November 2026

- **LALIGA Matchday 17:** all 10 official match pages found display 20 December 2026 but no kickoff time (10/10 date-only, 0/10 exact times).
- **LALIGA Matchday 18:** all 10 official match pages found display 3 January 2027 but no kickoff time (10/10 date-only, 0/10 exact times). RCD Espanyol's official site explicitly says Espanyol–Barcelona kick-off is not confirmed.
- **LALIGA Matchday 20:** seven first-party pages checked display 17 January 2027 but no kickoff time (7/7 checked date-only; this is not a complete 10-fixture round audit).
- **2. Bundesliga Matchday 19:** DFB Datencenter lists all nine pairings in a 29–31 January 2027 date window but no exact day/time. Matchday 16 already has exact official times.
- These are date-only updates, not kickoff corrections. No timezone or UTC instant is inferred; raw provider timestamps and model-feature kickoff overlays remain unchanged.
- Source evidence and row-level limitations are recorded in Issues [#88](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/issues/88) and [#115](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/issues/115).

## Correction manifest preflight — 24 November 2026

`data/corrections/openligadb_corrections_2026-11-24.json` contains 43 entries with 43 unique correction IDs and 43 unique event IDs, no duplicate IDs, and no missing basis/source URLs. It contains 14 score correction rows, 17 LaLiga kickoff overlays, one Bundesliga kickoff overlay (event 83298), one UEL kickoff overlay (Celje–Olympiacos), three halftime adjudications and eight UCL team-356 identity quarantines. This is a manifest integrity check only; it does not prove durable persistence. The next natural `Collect Football Data` run is scheduled for 24 November 2026 22:40 UTC (25 November 2026 01:40 EAT). It remains the persistence acceptance evidence; do not manually dispatch.

## Historical OpenLigaDB team ID 356 evidence (24 November 2026; source retired)

Two of eight UCL match-detail records (87445 and 87480) now show team ID 356 as FC Barcelona; six still show Excelsior Rotterdam. The Eredivisie team catalogue still lists ID 356 as Excelsior. All eight UCL rows and six LaLiga rows remain in identity review; no global remap or raw rewrite is made. See [Issue #171](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/issues/171) and the [updated UEFA crosswalk](OPENLIGADB_UEFA_TEAM356_BARCELONA_CROSSWALK_2026-11-24.md).

## OpenFootball eight-competition official schedule audit (updated 24 November 2026)

A broader manual audit examined 90 future-date rows across eight competitions. Official schedules are now available for 81 rows; nine remain unverified (Watford–Blackburn on 25 November and eight Matchday 18 Saturday fixtures). Of the 81 official comparisons, 73 ordered team pairings matched and 8 conflicted; 27 dates conflicted, 17 of 61 populated raw clock values conflicted, 20 raw source times were missing (10 LaLiga and 10 Serie A Matchday 13), and all 90 raw source timezone identifiers were null. The ten Serie A Matchday 13 rows now have a separate official schedule overlay with Europe/Rome local times and UTC conversions; raw OpenFootball rows remain unchanged. The EFL Match Centre independently verifies all eight Tuesday 24 November Championship fixtures; seven previously unverified rows are now verified without corrections. Official Bolton and Burnley club pages verify two Wednesday 25 November fixtures at 19:45; both source values match.

The remaining quality issues are competition-specific: **Primeira Liga 0/7 pairings** matched the official Matchday 12 schedule; **Serie A** retains the earlier Juventus–Venezia date conflict and Monza–Fiorentina time conflict; **Premier League** has eight kickoff conflicts in ten rows; **LaLiga** has six date conflicts and ten missing times. Bundesliga, Ligue 1 and Eredivisie each passed their small date/clock samples, but raw timezone identifiers were absent. EFL's six selected TV fixtures matched, while nine Championship rows remain unverified (Watford–Blackburn on 25 November and eight on 28 November).

OpenFootball football.json is CC0 and publicly accessible; private internal use is covered by the project rule. Exclude the seven Primeira Liga rows from affected features because their ordered pairings conflict with the official Matchday 12 schedule. Keep the two earlier Serie A conflict rows out of affected features until revalidated; the ten Matchday 13 rows now have a separate official time overlay. Eighteen Championship rows remain unverified. This is a data-quality decision, not a private-use permission restriction. Full evidence: `docs/OPENFOOTBALL_EIGHT_COMPETITION_RECONCILIATION_2026-11-23.md`, `diagnostics/openfootball_eight_competition_official_reconciliation_2026-11-23.json`, `data/corrections/openfootball_serie_a_matchday13_2026-11-24.json` and `diagnostics/openfootball_efl_matchday17_tuesday_verification_2026-11-24.json` and `diagnostics/openfootball_efl_matchday17_wednesday_club_verification_2026-11-24.json`.

## OpenFootball four-competition schedule reconciliation (23 November 2026)

A second pass over the 23 November OpenFootball artifact compared **38** future fixtures across Premier League, Bundesliga, LaLiga and Ligue 1 with official league schedules. All **38/38 ordered team pairings** matched. Kickoff fields did not:

- Premier League: 3/10 dates matched; only 2/10 date-and-clock pairs matched; 8/10 clock values conflicted.
- Bundesliga: 9/9 dates and local clock values matched.
- LaLiga: 4/10 dates matched; all 10 source kickoff times were missing.
- Ligue 1: 9/9 dates and local clock values matched.
- Across all 38 rows, 13 dates conflicted, 8 clock values conflicted, 10 times were missing, and all 38 timezone identifiers were null.

No source rows were corrected and no timezone was inferred. The source's `result_not_reported` label remains distinct from an authoritative scheduled status. This is a sample only, not a full-season validation. Full evidence: `docs/OPENFOOTBALL_FOUR_COMPETITION_RECONCILIATION_2026-11-23.md` and `diagnostics/openfootball_four_competition_official_reconciliation_2026-11-23.json`.

## OpenFootball EPL Matchday 12 official kickoff reconciliation (23 November 2026)

The 23 November scheduled collection artifact (#45116552452, artifact #14792225839) was re-opened and its ten OpenFootball EPL Matchday 12 fixture rows were compared against the Premier League's official November fixture amendments. All ten ordered team pairings matched the official schedule, but only **2/10** source date/clock values matched. **Seven** had both date and time conflicts, and **one** had a time-only conflict. All ten source rows had a null timezone identifier.

The two date/clock matches were Leeds United–Coventry City and Manchester United–Brentford, both listed by the official Premier League at 15:00 GMT on 28 November. The remaining eight conflicts were retained as conflicts; no source rows were silently corrected. This is a ten-row Matchday 12 sample, not a full-season revalidation.

The source remains CC0 and collection-enabled, but its EPL kickoff observations are not verified for this matchday. The 64-day-old result observations and missing timezone metadata remain separate quality gaps. Machine-readable comparison: `diagnostics/openfootball_epl_matchday12_official_reconciliation_2026-11-23.json`.

Official references: [Premier League November fixture amendments](https://www.premierleague.com/en/news/4725574) and [2026/27 full fixture list](https://www.premierleague.com/en/news/4675097/all-380-fixtures-for-season-2026-27).

## SportsEvents24 — bounded technical qualification (23 November 2026)

A public anonymous beta API was identified and tested within a bounded scope. The API documentation explicitly permits automated structured API access without signup or an API key, with limits of 100 requests/day/IP, 10/minute/IP, 100 rows/page and 5,000 rows/month/IP. It does not allow unfiltered bulk downloads.

Nine catalogue queries identified current-season target competition entries for Premier League, EFL Championship, Bundesliga, 2. Bundesliga, Serie A, Ligue 1, Ligue 2, Eredivisie, Keuken Kampioen Divisie and Roshn Saudi League. Catalogue pagination was not completed; first-page absence is not proof of missing coverage.

A 10-row Premier League sample matched the official Premier League November fixture amendments 10/10 for teams, dates and kickoff times; timezone confidence was high for six, medium for one and null for three. A nine-row Saudi sample had high timezone confidence on all rows and matched the official revised SPL schedule 9/9 for ordered teams, date, UTC kickoff and venue; its latest `updatedAt` was 10 November (13 days before review). A separate two-row Ligue 2 sample matched the LFP's official J13 schedule 2/2 for teams, date and 20:45 Europe/Paris kickoff; both timezone-confidence values were null and one `updatedAt` was 1 November (22 days old). A single `updated_since=2026-11-16` query returned the Nantes–Grenoble record updated 18 November after the LFP reschedule notice, but did not establish a deletion/cancellation feed. The API's `category` field is only upcoming/result based on elapsed time, not an official scheduled/live/postponed/cancelled state.

The API excludes external source/federation links, and no explicit data reuse licence was found in its API documentation or About page. Automated access permission is not downstream reuse permission. The source is registered as `TECHNICAL_TEST_ONLY`, qualification-only, switch OFF. No raw event payloads were retained; no recurring collection, canonical ingestion, redistribution, analytics, training or prediction is approved. The inconsistent anonymous quota counters also need clarification before any quota-managed workflow.

This adds no change to the project's **19/20 discovery candidate count** or **15/20 automated/collection-approved coverage**. Full evidence: `docs/SPORTSEVENTS24_TECHNICAL_QUALIFICATION_2026-11-23.md` and `diagnostics/sportsevents24_technical_qualification_2026-11-23.json`.

## Open-matchday collection hold applied (23 November 2026)

The current collector implementation was rechecked and found to be requesting all 18 configured fixture CSVs, despite the source register describing upstream restrictions and unresolved row-level lineage. The collector's scheduled workflow had no pre-request source-control gate. To prevent further automated retrieval, the source switch is now **OFF**, its status is **HELD**, and its allowed operations are empty. The workflow will check this gate before reserving request budget or making any network call.

The existing 741-row quarantine artifact and prior evidence remain subject to their original 30-day retention. This change does not delete or promote historical artifacts. The 17-target publisher index remains useful as discovery metadata, but the fixture CSVs are no longer collected. A separate metadata-only discovery workflow can be added without fetching match payloads.

Reason: upstream terms identified for ESPN and FixtureDownload do not establish permission for automated collection/storage, and fixture-level upstream lineage is absent. No permission requests were sent. No direct upstream-provider requests are made.

## EPL OpenFootball–11footy cross-source reconciliation (23 November 2026)

The 380 2026/27 EPL fixtures in OpenFootball JSON and the 11footy release were compared by ordered home/away team pairing. **All 380 pairings matched.** Local kickoff date/time matched exactly for 329; **51 differed** (30 date and time, 19 time only, 2 date only). There were **55 status gaps**: 11footy marks 100 matches played, while OpenFootball marks only 45 completed and leaves 55 of those matches unknown. A manual official Premier League comparison confirmed the 11 11footy fixtures dated 23–29 November match official matchups and GMT kick-off times 11/11.

These are reconciliation findings, not an instruction to replace one source with another. OpenFootball is collection-approved CC0 but has stale/missing result and kickoff observations; 11footy remains technical-test-only with unresolved upstream lineage/rights, an unauthenticated signer identity, manifest omissions and no second release. Preserve all 51 kickoff differences and 55 status gaps as review candidates; no automatic correction or cross-source merge is allowed.

Machine-readable aggregate report: diagnostics/football_fixture_cross_source_reconciliation_2026-11-23.json.

## 11footy EPL fixture sample reconciliation (23 November 2026)

The existing Actions evidence artifact from run #44360660655 was reopened and the EPL 2026/27 season audited. The 380-row season has 100 played and 280 scheduled rows; 271 kickoffs are after 23 November. All 380 rows have minute-precision UTC kickoffs and venue IDs, with zero duplicate match IDs and zero duplicate season/home/away/local-date keys. The latest played kickoff is 8 November; nine rows dated 21–22 November still carry status scheduled in the 10 November build, so the full feed is stale.

A manual comparison of the 11 11footy fixtures dated 23–29 November against the official Premier League schedule found **11/11 matching matchups and GMT kick-off times**. This is a bounded technical accuracy check, not a rights or production approval.

Integrity evidence: 33,832,010-byte archive; SHA-256 1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f matches the publisher manifest; ZIP CRC passed. The detached Ed25519 signature is mathematically valid but signer identity is not independently authenticated. The signed manifest omits track-record.csv.gz and track-record.db; only one public release exists. Upstream table/layer rights and provenance remain unresolved. 11footy remains TECHNICAL_TEST_ONLY.

Official comparison: [Premier League 2026/27 fixture list](https://www.premierleague.com/en/news/4675097/all-380-fixtures-for-the-202627-premier-league-season).

## AFCON 2027 finals schedule timing recheck (23 November 2026)

CAF's official tournament guide states that the exact match schedule, venues and kick-off times will be announced later. CAF's one-year-to-kick-off update says the final draw is expected in March 2027, but its exact date and location are still being determined. The final two qualifying matchdays are scheduled for 22–30 March 2027, and CAF expects the full 24-team line-up after that window. After Matchday 4, nine finalists are confirmed (the three co-hosts plus six qualified teams).

Therefore AFCON 2027 remains a genuine Layer 4 schedule blocker: qualifier fixtures are not finals fixtures, and no final-tournament fixture rows can be collected until CAF publishes the finals draw and match schedule.

Official CAF evidence: [tournament guide](https://www.cafonline.com/afcon2025/news/everything-you-need-to-know-about-totalenergies-caf-africa-cup-of-nations-pamoja-2027), [one-year-to-kick-off update](https://www.cafonline.com/afcon2025/news/one-year-to-kick-off-countdown-to-totalenergies-caf-africa-cup-of-nations-ke-tz-ug-27/), and [Matchday 4 qualification update](https://www.cafonline.com/afcon2025/news/six-nations-book-totalenergies-caf-afcon-pamoja-2027-places-as-matchday-4-concludes/).

## Football.TXT candidate freshness recheck (23 November 2026)

The merged Football.TXT candidate workflow parsed 1,422 2026/27 fixtures across five CC0 files: Ligue 1 (306), Eredivisie (306), Primeira Liga (306), Scottish Premiership (198) and Süper Lig (306). It found 248 completed rows, 1,174 unknown-status rows and 917 future-date candidates. However, **all five source files failed the 14-day freshness gate**: file ages were 48–63 days, and latest results were 64–77 days old. Scotland and Turkey add two target competitions not present in the eight-file OpenFootball JSON snapshot, but their candidate schedules are stale and cannot be promoted.

The parser now maps unscored fixtures to unknown, preserves absent native source IDs as empty, hashes raw match lines, captures explicit UTC offsets where present, and retains raw CC0 text payloads plus payload hash, source URL, repository commit and file modification timestamp. The source remains candidate-quarantine; no collection approval or model use is implied.

## Layer 4 consolidated completion checklist (23 November 2026)

Layer 4 remains **IN PROGRESS**. A consolidated checklist is now maintained at docs/LAYER4_COMPLETION_CHECKLIST.md. It distinguishes fixture discovery, provenance, kickoff conflict reconciliation, postponed/cancelled state coverage, snapshot-change detection and duplicate checks. The FIFA World Cup 2026 is completed and has no upcoming fixtures; Saudi Pro League remains held after a 5/5 manual sample match against the official SPL schedule; AFCON 2027 finals fixtures are not yet published; nine Bundesliga Matchday 24 differences remain unverified until DFL's exact schedule release in the week beginning 21 December 2026. The OpenFootball diff awaits its required natural baseline/comparison sequence; Open-matchday is HELD/OFF with no new capture authorized.

## Bundesliga Matchday 24 official scheduling recheck (23 November 2026)

The official Bundesliga Matchday 24 page currently shows only a Tuesday–Thursday window of **2–4 March 2027** and explicitly states that the matchday has not yet been scheduled. DFL's 5 November scheduling announcement says the next exact-date/kickoff-time release will occur no later than the week beginning **21 December 2026**.

Accordingly, the nine Bundesliga Matchday 24 date differences in the retained OpenLigaDB/OpenFootball comparison remain **unverified, not confirmed conflicts**. Do not label them rescheduled or alter fixture dates until the DFL publishes exact scheduling. The weekly Layer 4 monitor will recheck after the announced window.

Official evidence: [DFL Matchday 24 page](https://www.bundesliga.com/en/bundesliga/matchday/cn/24) and [DFL scheduling announcement](https://www.bundesliga.com/en/bundesliga/news/confirmed-kick-off-times-dates-2026-27-fixtures-23955).

## Saudi Pro League manual fixture spot-check (23 November 2026)

The official SPL revised 2026/27 calendar, published 9 November, lists 81 fixtures across Matchweeks 13–21 from 26 November 2026 through 30 January 2027, plus postponed Matchweek 9 fixtures. A manual comparison of the five Saudi Pro League rows in the OpenFootAPI public-demo preview against the official SPL Matchweek 13 schedule found **5/5 matchup and local kickoff-time matches** for 26–27 November.

This is a bounded technical accuracy check, not source activation. The OpenFootAPI metadata labels the underlying feed FotMob `Unlicensed-Beta`, with no consent instrument supplied. SPL terms still require written permission for automated collection/reuse. No fixture rows were copied into canonical storage, no SPL automated access was performed, and no model use is approved.

Official references: [SPL revised 2026/27 calendar](https://www.spl.com.sa/en/news/rsl-schedule-2026-27), [SPL fixtures/results](https://www.spl.com.sa/en/fixtures-results), and [official schedule PDF](https://images.spl.com.sa/image/private/fl_attachment/prd/m54jmnwpd2embhoz8bvb.pdf).

## FIFA World Cup 2026 Layer 4 lifecycle disposition (23 November 2026)

FIFA's official schedule and tournament support page confirm the 2026 World Cup ran from 11 June to 19 July 2026 and has concluded. Therefore, **no upcoming fixtures are expected** for the 2026 tournament as of this review date. This target is not a missing future-fixture source gap for Layer 4; it is marked `COMPLETED_NO_UPCOMING_FIXTURES`.

This does **not** resolve historical results coverage: the existing OpenLigaDB audit still found 95 of 104 finished matches without an `After90Minutes` result, and the source remains held for historical data-quality and rights review.

Official evidence: [FIFA match schedule and results](https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/articles/match-schedule-fixtures-results-teams) and [FIFA tournament completion notice](https://gpcustomersupportfwc2026.tickets.fifa.com/hc/en-gb/articles/28784380306717-7-When-and-where-will-the-opening-and-final-matches-of-the-FIFA-World-Cup-2026-be-held).

## Open-matchday 17-target quarantine expansion configured (23 November 2026)

The publisher's generated index lists 75 competitions; **17 of the 20 project targets** have corresponding 2026/27 fixture folders. The missing target folders are Saudi Pro League, FIFA World Cup and AFCON 2027. Belgian Pro League is excluded because it is not a project target.

The collector now allowlists those 17 target folders, snapshots `LEAGUE_INDEX.md` and `DISCLAIMER.md` on each run, and validates folder, league, country, upstream-source list and fixture-spine before downloading CSVs. It preserves per-file errors and partial captures; a partial run exits non-zero and cannot advance the snapshot baseline. UEFA fixture identities include round to distinguish repeat pairings. No direct upstream-provider requests are made.

The expanded 17-target capture has **not yet run**. The two weekly quarantine requests for 2026-W48 were already consumed by runs #45191209209 and #45192774626 (741 rows each from the former three-file allowlist). The next eligible capture is scheduled for **30 November 2026 at 05:17 UTC (08:17 EAT)**. All data remain `QUARANTINE_ONLY`; upstream rights, row-level lineage, exact status and timezone remain unresolved. No canonical ingestion, redistribution, training or prediction is enabled.

## Open-matchday upstream terms audit (23 November 2026)

The publisher's own `DISCLAIMER.md` grants informational non-commercial use with attribution but explicitly says upstream provider terms still apply. Its source pipeline lists ESPN and FixtureDownload among the inputs. Two upstream restrictions are material:

- **ESPN:** Disney's official Terms of Use (last updated 24 May 2024) expressly include ESPN. The consumer licence is personal/non-commercial, and the terms prohibit automated robot/script access, copying/extraction, data mining, or building/contributing to datasets and AI tools without express written permission.
- **FixtureDownload:** its terms permit local extracts only for personal non-commercial use and prohibit redistribution, commercial exploitation or storage in another electronic retrieval system without express written permission.

The OpenFooty collector reads only the publisher's three public GitHub fixture CSVs; it makes no direct requests to ESPN or FixtureDownload. This does not clear upstream rights or provide row-level lineage. The existing 741-row snapshot therefore remains quarantine-only. No canonical ingestion, training, prediction, redistribution or promotion is permitted by this recheck; the source switch and two-runs-per-week cap are unchanged.

Sources: [Open-matchday disclaimer](https://github.com/oladeeayo/open-matchday/blob/master/DISCLAIMER.md), [Disney/ESPN Terms of Use](https://disneytermsofuse.com/english/), and [FixtureDownload terms](https://fixturedownload.com/terms).

## OpenFootAPI upstream-rights recheck (23 November 2026)

The live qualification artifact's source metadata was checked against upstream terms. This reveals material restrictions behind the provider's source labels:

- **FotMob (9 target feeds):** OpenFootAPI labels the data `Unlicensed-Beta (owner-approved factual data)`, but the latest archived FotMob Terms of Use capture (1 November 2026) says use of its data without express written consent is prohibited and forbids systematic, regular or bulk retrieval. No owner-consent instrument is included in the qualification artifact. Treat these nine feeds as qualification evidence only; no retention, automated collection, model training, redistribution or prediction.
- **Football-Data.co.uk (9 target feeds):** the official fair-use notice limits free CSV use to private personal betting or academic research, manual downloads or at most twice-weekly light automation, and expressly excludes commercial or AI data-training projects. The three 2026/27 second-division CSVs were separately checked and contain no future fixtures.
- **FixtureDownload (appears in Championship and Eredivisie metadata):** its terms limit extracts to personal non-commercial use and prohibit redistribution, commercial exploitation or storage in another electronic retrieval system without express written permission. OpenFootAPI's "Used with permission" label is not accompanied by the permission instrument.
- **OpenLigaDB:** ODbL-1.0 is reported for one target; existing quarantine-only controls remain unchanged.

This does not invalidate the technical fact that the OpenFootAPI public demo returned JSON samples. It means the aggregator's source labels do not establish downstream rights. OpenFootAPI remains `TECHNICAL_TEST_ONLY`, qualification-only. No upstream source is promoted and no restricted feed is activated.

Sources reviewed: [FotMob Terms of Use](https://www.fotmob.com/tos.txt) (latest archived capture 1 Nov 2026: https://tostracker.app/document/fotmobcom-tos/version/1231042), [Football-Data.co.uk fair-use policy](https://football-data.co.uk/contact.php), and [FixtureDownload terms](https://fixturedownload.com/terms).

## OpenFootAPI 20-target fixture qualification (23 November 2026)

After the operator confirmed 18+ eligibility, the bounded public-demo workflow ran successfully: **21/21 requests returned valid JSON**, covering health, the competition catalogue and 19 target fixture queries. **19 of 20 target competitions mapped** to provider catalogue entries. Twelve competitions returned five-row samples (60 rows); seven mapped competitions returned zero rows in the provider's default query window; AFCON was absent from the catalogue.

All 60 sample rows were labelled `scheduled` by the provider. The API applies a five-row preview cap and advertises cursor pagination. Provider-reported `total_count` values sum to 2,353 across the 12 populated competitions, but the provider's qualification note says the query uses a default current UTC window of today ±3 days; the counts appear season-sized. Until the API clarifies this mismatch, do not treat these totals as a complete schedule or as a verified current-window count.

Provider source metadata labels nine target feeds FotMob (`Unlicensed-Beta (owner-approved factual data)`), nine Football-Data.co.uk (`Free-Open-Data`), and one OpenLigaDB (ODbL-1.0); one target had no source because it was not in the catalogue. Championship and Eredivisie metadata also list FixtureDownload as "Used with permission". These are provider assertions, not independently verified upstream permissions. All 60 sample rows have team-level `sourceRefs`, but **zero fixture rows have row-level source/licence fields**.

The seven zero-row queries were Segunda, Serie B, Ligue 2, Primeira Liga, Scotland Premiership, Süper Lig and FIFA World Cup. A zero result in the provider's default window is not proof that the competition has no season fixtures. AFCON was not mapped at all. The three second-division feeds still point to Football-Data.co.uk, whose current CSVs were separately verified to contain completed results only and no future fixtures. FotMob-backed feeds remain upstream-rights unresolved.

**Decision: technical qualification only.** OpenFootAPI remains `TECHNICAL_TEST_ONLY`, with no recurring collection, canonical ingestion, redistribution, training or prediction approval. The original raw response bundle is retained as a 90-day GitHub Actions artifact; the durable repository report contains aggregate findings only.

Machine-readable report: `diagnostics/openfootapi_target_fixture_qualification_2026-11-23.json`. Artifact: [run #45201963983](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45201963983).

## OpenFootball live fixture/status smoke run (23 November 2026)

Main-branch run `45200027313` successfully retrieved the eight configured 2026/27 OpenFootball competition files into quarantine. The current sample contains **2,916 fixtures across 8 competitions and 156 teams**. Parser version 2 now maps valid full-time scores to `completed` and rows without a full-time score to `unknown`.

The audit found 441 completed rows and 2,475 unknown rows. Of the unknown rows, 1,959 have dates after 23 November and are only **future-date candidates**, not confirmed scheduled fixtures; 497 have a local kickoff time, 1,462 have no time, and none has a timezone. Another 516 rows dated on or before retrieval have no full-time score. The latest completed result is 20 September 2026 (64 days old). Duplicate fixture IDs and duplicate competition/season/home/away/date keys were both zero.

Provenance: source URLs, retrieval timestamps, parser version and payload SHA-256 values are preserved. OpenFootball supplies no provider-native source IDs, per-row record hashes, venue or timezone in these records. The source is CC0, but this dataset remains `UNVERIFIED_QUARANTINED`; no canonical ingestion or prediction use occurred. These results improve fixture catalogue evidence but do not satisfy Layer 4's confirmed-upcoming/status requirement.

Machine-readable report: `diagnostics/openfootball_live_source_smoke_2026-11-23.json`.

## Fixture-status semantics aligned across OpenFootball and OpenLigaDB (23 November 2026)

A code audit found that the offline Layer 4 artifact-reconciliation utility still mapped OpenLigaDB `matchIsFinished=false` to `scheduled`, even though the live collector had already been corrected to `unknown`. This is now corrected: the offline replay uses `completed` for true and `unknown` for false, and carries a separate `future_kickoff_candidate` flag based only on an explicit UTC kickoff later than retrieval time. It never infers `scheduled`.

The OpenFootball adapter is also aligned: a valid full-time score yields fixture status `completed`; no valid full-time score yields `unknown`. Result availability remains a separate diagnostic (`result_present` / `result_not_reported`). The parser version is incremented to 2. Regression tests cover both mappings and the future-candidate distinction. No source status is promoted, no canonical fixture is changed, and no new provider requests are made.

## Bundesliga Matchday 24 official-window reconciliation (23 November 2026)

A fresh comparison of the retained 22 November OpenFootball/OpenLigaDB artifact against the official DFB/Bundesliga schedule clarifies the nine Matchday 24 differences:

- All nine home/away pairings match after one documented team-name alias normalization (TSG 1899 Hoffenheim ↔ TSG Hoffenheim).
- OpenFootball assigns all nine fixtures the date-only value `2027-03-03`.
- OpenLigaDB assigns all nine `2027-03-02T19:30:00Z`.
- The official DFB season schedule lists the same Matchday 24 pairings within the official `2–4 March 2027` window. The official Bundesliga Matchday 24 page still says the matchday has not yet been scheduled.
- The DFL's 5 November announcement says the next exact scheduling round will be announced no later than the week beginning 21 December 2026.

Therefore, both provider dates fall inside the official matchday window; this is **not a confirmed date conflict**. Exact day and kickoff time remain unverified until DFL scheduling is published. Do not choose either provider value as canonical. The nine remain flagged for review; OpenFootball timezone/UTC precision is still unverified.

Evidence: [DFB 2026/27 season schedule](https://datencenter.dfb.de/competitions/bundesliga/seasons/2026-2027), [official Bundesliga Matchday 24 page](https://www.bundesliga.com/en/bundesliga/matchday/cn/24), and [DFL scheduling announcement](https://www.bundesliga.com/en/bundesliga/news/confirmed-kick-off-times-dates-2026-27-fixtures-23955). Machine-readable reconciliation: `diagnostics/bundesliga_matchday24_official_window_reconciliation_2026-11-23.json`.

## Open-matchday snapshot comparison — offline evidence (23 November 2026)

I downloaded the two retained quarantine artifacts from workflow runs `45191209209` and `45192774626` and compared the normalized fixture snapshots offline. Each contained 741 fixtures: Spanish Segunda 290, Italian Serie B 260 and French Ligue 2 191. All three raw source payload SHA-256 values were identical between the runs. The comparison found 741 unchanged fixture IDs, zero new or missing fixtures, zero identity/date/time/round/source-row changes, and zero payload-hash changes.

Important schema detail: both artifacts pre-date PR #500 and therefore lacked the top-level `season` field required by the snapshot-diff validator. For the offline comparison only, I added the already-known `2026/27` season field in memory to match the current schema; I did not alter the downloaded artifacts. PR #500 added `season: 2026/27` to new collector reports and guarded snapshot persistence so a failed diff cannot overwrite the baseline. This PR adds a direct integration assertion that a collector-generated report is accepted by `compare_snapshots`.

This is retrospective offline evidence, **not** live validation of the repaired scheduled workflow. The two-run weekly request budget was consumed on 23 November; the next eligible scheduled collection is Monday 30 November 2026 at 05:17 UTC (08:17 EAT). No provider requests were made for this offline comparison. All fixture statuses remain `unknown`; the source remains `QUARANTINE_ONLY`, with no canonical ingestion, redistribution, training or prediction authorization.

Machine-readable report: `diagnostics/open_matchday_offline_snapshot_reconciliation_2026-11-23.json`.

## Football-Data.co.uk CSV qualification correction (23 November 2026)

A bounded test of the actual 2026/27 CSV files corrects the earlier page-only assumption: these files are completed-match result datasets, not upcoming-fixture schedules.

| Competition | File | Rows | Latest match date | Future-dated rows | Missing full-time result rows |
|---|---|---:|---|---:|---:|
| Spanish Segunda | SP2.csv | 151 | 16 Nov 2026 | 0 | 0 |
| Italian Serie B | I2.csv | 110 | 8 Nov 2026 | 0 | 0 |
| French Ligue 2 | F2.csv | 108 | 7 Nov 2026 | 0 | 0 |

Each file has 113 columns and zero duplicate date/home/away keys in the inspected sample. The rows contain full-time scores/results, statistics and extensive odds fields. None contains a future-dated fixture row. These datasets therefore do **not** qualify as Layer 4 upcoming-fixture sources. They may be assessed separately as completed-results research data, subject to their existing source restrictions.

The CSVs were fetched only for this bounded qualification check; no raw file was retained in the repository and no payload hash is claimed. Football-Data.co.uk's Notes.txt attributes current results to XScores, match statistics to BBC, Flashscore, ESPN Soccer, Bundesliga.de, Gazzetta.it and Football.fr, and odds to Betbrain/individual bookmakers. The complete upstream rights chain remains unresolved.

The source stays `ASSESSMENT_REQUIRED`, with `qualification` and `permission_followup` only. No collection switch changed. The separate Open-matchday fixture feed for these three competitions remains quarantine-only and does not count as approved automated coverage.

## TheSportsDB fixture API — bounded technical qualification (23 November 2026)

A narrow test of TheSportsDB's documented free API found current-season fixtures for two remaining Layer 4 target competitions: Saudi Pro League (league ID 4668) and Italian Serie B (league ID 4394). The official `eventsday.php` endpoint returned three Saudi fixtures for 26 November and three Serie B fixtures for 24 November. The free `eventsseason.php` endpoint returned only 15 earliest-season events; `eventsnextleague.php` returned one next fixture. The API documents 30 requests/minute, but endpoint result caps prevent treating this as full-season coverage without a separate rolling-window completeness test.

The three Saudi 26 November pairings match the SPL's official revised Matchweek 13 schedule. API times 14:25, 15:05 and 17:30 align with UTC; the official SPL schedule PDF lists the same fixtures at 17:25, 18:05 and 20:30 Saudi local time. This is a three-row reconciliation sample only, not full source qualification. The three Serie B rows have not yet been independently reconciled.

TheSportsDB terms permit copying/modifying content returned by its official API, but explicitly require third-party content to be used only where the owner has granted permission or the use is legally permitted. Event rows expose `idAPIfootball`, but no complete upstream rights/lineage schedule was established. Therefore the source is registered as `TECHNICAL_TEST_ONLY`, with qualification-only operations. No production adapter, recurring collector, canonical ingestion, redistribution, training or prediction use is enabled; no raw payload was retained in the repository and no payload hash is claimed.

Evidence: [TheSportsDB API terms](https://www.thesportsdb.com/docs_terms_of_use.php), [API docs](https://www.thesportsdb.com/docs/api), [SPL revised 2026/27 schedule](https://www.spl.com.sa/en/news/rsl-schedule-2026-27), and the official [SPL fixtures page](https://www.spl.com.sa/en/fixtures-results).

Layer 4 remains IN PROGRESS. This does not change the 19/20 discovery candidate count or the 15/20 automated/collection-approved count.


# OpenFooty Data Engine — Progress Tracker

## Saudi Pro League alternative — SportStatsAPI discovery (23 November 2026)

A new current-season candidate was identified: SportStatsAPI's Saudi Professional League coverage page advertises 2026/27 full-data coverage for 18 clubs, including fixtures, results, live scores, standings and top scorers. Its Free API plan permits non-commercial private research, storage and private prediction use with visible attribution, at 100 requests/day and 5/minute, with data up to 15 minutes old. Raw-data redistribution and commercial use are not included. The provider states it can grant only rights it holds, so underlying league/data-provider lineage remains unverified.

The source is registered as `DISCOVERED`, discovery-only. No account was created, no API key was requested or supplied, no API call was made and no fixture data was collected. The Saudi target now has a documented current-season source candidate, raising discovery-level candidate coverage from 18/20 to **19/20**. Automated/collection-approved coverage remains **15/20**; this candidate does not yet count as an activated or approved feed. AFCON 2027 finals fixtures remain unavailable pending the official finals draw/schedule.

Evidence: [SportStatsAPI Saudi coverage](https://sportstatsapi.com/coverage/soccer/saudi-arabia/saudi-professional-league/), [terms](https://sportstatsapi.com/legal/terms/), [FAQ](https://sportstatsapi.com/faq/), [quickstart](https://sportstatsapi.com/docs/quickstart/), and `docs/LAYER4_SPORTSTATSAPI_SAUDI_SOURCE_SCREEN_2026-11-23.md`.


## Open-matchday restricted source activation (23 November 2026)

The three second-division fixture feeds are now enabled in **QUARANTINE_ONLY** mode, rather than left as technical-test-only. The new collector is limited to the public GitHub fixture CSVs for Spanish Segunda, Italian Serie B and French Ligue 2. It is capped at two collection runs per ISO week, makes no direct calls to ESPN or fixturedownload, and stores raw/normalized evidence in private GitHub Actions artifacts for 30 days. The source is not connected to canonical ingestion, model evaluation, training, prediction or redistribution.

The first live main-branch capture succeeded in workflow [#45191209209](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45191209209), producing private artifact `14824904619` (`open-matchday-quarantine-45191209209-1`; ZIP SHA-256 `a1140e28d9fc4540b51f2bc90933cd65d6d6eadb3266c9b9f2831ef157f3bbbd`). It captured 741 rows: Segunda 290, Serie B 260 and Ligue 2 191. All 741 statuses remain unknown; 738 dates are future candidates and three are same-day candidates. No provider-native IDs, timezone identifiers or verified UTC kickoffs are present; 90 Ligue 2 values are unverified `00:00` placeholders. Independent inspection recomputed and matched all three raw-file SHA-256 hashes and row counts; there are zero duplicate ordered (date, home, away) keys and zero duplicate generated fixture identities. Three requests were made to the publisher's raw GitHub CSV endpoints and zero requests were made to upstream ESPN/fixturedownload services. The capture is successful quarantine operation evidence only: no canonical ingestion, analytics, training, prediction or redistribution.

A second capture ran at 14:18 UTC (workflow #45192774626; artifact `14826163565`). Its collection step succeeded and captured the same 741 rows; its first automated diff attempt failed because the normalized envelope omitted a top-level season field. The two retained artifacts were then independently compared offline: all three raw CSV SHA-256 values were identical, all 741 fixture identities were unchanged, and there were zero additions, removals or row changes over 8 minutes 40 seconds. This is only a short-interval stability check, not proof of ongoing freshness or automated diff operation. PR #499 added the offline diff engine; PR #500 fixes the missing season field and baseline recovery. PR #501 removes push-triggered collection, leaving only the capped Monday/Thursday schedule and manual dispatch. The retained 14:18 snapshot was subsequently validated and seeded into the Actions cache by workflow [#45194841212](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45194841212), using artifact #14826163565 and making zero provider requests. The one-time push trigger has now been removed; the seed workflow is manual-only for future recovery. The next eligible scheduled source collection is Monday 30 November 2026 at 05:17 UTC (08:17 EAT): the Thursday 26 November run will be blocked by the already-used two-run ISO-week budget. The Monday run will compare against the seeded 23 November baseline; a later run must demonstrate the automated diff step passing.


## Saudi Pro League and AFCON 2027 schedule refresh (23 November 2026)

- **Saudi Pro League:** the official 2026/27 schedule announcement specifies 306 matches from 13 August 2026 to 29 May 2027. The revised official 10-page PDF includes matchweeks 13–21 and separate postponed-match sections. This is stronger discovery evidence than the earlier calendar announcement, but the SPL terms still prohibit automated systems without explicit written permission and restrict copying/reproduction/distribution without prior written consent. The source remains `HELD`, disabled, with no allowed operations. No automated request, collection or permission outreach occurred.
- **AFCON 2027:** CAF reported six teams qualified after Matchday 4 on 18 November; together with Kenya, Tanzania and Uganda as automatic co-host qualifiers, nine of the 24 finalists are confirmed. The finals are scheduled for 19 June–17 July 2027, but the reviewed CAF material still contains qualifier fixtures rather than the finals match schedule. The source remains `DISCOVERED` with discovery-only access; no finals fixture rows were collected or inferred.

Neither update changes approved Layer 4 coverage or closes either target. Full evidence is in `diagnostics/saudi_afcon_schedule_discovery_2026-11-23.json`.

A further alternative-source screen found [TopMarx/spl](https://github.com/TopMarx/spl), a community mirror of the public Fantasy Saudi Pro League API. Its MIT licence applies to code/tooling only; its data notice reserves all underlying Fantasy SPL data to the Saudi Pro League and its providers and subjects use to the league API terms. It is not an approved open-data substitute. CAF's latest reviewed material still publishes qualifying fixtures and tournament dates, not the AFCON 2027 finals draw or match schedule. See `docs/LAYER4_SAUDI_AFCON_ALTERNATIVE_SOURCE_SCREEN_2026-11-23.md`. No repository data was downloaded and no rights holder was contacted.


## Open-matchday second-division fixture qualification (23 November 2026)

A bounded, read-only technical qualification inspected the publisher's 2026/27 fixture CSVs for three existing Layer 4 target gaps:

- Spanish Segunda División: 290 fixture rows, 22 distinct teams, dates 23 November 2026–30 May 2027, zero duplicate ordered (date, home, away) keys.
- Italian Serie B: 260 fixture rows, 20 distinct teams, dates 24 November 2026–14 May 2027, zero duplicate ordered keys.
- French Ligue 2: 191 fixture rows, 18 distinct teams, dates 23 November 2026–21 May 2027, zero duplicate ordered keys; 90 rows contain 00:00 values whose kickoff validity is unverified.

The CSV schema is only gw,date,time,home,away: it provides no provider-native fixture ID, timezone identifier or explicit fixture status. The publisher documents a fixed CET-1 time convention. Its own terms allow non-commercial use with attribution but explicitly state that upstream provider terms still apply; the league index attributes these samples to ESPN (Segunda and Serie B) and fixturedownload plus ESPN (Ligue 2). Row-level upstream lineage and source-specific reuse scope remain unresolved.

Decision at initial qualification was `TECHNICAL_TEST_ONLY`; this was superseded by PR #495, which activated a capped `QUARANTINE_ONLY` collector, and PR #496, which corrected a YAML parse error in the workflow. The first live capture is now verified as described above. The three competitions are not counted as approved automated/collection coverage because the source remains quarantine-only and upstream lineage/reuse scope, status, timezone and official-schedule reconciliation remain incomplete. The 18/20 discovery and 15/20 automated/collection-approved figures are unchanged. Detailed evidence: `diagnostics/open_matchday_second_division_fixture_qualification_2026-11-23.json` and `diagnostics/open_matchday_quarantine_activation_2026-11-23.json`.


# OpenFooty Data Engine — Progress Tracker

## Layer 4 source-rights checkpoint — five remaining current-season gaps (23 November 2026)
- Rechecked Football-Data.co.uk's current 2026/27 pages: current-season CSV listings were found for Spanish Segunda (page last updated 16 Nov), Italian Serie B (9 Nov) and French Ligue 2 (26 Oct), but a bounded test of the actual files found only completed results (151, 110 and 108 rows respectively), zero future-dated fixtures, and zero missing final results. These are not Layer 4 upcoming-fixture sources. They remain `ASSESSMENT_REQUIRED` and qualification/permission-follow-up only: the source is manual/low-frequency research scope (max twice weekly), not approved for automated daily collection, redistribution or model training. The three CSVs were fetched only for qualification; no raw files were retained and no source switch changed. Saudi Pro League and AFCON finals remain without a current-season rights-cleared candidate.
- Added offline OpenLigaDB snapshot-diff reporting and changed its full-season quarantine workflow from hourly to once daily (04:37 UTC / 07:37 EAT). It compares provider-native match IDs, ordered team IDs, UTC kickoffs, matchday and finished-flag changes; missing events are not called cancelled and kickoff changes are not auto-classified as reschedules. First-run counters remain null without a baseline. The diff adds no provider requests and does not authorize canonical ingestion or model use.
- Fixed a reconciliation contract mismatch: provider-native `source_record_id` is now optional only when a stable `record_hash` or `fixture_id` is preserved. Missing provider IDs remain explicitly null/`not_provided_by_source`; no synthetic ID is passed off as source-native. Timezone-naive kickoffs remain unverifiable. Regression tests cover both allowed and rejected cases.
- Reopened the retained 22 November OpenFootball artifact (ZIP SHA-256 matches the recorded digest): 2,916 fixtures, 1,959 future-date observations, 0 duplicate fixture keys; however all 1,959 future-date rows lack timezone, 1,462 also lack local time, and every future row is only `result_not_reported`, not a verified scheduled status. Results are 63 days old. This is catalogue/provenance evidence, not acceptance evidence for verified upcoming fixtures.

- Added central source-control entries for RFEF Segunda, Lega B Serie B, LFP Ligue 2, Saudi Pro League and CAF AFCON 2027 qualifier schedules.
- RFEF and CAF remain `DISCOVERED` with discovery-only permissions. CAF qualifier schedules are not AFCON finals fixtures.
- Lega B, LFP and SPL remain `HELD` with their source switches OFF and no allowed operations because current terms require written authorization for the intended reproduction/automated use.
- The change does not add a qualified fixture source, verified competition or current-season coverage. No scraping, API requests, downloads, permission outreach, canonical writes or downstream use occurred.
- Regression tests assert that disallowed qualification, collection, quarantine and downstream operations fail closed.
- Detailed evidence: [Layer 4 current-season source rights checkpoint](LAYER4_CURRENT_SEASON_SOURCE_RIGHTS_2026-11-23.md).
- **Layer 4 remains IN PROGRESS.** Its fixture-source, provenance, identity/kickoff reconciliation and conflict-reporting acceptance gates remain open.


## Layer 2 completion — public website extraction (23 November 2026)

**Layer 2 is COMPLETE for the exact objectives and acceptance criteria in the project specification.**

- PR [#472](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/472) merged to `main` as `305f22cd34fac0c44baab006b908491ab50fcd6a`.
- The shared extractor supports JSON, JSON-LD and HTML tables; exact raw-byte preservation and SHA-256 manifests; robots.txt checks; HTTPS and exact-host allowlists; same-host redirect enforcement; request pacing; bounded transient retries; timeouts; response-size limits; and timestamped failure reports.
- The runnable command is `openfooty-extract-public-source`. Source-specific operations are checked against `config/source_controls.json`.
- PR validation workflow [#45125396428](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45125396428) passed **552 tests** and Ruff.
- Post-merge Tests workflow [#45125481308](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45125481308) passed the full suite and its live source smoke. The smoke extracted two independent permitted source families, each with HTTP 200: OpenFootball 2026/27 Premier League JSON (55,359 bytes; SHA-256 `bb91f0ab3e8359df163bb9ec98549bfed85e200dd4c32f3bd606b5890d932dd2`) and the StatsBomb Open Data competition catalogue (34,887 bytes; SHA-256 `e6cd42f5d8956d6aa30fb917ce8d4c3b3df1879a93f02f8feba820930a6971fa`). The StatsBomb extraction was catalogue metadata only; no historical match/event data was imported.
- Retained evidence artifact: [openfooty-live-source-smoke-45125481308](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45125481308/artifacts/14794884906), artifact ID `14794884906`, ZIP SHA-256 `d59f09233e1cd1af935802e270b3ad05bf0506b8b715b80f0cac1bd36fa46887`. The archive was downloaded and inspected; both raw payloads and sidecar metadata are present. Both manifests preserve `UNVERIFIED` and explicitly deny canonical ingestion, training and prediction.
- OpenLigaDB remains quarantine-only and is not counted as an independent source because its upstream lineage is unresolved. Rights-held competition targets were not reclassified or enabled. No SportsAPI Pro request was made.

Layer 2 completion is limited to extraction capability. It does not establish data accuracy, current-season coverage beyond the sampled OpenFootball file, rights to downstream use, or prediction readiness.

## Layer 3 completion — target registry and observed coverage (23 November 2026)

PR [#471](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/471) implements the complete Layer 3 acceptance scope from `PROJECT_GUIDELINES.md`: all 20 target competitions are explicitly configured; each has a unique internal competition ID and season ID; each has a written source assessment and supporting evidence references; and the runnable `openfooty target-coverage-report` command separates configured targets from rows actually observed in a local current-season CSV snapshot. Matching uses explicit IDs only, never fuzzy names. The report distinguishes no observations, unverified observations, held/mixed observations, stale/mixed observations and cells explicitly marked verified.

CI for PR #471 passed **542 tests** and `ruff check .` (`All checks passed`). Tests include the 20-entry registry, unique IDs, documented evidence, strict explicit-ID matching, configured-vs-observed separation, held/stale/verified states, missing-target behavior, and end-to-end CLI report generation against an empty snapshot. The empty-snapshot CLI test correctly emits all 20 configured targets with zero observed competitions.

The source discovery baseline remains **15/20 candidate competitions**, not 20/20 qualified sources or verified coverage. Rights-held and manual-reference-only targets remain blocked from automated collection; stale and quarantined sources remain unpromoted. Layer 3 completion closes configuration, source-assessment documentation and coverage reporting only. Layer 2 is now complete for its extraction-layer acceptance criteria; Layers 4 and later retain their independent acceptance gates. No provider API request or source-control change was made.


Last reconciled: 2026-11-23 (UTC; PRs #456–#466 merged; 07:00 EAT schedule configured; no post-merge natural main collection run visible at 07:25 EAT)
Repository: [jacksonader003-ship-it/OpenFooty-Data-Engine](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine)

This tracker records implementation separately from verification. Statuses are evidence-based and must not be upgraded merely because code has been committed.


## Layer 4 and Layer 10 checkpoint — scheduled quarantine collectors (23 November 2026)

Two separate scheduled quarantine collectors completed naturally today and uploaded inspectable artifacts. These runs are not the main `collect-football-data.yml` workflow and do not close its scheduled full-cycle acceptance gate.

- **OpenLigaDB:** scheduled run [#45106498584](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45106498584) completed successfully on `main`. Artifact [`openligadb-quarantine-45106498584`](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45106498584/artifacts/14788105464), ID `14788105464`, SHA-256 `a28be410b22cae1d7b6b1cb549a7f32f0b93b8b8210dd8fe6a1e45a33373df13`. Offline inspection found 1,082 fixtures across five 2026/27 competitions: Premier League 380, Bundesliga 306, Champions League 144, Europa League 144 and Conference League 108. All 1,082 source event IDs are unique (zero duplicate IDs); 388 rows have `matchIsFinished=true` and 694 have `matchIsFinished=false`; the previous normalizer labelled those 694 as scheduled, but that was an unsupported inference because the API does not distinguish scheduled, postponed, cancelled or live. PR #490 corrects future artifacts to `status=unknown` for unfinished matches and records a separate future-kickoff candidate flag. All 1,082 rows carry explicit UTC kickoff timestamps, although source timezone identifiers are absent. Europa League event 87778 still preserves two conflicting `After90Minutes` observations (2–1 and 0–0) and duplicate halftime observations. Official UEFA evidence now supports 2–1; the raw 0–0 observation and duplicate halftime rows remain retained and held. The artifact explicitly records `canonical_ingestion=false`, `prediction_use_authorized=false` and `training_use_authorized=false`.


Three scheduled OpenLigaDB snapshots were compared (runs #45106498584 at 03:31 UTC, #45157971203 at 10:38 UTC and #45175352853 at 12:33 UTC on 23 November). Each contains 1,082 unique provider event IDs. All five raw endpoint payload SHA-256 values are identical across the three snapshots; no event additions/removals or changes to kickoff, match-finished flag, team IDs or matchday were observed. This proves snapshot stability during that interval only; it does not prove change-detection behaviour or scheduled/postponed/cancelled/live status.

- **Official score adjudication:** the retained OpenLigaDB UEL event 87778 (AZ Alkmaar–Hapoel Beer-Sheva, 15 October 2026) contains two `After90Minutes` values, 2–1 and 0–0. UEFA's official 2026/27 fixtures/results page (19 November) and Matchday 2 round-up (15 October) both record **2–1**. The 2–1 value is therefore supported by the competition organizer; the conflicting 0–0 raw observation remains preserved and flagged, and duplicate halftime rows remain unresolved. See [Issue #115 adjudication](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/issues/115#issuecomment-7091555769). This resolves only this event's full-time score, not the source's overall qualification.
- **Voetbal in België:** scheduled run [#45111393202](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45111393202) completed successfully on `main`. Artifact [`voetbalinbelgie-quarantine-45111393202`](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45111393202/artifacts/14789528133), ID `14789528133`, SHA-256 `f562ce3d757d8e4bcbdff3bc0e88b331676c2b308ccaf4287e128131afd69f17`. Offline inspection found eight unique First Division Voetbal Vlaanderen fixtures: four completed and four scheduled. The four scheduled fixtures have Europe/Brussels timezone and UTC kickoff values; the four completed rows have no kickoff time or timezone. No duplicate source event IDs were found. The artifact remains quarantine-only with canonical ingestion, training and prediction authorization false.

These successful runs provide fresh scheduled-collector and artifact-publication evidence for Layer 4/10, but do not establish independent accuracy, resolve the remaining raw duplicate/halftime conflicts, or demonstrate cache/repeatability behavior for the main collection workflow. At 07:25 EAT, the latest main `collect-football-data.yml` run was still cancelled run #45071056852; no post-merge natural run was visible. **Layers 4 and 10 remain IN PROGRESS; Layer 11 remains IN PROGRESS.** No manual dispatch or SportsAPI Pro request was made.


## Layer 3 checkpoint — additional 2026/27 European competition candidates (23 November 2026)

A pinned read-only review of the CC0 `openfootball/europe` repository found and parsed three additional current-season Football.TXT files: Czech Republic First League (240 fixtures/71 scored), Greece Super League (182/35), and Switzerland Super League (132/54). Each latest scored date is 2026-09-20, 64 days stale at review time; kickoff timezone is blank and local clock times are incomplete. These competitions are outside the original 20-target denominator, so the existing 15/20 target-candidate count is unchanged. They are same-family OpenFootball candidates, not independent corroboration. No active config, adapter, canonical data or prediction use changed. See the refreshed non-African competition inventory and coverage audit.

## Layer 7 checkpoint — SportScore API contract refresh (23 November 2026)

A read-only review of SportScore's first-party developer portal, API reference and API-specific terms was completed. The API-specific terms explicitly permit caching and derived analytics, and allow monetised applications when a visible, crawlable, dofollow attribution link appears on every surface using the data. They prohibit raw-response mirroring as a competing feed and bulk-dataset redistribution. The terms still do not expressly settle private long-term match-level CSV retention/model training, and upstream provider lineage is undisclosed. The current public match-detail API reference does not establish a field-level contract for the possession/shots/corners/fouls/cards dataset required by Layer 7.

**Layer 7 remains BLOCKED.** No provider contact or API request was made; no adapter, source switch, canonical data, training input or prediction input was changed. The candidate remains held pending the user's explicit authorization for any provider contact/API probe and resolution of storage/model-use, upstream-rights and statistics-schema gates. See the dated SportScore refresh in `docs/SOURCE_REGISTER.md`.



## Layer 11 — consolidated run diagnostics and durable publication (23 November 2026)

- PR [#462](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/462) merged as `cf69619eca6a9541843a3289bd12792525293691`; the main collection schedule is configured at `0 4 * * *` UTC = **07:00 EAT** (UTC+3). Workflow YAML, collection operations documentation and the cron regression test are updated together. At 07:06 EAT on 23 November 2026, no post-merge natural `schedule` run was yet visible and the `diagnostics-reports` branch did not exist. GitHub may delay cron delivery; keep the acceptance gate open until a natural run completes and publishes both report files. Do not manually dispatch collection to verify it.

- PRs [#456](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/456) and [#457](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/457) added the versioned collection-run manifest, JSON/Markdown report generation, CLI integration, workflow summary, and retained 90-day artifact. Their required test runs passed (522 tests for #456; 524 tests for #457) with Ruff.
- PR [#458](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/458) merged as `e59b815bc0df1ceff7699346a4cb65e7b2175207`. Its Tests workflow [#45074903119](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45074903119) passed, including the test and Ruff steps. The separate 11footy qualification workflow [#45074903124](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45074903124) completed successfully with its release download/signature steps skipped because the source remains disabled.
- The collection workflow now stages each eligible report under `diagnostics/runs/YYYY/MM/DD/` and publishes the JSON/Markdown pair to the dedicated `diagnostics-reports` branch. Publication is restricted to `refs/heads/main`, requires successful report generation, refuses path collisions, and uses a `[skip ci]` commit. The collection workflow alone has `contents: write`; the separate Tests workflow remains read-only. The existing Actions summary and 90-day artifact remain in place.
- The helper tests cover UTC date placement, preservation of both report formats, non-main rejection and overwrite refusal. No provider API requests were made for this implementation; no source controls, ingestion, training or prediction settings were changed.
- **PR #459** merged as `137dcd0d788a11eb90a0de047a1d068b157dac29`; its Tests workflow [#45075120845](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45075120845) passed. The post-merge Tests workflow [#45075446725](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45075446725) also passed.
- Natural scheduled collection run [#45071056852](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45071056852) was cancelled during `openfooty collect-openligadb`. Its logs show OpenFootball completed all eight configured competitions with 2,916 fixtures and 441 results (zero errors; 16 warnings); coverage reporting and the 90-day CSV artifact upload completed. The OpenLigaDB command was interrupted after it started; the available logs say only \"The operation was canceled\" and do not identify who or what initiated cancellation. This run predates the durable publication implementation and does not verify publication.
- PR [#460](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/460) merged as `af81c0bf7f4ff42dd0bd953dd2d21ead9da62f6b`. Tests workflow [#45076412910](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45076412910) passed 528 tests and Ruff; post-merge workflow [#45076468505](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45076468505) also passed, including the OpenFootball source smoke test.
- The merged implementation writes OpenLigaDB endpoint-call attempts/successes/failures and parsed match-record counts atomically as collection proceeds, so a later cancellation can still leave partial counters for the consolidated run report. These counters represent logical endpoint calls; retries internal to the HTTP fetcher are not separately counted. Other uninstrumented counts remain null rather than being inferred as zero.
- **Layer 11 remains IN PROGRESS.** Durable publication still requires a successful naturally scheduled run after the implementation was merged. Do not manually dispatch collection to verify publication, because that could make provider requests.


## Layer 4 checkpoint — retained fixture artifact reconciliation (22 November 2026)

**PR #447, #448, #450, #451, #452 and #453 are merged.** The fail-closed reconciler, retained ZIP replay CLI, provenance preservation, artifact hashing, official date-check evidence and result-availability audit are in `main`. PR #450 validation run [#45067576853](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45067576853) passed 513 tests; PR #453 validation run [#45068502037](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45068502037) passed 514 tests. Both passed Ruff formatting/lint. Live provider smoke jobs were skipped.

The offline recheck of retained collection run [#45052786035](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45052786035), artifact ID `14766352697`, is recorded in `diagnostics/LAYER4_FIXTURE_ARTIFACT_RECONCILIATION_2026-11-22.json` (ZIP SHA-256 `6a60f79fc185bfc8bd51014b6d205da1609997139c5a3a3bef1596dee2c106b6`). It found 686/686 ordered home/away pairings across Premier League (380/380) and Bundesliga (306/306), with zero source-only or duplicate pairings after explicit 2026/27 team-name crosswalks. The current explicit crosswalk covers all 20/20 PL and 18/18 Bundesliga observed team names.

**Important limits:** OpenFootball has no timezone on any of these 686 rows; exact UTC kickoff instants remain unverified. The 81 calendar-date offsets are now separately reviewed against official schedules (72 exact dates confirmed; nine Matchday 24 dates fall within the official 2–4 March window but exact day/time remain unverified), and that does not verify exact kickoff instants. The artifact's embedded roster audit still reports 686 fixtures held; the current alias crosswalk covers all observed team names, but the next natural collection must recompute the adapter audit.

Official fixture-date review has now checked all 81 offsets in this 22 November artifact: **72/81 are confirmed to the OpenLigaDB calendar date** by official schedules. All 47 Premier League offsets are confirmed (31 Matchweeks 10–16 against the official 380-fixture schedule; 16 Matchweeks 21–23 against the 19 November amendments). Of 34 Bundesliga offsets, 25 across Matchdays 12–18 are confirmed against official matchday pages and the DFL 5 November scheduling announcement. The remaining nine are Bundesliga Matchday 24. The DFB confirms all nine pairings and the 2–4 March 2027 matchday window; OpenFootball's 3 March and OpenLigaDB's 2 March values both fall within that window. The official matchday page still says not yet scheduled; the DFL says exact scheduling will be announced no later than the week beginning 21 December 2026. They are not a confirmed conflict, but exact day/time remain unverified. See the expanded JSON report for all nine pairings and official references.

The result audit found **112 result-availability differences** across the 686 matched fixtures: 111 OpenLigaDB rows are marked finished while OpenFootball has no reported result, and one additional OpenLigaDB row has an After90Minutes score while its finished flag is false. All 190 OpenLigaDB result-bearing rows remain `unverified`. One score conflict was checked against the official Bundesliga Matchday 10 page: OpenLigaDB match 83243 says Werder Bremen 2–0 Hamburger SV, while the official page records 4–0. The row remains held and unchanged.

The earlier 57/66 review remains historical evidence for the 17 November artifact and is not reused as a count for this later snapshot. No observations were changed or promoted, and source rights, independence, canonical ingestion and prediction use remain unapproved.

**Next Layer 4 priorities:** (1) observe the first natural 07:00 EAT collection and verify that current roster aliases are reflected in the adapter audit; (2) revisit the nine Bundesliga Matchday 24 dates after the DFL's announced scheduling window begins the week of 21 December; (3) independently verify all 190 OpenLigaDB result-bearing records, starting with the known 2–0 vs 4–0 score conflict; (4) obtain timezone provenance for OpenFootball local kickoffs before attempting instant-level comparison.

## Layer 4 checkpoint — season roster alias integrity (22 November 2026)

**A focused Layer 4 regression safeguard is merged; Layer 4 itself remains IN PROGRESS.**

- PR #445 merged to `main` as `d782145a60b1f2182186d7e45e15e622805fda48`.
- Tests workflow [#45063647797](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45063647797) passed the full test suite and formatting/lint.
- The new test checks every configured La Liga, Premier League and Bundesliga 2026/27 alias: each target must belong to that season's official roster, and normalized aliases must not resolve to conflicting clubs.
- This is regression protection for deterministic identity normalization only. It does not verify fixture pairings, kickoff instants, statuses, scores, source rights or fixture completeness.
- No provider requests, source-control changes, canonical promotion or model-use authorization occurred.

**Remaining Layer 4 acceptance work:** demonstrate that upcoming fixtures are collected from qualified/verified sources, preserve complete fixture provenance, reconcile event identities, and flag conflicting kickoff information. Keep ambiguous or conflicting records held. The next natural collection run is still required to observe whether PR #439's exact provider-name aliases improve the OpenLigaDB roster audit; do not use a manual dispatch as a substitute.

## Current checkpoint — Layer 10 automated collection (23 November 2026)

**Manual execution is VERIFIED; scheduled execution and repeatability remain PENDING.**

- PR #437, “Layer 10: add bounded retries to OpenFootball collection,” merged to `main` as `fd60176d79151919f65c1d9b4ea10f5a95247158`. Tests workflow #45051911332 passed; formatting and lint passed. The OpenFootball Git retriever now retries transient Git transport/process failures up to three attempts with bounded delays; permanent validation/parser failures are not retried.
- Manual workflow run [#45052786035](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45052786035) completed successfully on `main`. Both **Collect configured OpenFootball competitions** and **Poll and collect OpenLigaDB provider observations** completed successfully. The run was triggered by `workflow_dispatch`, not by the daily schedule.
- Uploaded artifact: [`openfooty-csv-45052786035`](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45052786035/artifacts/14766352697), artifact ID `14766352697`, approximately 8.9 MB, retained until 2027-02-20. The ZIP contents were downloaded and inspected: normalized CSVs, provider-native observations, coverage report and collection audit were present; checked datasets had zero duplicate keys, zero orphan result fixture IDs and zero fixture references to missing teams. OpenFootball's eight competition result snapshots were 63 days old against the 21-day threshold; 447 past-dated fixtures lacked results; all 2,916 fixture rows had blank timezone fields, and 1,503 also lacked local kickoff times.
- The run's coverage summary observed 22 competitions and 352 competition/dataset cells: 118 present, 234 missing, 0 stale, 0 held and 0 verified. Normalized outputs reported 2,916 fixtures, 441 results, 156 teams, 156 standings rows and 156 team-performance rows; match-statistics rows remain 0. These are collection/coverage counts, not source qualification or prediction-readiness evidence.
- OpenLigaDB retained 1,492 provider-native records and reported 27,884 goal observations and 8,952 match-detail observations. Its records remain `result_verification_status=unverified` and `prediction_ready=false`; roster/identity mismatches and result anomalies remain held. No OpenLigaDB observations are promoted to canonical results, training or prediction.
- Six optional group-standings requests returned HTTP 404; they did not fail the collection job. No SportsAPI Pro step or request was part of this workflow run.
- PR #446 merged the daily schedule `30 20 * * *` (20:30 UTC / 23:30 East Africa Time, UTC+3), with matching collection-operations documentation and a regression test. The first eligible natural run after merge must be observed with event `schedule` before scheduled-trigger acceptance can pass. GitHub Actions schedule delivery may be delayed, so do not treat the configured cron alone as execution evidence.
- Repeatability is still pending: inspect the next natural run to confirm that the OpenLigaDB cache and observation CSV restore together, unchanged change markers avoid unnecessary full-season retrieval, and existing observations remain intact. Do not dispatch another manual run merely to test repeatability.
- Preserve the active 2026/27-only scope, keep historical-season imports disabled, and do not contact SportsAPI Pro without specific explicit permission. No source promotion or prediction authorization follows from this successful manual run.

### Layer 10 scheduled-trigger checkpoint — 23 November 2026

**The natural scheduled trigger is now VERIFIED; end-to-end scheduled collection is NOT complete.**

- Natural run: [Actions #45071056852](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45071056852), event `schedule`, started 2026-11-23 21:15 UTC (2026-11-24 00:15 EAT), approximately 45 minutes after the configured 20:30 UTC / 23:30 EAT cron.
- The run was **cancelled** before the combined collection completed. OpenFootball collection and coverage report generation completed; the artifact was uploaded. OpenLigaDB collection was cancelled partway through.
- This proves GitHub delivered the natural schedule event. It does not prove a complete scheduled collection or repeatability. Do not claim Layer 10 fully complete until a natural scheduled run completes both collectors, uploads the expected audit/report artifacts, and demonstrates cache/state restoration and unchanged-marker behavior.
- Do not infer the cancellation cause without run-level evidence. Do not use manual dispatch as a substitute for schedule acceptance.
- The phone, Streamlit app, and user device being offline are not prerequisites for a GitHub-hosted `ubuntu-latest` runner.
- **Handoff:** Layer 10 schedule-trigger acceptance is closed as verified; the incomplete-run/repeatability gate remains an explicit operational follow-up. No source promotion or model-use authorization follows.

### Layer 11 reporting checkpoint — 23 November 2026

- PR [#456](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/456) merged; merge commit `542a2f7aa2cb012a256763ebddeab34c7f45343b`.
- Added `schemas/collection_run_report.v2.schema.json` and `src/openfooty/run_reporting.py`.
- Added `openfooty run-report`; collection workflow now emits `run_<run_id>.json` and `run_<run_id>.md` after collection/coverage steps under `if: always()`.
- JSON and Markdown are included in the existing `openfooty-csv-<run_id>` artifact (90-day retention); Markdown is also appended to the Actions job summary.
- Manifest records workflow run identity, parser version, source controls/rights status, step outcomes, evidence file size and SHA-256. Skipped/failed/cancelled/unknown steps remain distinct.
- Missing request/record counters remain null; the report does not infer zero or authorize source promotion/model use.
- CI run [#45073430459](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45073430459): 522 tests passed; Ruff passed. Follow-up PR [#457](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/457), merge commit `829464b48ea9e80a5e8c68cdeaefb77b99c38fa7`, added CLI integration and empty-run safety; CI run [#45073638408](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45073638408) passed 524 tests and Ruff.
- **Still open:** no real collection run has yet produced and independently verified this new manifest; no durable dated report has yet been committed to the repository; request/record counters need deeper step instrumentation.

## Current checkpoint — Layer 9 acceptance (22 November 2026)

**Layer 9 is COMPLETE against the uploaded project PDF's acceptance criteria.** PR #436 merged the acceptance validator and private workflow integration; Tests run #45049547535 passed, including formatting/lint. The same 10 acceptance checks were evaluated offline against the retained audit artifact and all passed. The uploaded project PDF requires ambiguous mappings to be held, verified mappings to have supporting evidence, and original observations to remain preserved. It does not require the unresolved queue to be empty.

The retained audit shows 185 evidence-supported/alias-resolved identity mappings, all with evidence references and original hashes; 12 conflicts and 45 uncertain identities remain held with no canonical links; and all 5,322 unresolved queue items remain without canonical links and retain original hashes. The indexed cross-check replay compared 20 fields across eight remaining source-lineage pairs, with ten exact agreements and ten name/country variants. Zero pairs are verified independent, so all eight remain held. The LFP shared-upstream case is grouped correctly at field level.

The Layer 9 acceptance gate does not authorize data promotion. Canonical ingestion, training, prediction readiness and model use remain false. The eight source-lineage reviews, 4,553 unverified identity items, 684 missing season metadata items, and 5,754 pending field-verification outcomes remain explicit data-quality work.

SportsAPI Pro is disabled with no allowed operations. Its scheduled workflows are removed; do not contact the provider without specific explicit user permission. PR-triggered collection has also been removed from the Voetbal in België and OpenLigaDB quarantine collectors.

## Issue #111 — OpenFootball regional Football.TXT extension (partially complete)

PR #112 merged to `main` as `a149a65f95f89dc64ae19c479602cb16df0f413d`. It adds a separate multi-repository Git retriever, Football.TXT parser, candidate catalogue loader, quarantine-only CLI collector, source freshness reporting, tests and documentation. PR #113 merged as `8fdec1d092a4111885c94766afb96bfb6e688aa0`; it adds Türkiye to the candidate catalogue and documents the 20-target coverage matrix.

Final PR #113 validation: 75 tests passed, Ruff passed, existing OpenFootball source smoke passed, and Football.TXT candidate workflow #27 passed with an uploaded artifact. The five files parsed 1,422/1,422 declared fixtures and 248 completed results: Ligue 1 306/45, Eredivisie 306/63, Primeira Liga 306/62, Scotland 198/42, and Türkiye 306/36.

The collector now fetches full Git history before computing per-file modification timestamps; the earlier shallow-clone HEAD timestamp was inaccurate. Full-history file dates: Ligue 1/Eredivisie/Primeira Liga 2026-09-21; Scotland 2026-10-01; Türkiye 2026-10-06. Latest completed results: 2026-09-20 in the first four files (58 days old at the 2026-11-17 run) and 2026-09-07 in Türkiye (71 days old). All five fail the configured 14-day file-age and result-age freshness gates. Keep all five stale/held; no canonical data, model-training or prediction use.

Three text files duplicate competitions already present in the original eight-file JSON catalogue. Only Scotland and Türkiye increase unique current-season domestic target coverage. The matrix records 8 existing JSON targets + 2 additional text targets = 10/20 unique current-season domestic file candidates, not prediction-ready competitions. Eight targets have no current-season OpenFootball file in inspected repositories; UCL has only older-season files, and the 2026 World Cup archive needs a separate parser for timezone/extra-time/penalty notation. Issue #111 remains open for the remaining source gaps and qualification work.

All OpenFootball regional repositories remain one source family, not independent corroboration. Candidate output is isolated under `data/candidates/openfootball_text`; the collector never writes to canonical `data/processed`. Layer 7 remains BLOCKED.

## OpenLigaDB expanded target discovery — PR #114 merged

PR #114 merged to `main` as `4da851656800ede7a24411cd1dc51e4477c31602`. It extends the read-only OpenLigaDB probe to 2. Bundesliga, UEFA Champions League, Europa League, Conference League and World Cup 2026. The latest live probe found eight available target shortcuts: `pl`, `la1`, `bl1`, `bl2`, `ucl`, `uel2026`, `uecl2026`, `wm26`. Four configured shortcuts (`it1`, `fr1`, `nl1`, `pt1`) were absent from the 2026 catalogue.

Live 2026 counts: PL 380/100 finished; La Liga 380/109; Bundesliga 306/81; 2. Bundesliga 306/99; UCL 144/72; UEL 144/72; UECL 108/54; World Cup 104/104. All finished club matches had at least one `After90Minutes` result. The public `/getresulttypes` endpoint maps HalfTime, After90Minutes, Unknown, AfterExtraTime and AfterPenalties; the probe now uses `resultTypeKind`, not numeric IDs.

Quality issues found: UCL match 87412 has conflicting duplicate halftime scores; UEL match 87778 has conflicting duplicate After90Minutes scores (2-1 and 0-0) and duplicate halftime rows; UECL match 88290 has conflicting duplicate halftime scores. Quarantine the UEL match and retain all duplicate evidence. The World Cup `wm26` sample has 104 Unknown result-kind rows; 95 finished matches lack After90Minutes and must not be used until semantics are clarified. Duplicate catalogue shortcuts `ucl2026`, `wm2026`, `wm2026_xlife`, and `wc2026` are excluded from recurring probes.

PR #116 merged as `73685ee695fd7eb1f67368d9a686e245392c994c`; sampled match evidence now includes exact score rows. Initial official spot-checks confirm five clean results across 2. Bundesliga, UCL, UEL and UECL, plus the final scores for three previously flagged anomaly matches. The UEL duplicate 0-0 After90Minutes row is disproven by UEFA's 2-1 result and remains quarantined; UCL/UECL halftime conflicts remain unresolved. These eight checks are sample evidence only, not whole-competition approval. Issue #115 tracks the remaining reconciliation work.

Combined discovery coverage is 15/20 target competitions, not prediction readiness: 10 current-season OpenFootball candidates plus five unique OpenLigaDB targets (2.Bundesliga, UCL, UEL, UECL, World Cup). Five target gaps remain (Segunda División, Serie B, Ligue 2, Saudi Pro League, AFCON 2027). OpenLigaDB remains probe-only, user-entered and unverified; it supplies no detailed possession/shots/corners/tactical feed. Layer 7 remains BLOCKED.

## OpenLigaDB full observed-target collection — PR #218 merged

PR #218 merged to `main` as `49fed9f724e268b49af937831e215c99194c4830`. The recurring adapter target list now matches the 12 target shortcuts used by the qualification probe. The latest catalogue evidence identifies eight present target competitions: Premier League, La Liga, Bundesliga, 2. Bundesliga, Champions League, Europa League, Conference League and World Cup 2026. Four additional domestic shortcuts remain configured and are explicitly reported missing when absent from the current catalogue.

The collector now reports configured, catalogue-present and catalogue-missing shortcuts separately, and attempts full-season provider-native observations for every present target when its current-group change marker changes or a forced refresh is requested. A mocked integration test covers all eight observed target competitions. PR validation run [44738611502](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44738611502) passed the test suite and Ruff; the live source-smoke jobs were skipped because this was a pull-request run.

This expands quarantined observation coverage only. La Liga roster contamination, UEFA duplicate/conflicting result rows and World Cup `Unknown` result semantics remain held. No observation is promoted to canonical fixtures/results, standings, training or prediction. OpenLigaDB does not provide the detailed match-statistics and player datasets needed by Layers 7–8.

## StatsBomb Open Data full inventory — PR #219 merged

PR #219 merged to `main` as `a8e84a8c8e6d67f2cfd67ffbadeefff911eb0bdc`. The capability matrix and evidence review now record the pinned public repository inventory: 80 competition-season entries across 24 competitions; 4,235 event files, 4,235 lineup files, 426 selected-match 360 files, 80 match-metadata files and one competition catalogue (8,977 files; 16,126,670,930 declared bytes).

The catalogue includes historical target-competition datasets for Premier League, La Liga, Bundesliga, Serie A, Ligue 1, Champions League, Europa League, AFCON and FIFA World Cup. It is not a current-season/future-fixture feed. This inventory is based on the upstream Git tree and catalogue metadata; bulk payloads have not been downloaded or integrity-audited. StatsBomb remains restricted to non-commercial research with attribution. The next implementation is a resumable, competition-aware downloader that preserves raw files, hashes and per-file provenance in research-only storage; no canonical ingestion or production prediction use is approved.

PR validation run [44738830141](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44738830141) passed tests and Ruff. Live-source smoke jobs were skipped for the documentation-only pull request.

## Current-season-only scope and complete source-switch coverage — PR in review

The active data season is now explicitly defined as **2026/27** in `config/season_scope.json`. Historical match/statistics payloads are excluded from active collection. If a provider has no 2026/27 data, record the gap rather than substituting an older season. StatsBomb's pinned 80-row competition catalogue has zero 2026/27 entries, so its historical event, lineup and 360 payloads are not eligible for download.

OpenFootball JSON and Football.TXT collection now have an independent `openfootball` source switch. Both CLI collection commands check their allowed operation before starting Git retrieval. The daily workflow checks global + OpenFootball switches before the OpenFootball collection step and records a skipped status when disabled. The OpenFootball switch is independent of OpenLigaDB's switch; global OFF overrides both. New tests cover OpenFootball OFF/no-fetch and ON/mock-fetch paths, alongside the existing eight-candidate OFF/ON/global/isolation tests.

Evidence and limits are documented in `docs/CURRENT_SEASON_SCOPE_AND_SWITCH_AUDIT_2026-11-20.md`. This change does not activate held providers, resolve stale/conflicting data, or authorize prediction use. PR #220 merged to main as `4096ff51281dda95a6dd864b29ccff3f64421f81`. Final PR-head validation run `44742657445` passed 218 tests and Ruff; the post-merge main run `44742796446` also passed tests and Ruff. The same main run completed bounded current-season source checks and uploaded artifacts.

### Manual source-switch consistency — PR #221 merged

PR #221 merged to main as `3d09b3b2bfcd4630d30cfb57cc6c7f09da3ef3a3`. The manual source-switch workflow now synchronizes `docs/source_capability_matrix.v2.json` with `config/source_controls.json` before committing a per-source ON/OFF change. This prevents the matrix/config reconciliation test from failing after a legitimate switch change. PR validation run `44743558597` passed 219 tests and Ruff; the 11footy workflow's PR path completed with provider download steps skipped.

### Current-season smoke evidence (main run 44742796446)

The OpenFootball JSON collector fetched the eight configured 2026-27 competition files. Audit: 8 competitions, 8 seasons, 156 teams, 2,916 fixtures, 441 completed results, 156 derived standings rows and 156 derived team-performance rows; 0 errors and 16 warnings. Artifact: [openfooty-live-source-smoke-44742796446](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44742796446/artifacts/14632170894). These team-performance rows are derived from scores/results, not detailed match-event statistics.

StatsBomb catalogue qualification succeeded but found zero 2026/27 entries, so historical payloads remain excluded. OpenMatchday's current-season 2627 sample passed bounded qualification but remains held on upstream rights. openplay and WorldCup26 returned incomplete qualification results (404 and 500 respectively); no data was promoted. Football.TXT live smoke was skipped and its previous stale holds remain. OpenLigaDB general collection is now enabled through its own source switch; the collector still stores provider-native observations and does not normalize them into canonical fixtures/results.

## Layer 1 completion — project foundation (23 November 2026)

Layer 1 acceptance criteria from the governing project specification are met: the project runs, the repository/package folder structure exists, CSV outputs are created, and manual collection works. Evidence includes the successful package-install/test run #44734680471 and manual collection run [#45052786035](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45052786035), which ran the collection CLI and uploaded normalized CSV datasets plus the collection audit. The current main branch's post-merge test run for PR #469 also passed 537 tests and Ruff. This status is limited to the foundation layer; it does not qualify any source or mark collection data prediction-ready.

## Layer 11 repair checkpoint — durable diagnostics publication (23 November 2026)

PR [#469](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/469) merged as `ec277ecab5240249244f73b8d1d772d5adb4ba66`. The scheduled workflow previously generated the run report successfully but failed during publication because it attempted to consume outputs from the same step that generated them. The step now passes the staged report directory and ID directly from its Python staging process to the shell. Regression coverage prevents same-step output references. PR CI passed 537 tests and Ruff; post-merge main tests also passed. **Layer 11 remains IN PROGRESS** until a natural scheduled collection after this merge successfully publishes both dated JSON and Markdown reports to `diagnostics-reports`. No manual collection dispatch was used for this verification.

## Layer status

| Layer | Scope | Status | Current evidence / remaining acceptance work |
|---:|---|---|---|
| 1 | Project foundation | COMPLETE | Acceptance evidence: repository/package structure and configuration are present; main run 44734680471 installed the project and passed 200 tests plus Ruff; manual collection run [#45052786035](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45052786035) successfully executed the CLI collection commands and uploaded normalized CSV datasets and the audit; PR #469's post-merge main test run passed 537 tests and Ruff. This closes foundation only; source qualification and production readiness remain governed by their own layers. |
| 2 | Public-source extraction and adapters | COMPLETE | Layer 2 is COMPLETE against the uploaded specification's extraction-layer criteria. The 23 November completion checkpoint records reusable OpenFootball JSON/Football.TXT parsers, bounded public website extraction, raw payload/hash preservation and extraction artifacts. This does not qualify every source or competition and does not authorize prediction use. |
| 3 | Competition discovery and coverage | COMPLETE | `config/target_competitions.toml` now configures all 20 PDF targets with unique canonical competition/season IDs, an explicit documented source assessment and evidence references. `openfooty target-coverage-report` joins observed current-season coverage only through explicit source-native IDs and reports configured targets separately from observed, verified, held, stale and absent dataset cells. PR #471 CI passed 542 tests and Ruff. Discovery remains 15/20 candidate competitions; this is not 20/20 verified or prediction-ready coverage. See `docs/LAYER3_TARGET_COMPETITION_REGISTRY.md`. |
| 4 | Fixture collection | IN PROGRESS | OpenFootball's 25 November natural run collected 2,916 fixtures across eight competitions; ESPN's seven-competition quarantine run observed 72 events (6 completed, 2 live, 59 scheduled, 5 unknown); the Open-Matchday official schedule audit matched 47/47 ordered pairings and kickoff instants; Sportsevents24's Saudi sample matched 9/9 official SPL fixtures. The 26 November Football Charts scheduled probe successfully queried 15/15 domestic target leagues and returned 221 unique scheduled fixtures, including 130 in the next seven calendar days; peak daily volume was 57, not 90, and no explicit kickoff_utc was returned. Five OpenFootball Football.TXT candidates parsed 1,422 fixtures but were 50–65 days stale with 1,074 unknown lifecycle statuses. SportScore failed a temporal sanity check (an April 2026 fixture still marked upcoming on 26 November). These remain candidate/quarantine evidence, not full 20-competition verified coverage. Lifecycle transitions, timezone confirmation, independent source qualification and target gaps remain open. |
| 5 | Historical results | IN PROGRESS | The 25 November OpenFootball natural run collected 441 completed results across eight competitions. The 35-match official result sample agrees 35/35 across five competitions, but that sample validates Open-Matchday, not the separate Football Charts archive. The pinned Football Charts 2026.10 CC BY 4.0 CSV has 76,991 rows across 92 leagues/42 countries; the 2025/26 target subset covers 15/20 competitions with no target duplicate groups or full-time score conflicts, but its own 35-row official sample is still pending and goal-time metadata differs from the source card (85 affected rows including seven `Not found` sentinels). A separate 241/241 roster-alias comparison is exploratory and does not reconstruct the frozen 139/102 baseline; replaying pinned source blobs produces 100 generic-normalized matches or 150 with the later PL/La Liga aliases, not the frozen 139. Keep historical results in progress. |
| 6 | Standings and team performance | IMPLEMENTED | Provisional standings and team-performance derivations exist and are audited. They remain non-official and depend on stale/unverified result inputs; they are not accepted as current prediction data. |
| 7 | Match statistics | BLOCKED | No broad, current-season match-statistics source has passed the required provenance and coverage gates. Sportmonks base plans provide fixture statistics and lineups/formations, but its free plan is limited to Danish Superliga and Scottish Premiership; xG is a paid add-on and does not include shot-level xG or a live xG timeline. StatsBomb Open Data is historical and selected-match only (34 Bundesliga 2023/24 matches in the inspected file); xGTables' documented Understat archive download path returned an anti-bot challenge, so retrieval stopped without a workaround. Keep unsupported statistics missing rather than estimated. |
| 8 | Player information | IN PROGRESS | PR #688 and the FPL snapshot collector provide a Premier League-only availability prototype. Natural run #45722966177 (artifact #15072837059) captured 674 player-ID records across 20 teams. One snapshot is not a historical archive: 283/674 records lack next-round chance/news timestamps and 294/674 lack current-round chance values. No calibrated role-impact score or broad 20-competition player coverage exists. |
| 9 | Identity and data verification | COMPLETE (acceptance) | PR #436 and the offline replay passed all 10 PDF-defined acceptance checks: ambiguous mappings are held, evidence-supported mappings retain references/hashes, and original observations are preserved. Unresolved identities, source-lineage reviews and field-verification gaps remain a data-quality backlog; no canonical promotion or prediction authorization follows. |
| 10 | Automated collection | IN PROGRESS | Manual collection has been exercised and the natural scheduled main run #45721787817 completed successfully, restoring caches, collecting eight OpenFootball files and publishing its CSV/report artifact. The run's snapshot diff states `baseline_available=false`; it is the first baseline, with zero duplicate fixture IDs in that snapshot, so repeat-run deduplication/change detection is not yet demonstrated. The 26 November scheduled Football Charts fixture quarantine probe completed successfully (15/15 league calls); the post-merge Football.TXT candidate smoke run also completed successfully, but all five files were stale. OpenLigaDB was explicitly skipped because its network switch is OFF. |
| 11 | Diagnostics and reporting | IN PROGRESS | Natural run #45721787817 generated timestamped JSON/Markdown diagnostics and reported 8 source files, 2,916 fixtures, 441 results and 156 teams. PR #727 corrected collection-total aggregation to ignore reporting-only and skipped steps, and stopped counting files from a disabled source as missing; its tests/Ruff passed and post-merge main run #45798831494 passed. The next natural collection run is still required to verify the corrected published report. Request/held/verified/stale counters remain null when not instrumented; the canonical coverage matrix still has zero cells because source observations remain quarantined. |
| 12 | Production readiness | IN PROGRESS | The 26 November post-merge main test run #45798831494 passed tests and Ruff; the Football.TXT candidate smoke run #45798831396 also passed its collector job. This is not production readiness: fixture/result sources remain quarantined, target coverage is not 20/20 verified, match-statistics and player-availability features are incomplete, tactical compatibility is unvalidated, and weighted scoring/training/prediction remain explicitly disabled. |

## Current source status

| Source | Latest observed evidence | Status | Permitted use now |
|---|---|---|---|
| OpenFootball | Eight 2026/27 domestic JSON files plus separate Football.TXT candidate files; prior 2,916 fixture / 441 result snapshot is stale | Parser-tested; freshness warning | Parser/structure and historical research only with explicit freshness caveats; not current prediction-ready. |
| OpenLigaDB | Provider-native catalogue, fixtures/results and reconciliation observations; La Liga contamination, stale statuses and duplicate result conflicts remain | Probe-only; quarantined | Retain raw observations and reconciliation evidence only. No canonical promotion or model use. |
| OpenFootAPI | Official docs/terms/pricing/coverage reviewed 2026-11-20. Free Starter advertises 5,000 requests/month and 60/minute; no account/key or new live API request was created. | Qualification-only; upstream rights hold | Potential free fixtures/results/standings candidate only after an eligible Starter key, live response audit and per-record source/licence checks. No paid tier. |
| StatsBomb Open Data | Latest bounded catalogue probe returned HTTP 200 and 80 competition-season records | Research candidate; dataset-specific non-commercial scope | Exact dataset/version and terms must be checked; no broad production feed or current-season coverage claimed. |
| open-matchday | Latest bounded index and fixture sample returned HTTP 200; sample contained 280 fixture rows | Qualification-only; upstream lineage/rights hold | Keep as sample evidence. No automatic ingestion or independent-source credit. |
| openplay | Latest README and data-dictionary raw URLs returned HTTP 404 | Incomplete; upstream lineage hold | No ingestion. Revalidate source location and rights before retry. |
| worldcup26.ir | Latest fixtures and standings probes both returned HTTP 500; two attempts, zero successful responses | HOLD; qualification incomplete | No ingestion, mapping, training or prediction use. |
| 11footy | PR verification run 44734135636 observed switch OFF and zero provider requests; previous release integrity work remains incomplete | HOLD; upstream provenance/rights unresolved | No release download or model use until signer identity, upstream lineage and rights are resolved. |
| Football-Data.co.uk | Local CSV audit path only; no automated provider request | Permission hold | Written permission required for automated collection and model training; no automated ingestion. |

Provider-level terms never override upstream rights. Catalogue presence, HTTP success or a green diagnostic workflow is not source qualification or model-use approval.

### First combined collection evidence
Actions run `44060793385` completed on `main` via manual dispatch and uploaded artifact `openfooty-csv-44060793385` (ID `14316714630`). It contained 2,916 OpenFootball fixtures, 441 results, 156 teams, and 1,066 quarantined OpenLigaDB observations. Repeat run `44079406971` completed successfully on `main`, restored cache `openligadb-state-44060793385`, skipped unchanged PL/La Liga/Bundesliga markers, retained all 1,066 provider observations byte-for-byte (SHA-256 `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`), wrote/updated zero observations, and uploaded artifact `14327160033`. M1 first-run and repeatability acceptance is PASSED. See [the full audit](COLLECTION_REPEATABILITY_AUDIT_2026-11-17.md).### OpenFootball freshness finding
The 2026-11-17 combined artifact contained 2,916 fixtures and 441 completed results across eight competitions. The latest completed result in every competition was 2026-09-20 (58 days old), and 447 past-dated fixtures had no result row. Result rows cover 15.12% of all fixture rows and 49.66% of past-dated fixtures. The old audit `coverage_percent=100` represented fixture-catalogue coverage, not result completeness; audit v4 adds explicit result-coverage fields. Keep the source at `parser_tested`, not `validated` or `active`.

### OpenLigaDB La Liga roster failure

The first combined artifact contains 1,066 OpenLigaDB observations (PL 380, La Liga 380, Bundesliga 306). All 290 result-bearing observations preserve `HalfTime` and `After90Minutes` kinds, but every observation remains unverified. A full 20-team roster audit of `la1` against the official LALIGA EA SPORTS 2026/27 club register found four foreign clubs (AFC Ajax, AZ Alkmaar, Excelsior Rotterdam, SC Cambuur) and four missing official clubs (Athletic Club, Atlético de Madrid, CA Osasuna, FC Barcelona). After alias normalization, only 16/20 roster entries align; 140/380 `la1` fixtures involve at least one foreign club. Official roster: https://www.laliga.com/en-US/laliga-easports/clubs. The earlier ten-row sample is superseded and is not broad qualification evidence. No OpenLigaDB records are promoted.

### La Liga stale-status finding — retained 2026-11-17 snapshot

The retained 2026-11-17 artifact `14327160033` (CSV SHA-256 `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`) contained ten `la1` observations dated 6–8 November with `match_finished_flag=false` and 17 October `last_update_utc` values. Official LALIGA Matchday 12 results confirm completed scores for the eight genuine ordered pairings; IDs 85452, 85449, 85448, 85453, 85447, 85451, 85446 and 85454. IDs 85450 (Cambuur–Ajax) and 85445 (AZ–Excelsior) are the known foreign-club contamination. The official round's Osasuna–Athletic and Atlético–Barcelona fixtures are absent from this provider block.

A live read-only recheck on 2026-11-18 (Actions run [44270096047](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44270096047), artifact 14411633390) retrieved all ten IDs successfully. The current `la1/2026` season endpoint contained 380 rows / 380 unique IDs; all ten target IDs were present and the season and single-match projections agreed 10/10. All ten still returned `matchIsFinished=false` and the same 17 October last-update timestamps. All eight genuine LALIGA fixtures still had empty `matchResults` arrays (no `After90Minutes` result) despite the official completed scores. All ten current home/away team-ID pairs exactly match the retained artifact. Thus the stale finished flags, missing result rows for the eight genuine fixtures, and old update timestamps were reproduced in the live API on 18 November; this does not explain the provider-side cause or independently validate the official scores.

Keep all raw observations unchanged and quarantined; do not synthesize results, change flags, create canonical mappings or promote data. See [Issue #77 live recheck finding](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/77#issuecomment-6973641702) and the [official LALIGA Matchday 12 results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-12).

### OpenLigaDB Premier League and Bundesliga roster checks

Alias-normalized provider roster comparison against official 2026/27 lists aligned Premier League 20/20 and Bundesliga 18/18. Official lists: https://www.premierleague.com/en/news/4365156 and https://www.bundesliga.com/en/bundesliga/clubs. These are roster-only checks and do not verify fixtures, kickoffs or scores. La Liga remains 16/20, with four foreign clubs and 140/380 fixtures involving at least one foreign club.

### OpenLigaDB coverage finding

The corrected qualification artifact from Actions run `44053171617` parsed all four catalogue fields for all 88 catalogue rows and found 88 distinct shortcuts. For the configured target competitions it observed:
- Premier League: 380 match rows; 100 finished/result rows; 280 future rows with explicit UTC kickoff; latest finished match 2026-11-08 16:30 UTC.
- La Liga: 380 match rows; 109 finished/result rows; 261 future rows with explicit UTC kickoff; latest finished match 2026-11-02 20:00 UTC.
- Bundesliga: 306 match rows; 81 finished/result rows; 225 future rows with explicit UTC kickoff; latest finished match 2026-11-08 18:30 UTC.
- The configured Serie A, Ligue 1, Eredivisie, and Primeira Liga shortcuts were absent from that 2026 catalogue response.

These are provider-returned observations, not independently verified facts. OpenLigaDB is community-entered and does not guarantee accuracy, completeness, or timeliness. OpenLigaDB's 2026-08-10 announcement confirms that per-match `resultTypeKind`, not numeric `resultTypeID` alone, carries score semantics. The adapter preserves raw result JSON and the global catalogue; no score is selected or promoted.

## Immediate priorities

1. **M1 — combined collection and repeatability (PASSED):** manual run `44060793385` and default-branch repeat run `44079406971` both succeeded. The second run restored the first-run cache, skipped unchanged PL/La Liga/Bundesliga markers, retained all 1,066 provider observations byte-for-byte, wrote/updated zero observations, passed duplicate-key checks, and uploaded a second artifact. See [the repeatability audit](COLLECTION_REPEATABILITY_AUDIT_2026-11-17.md). This verifies workflow repeatability, not source accuracy or prediction readiness.
2. **M2 — independent source qualification (NO NEW SOURCE PASSED):** the 2026-11-17 review reconfirmed that OpenFootball mirrors/footballcsv are not independent, open-matchday is excluded due non-commercial terms and restricted upstream lineage, and StatsBomb remains research-only/held. PR #34 (merged commit `932553d7`) records that Fixture Download's terms prohibit the automated storage/reuse required here absent written permission, so it is excluded. Sporting Events remains held: its catalogue count (653) conflicts with the linked football detail page (171), whose preview lists opening-weekend/matchday events rather than a demonstrated complete club fixture schedule; lineage and automated-access permission are unverified. No candidate passed M2. The additional 2026-11-17 screen also excluded the third-party Flashscore scraper pending express written consent (Flashscore terms prohibit scraping/aggregation and automated requests), excluded Sofascore pending express written consent, and excluded footballapi.org because it requires a complimentary API key and prohibits bulk replication/rebuilding of its data. No candidate passed M2; see the new candidate-screening section in [SOURCE_REGISTER.md](SOURCE_REGISTER.md).
3. **OpenLigaDB verification:** investigate the confirmed La Liga roster contamination (four foreign clubs and 140/380 affected fixtures), verify league/season identity across the other two available competitions, reconcile fixture/kickoff identities and `After90Minutes` scores against independent permitted references, and repeat collections to measure corrections. Keep all observations quarantined until every gate passes.
4. **Competition expansion:** build a per-competition coverage matrix for all 20 targets. Do not label a competition supported based on catalogue presence alone.
5. **Match-statistics source discovery:** keep the dataset empty until upstream rights and access conditions are verified.
6. **PR #37 — additional M2 candidate screen (MERGED):** documentation-only changes excluding Flashscore/Sofascore pending express permission and excluding footballapi.org under its key/bulk-use terms. Merged to main as `61c1932d193acb0150f538fbf30f644d5a1b0307`; PR workflow run #210 (`44109814068`) passed. The current documentation branch records why open-matchday, xGTables, BTTS.football, Apify wrappers, and football.json mirrors do not provide a qualifying independent source.
7. **PR #38 — CSV mirrors and aggregators screen (MERGED):** documentation-only review merged to `main` as `243a8ecd6d735a3a9561edf9f3acb24b9e297cb0`; CI run #212 (`44110183881`) passed unit tests, Ruff, and the live OpenFootball smoke test. The review excludes open-matchday (non-commercial/restricted upstream lineage), xGTables (Sportmonks downstream), BTTS.football (no independent current-season feed), reviewed Apify wrappers/paid aggregation, and football.json mirrors (same OpenFootball lineage). No ingestion or source promotion was made. **New discovery follow-up:** SportScore remains held pending written clarification of endpoint scope and private long-term CSV/model-training rights; no probe or ingestion is approved. A World Cup-specific feed is not broad competition coverage and has no established reuse grant.

8. **Scheduled-trigger acceptance:** the one-time probe and temporary five-minute probe produced no `schedule`-event run in the checked Actions history. The temporary probe was removed (commit `d6dfbbe7`) to avoid excess scheduled invocations; the normal daily 06:15 UTC schedule remains configured. Verify its next natural run before marking scheduled execution accepted.
9. **PR #39 — tracker reconciliation (MERGED):** corrected the escaped line break in the scheduled-trigger priority list and reconciled PR #38 merge evidence. Merged to `main` as `7201942a7505227105e508c78674bf7863fb8f33`; PR CI run #215 (`44111517343`) passed unit tests, lint, and live OpenFootball smoke test. Post-merge `main` run #216 (`44111661241`) also passed both jobs and uploaded live-source smoke artifact `openfooty-live-source-smoke-44111661241` (artifact ID `14340847178`). This was a push-triggered CI/smoke run, **not** the scheduled collection workflow and does not satisfy Layer 10 schedule acceptance.
## Milestone issues

- [Issue #3 — M1: Validate first live OpenFootball collection and CSV artifacts](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/3)
- [Issue #11 — M2: Qualify a genuinely independent, permitted no-key football data source](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/11)



### Additional M2 candidate — SportScore (held)

The 2026-11-17 screen found a documented no-key API and API-specific terms that permit caching and derived analytics, with a visible dofollow attribution link required for the free tier. However, the terms prohibit raw-response mirroring and bulk-dataset redistribution; the project-specific permission for private long-term CSV archival/model training is unclear. The free-tier terms expressly describe `/api/widget/`, while the API reference also lists `/api/v1/` routes. No coverage/freshness probe or result reconciliation has been performed. Keep SportScore at `discovered` / `held`; seek written clarification before any adapter or ingestion. See [SOURCE_REGISTER.md](SOURCE_REGISTER.md#sportscore-public-api--discovered-held-pending-scope-clarification-reviewed-2026-11-17).

## Status-change rule

For every layer status change, record the evidence: commit/PR, test or workflow run, artifact/report, source review, and remaining caveats. A layer becomes `COMPLETE` only after all acceptance criteria in [PROJECT_GUIDELINES.md](../PROJECT_GUIDELINES.md) and the original project specification are satisfied.

### Continuation update — PR #40 and further M2 source screening (2026-11-17)

- **PR #40 — tracker reconciliation (MERGED):** records PR #39's merge and post-merge CI run #216. Merged to `main` as `8423961cfa9c6c910447b56aec23297546d3f257`. Post-merge Actions run #219 (`44113081699`) passed both the test/lint job and the live OpenFootball source smoke-test job, including CSV/audit artifact upload. This is a push-triggered validation run; it does not satisfy Layer 10's pending `schedule`-event acceptance.
- **SportScore follow-up:** the official API terms expressly permit caching responses in the user's own infrastructure and combining data into derived analytics, while prohibiting raw-response mirroring as a competing feed and bulk-dataset redistribution. The free-tier terms expressly cover `/api/widget/`, require a visible dofollow attribution link on every data-using surface, and do not expressly settle durable private CSV archival as a model-training corpus. The documented widget endpoints also do not yet demonstrate a complete competition-wide current-season fixture/result export. Keep SportScore `discovered` / `held`; seek written clarification before any probe or ingestion.
- **TheSportsDB:** official docs provide a shared public v1 key (`123`) without signup, and its terms permit API-content reuse subject to rights conditions. Because a key value is still required, it fails the project's strict no-sports-API-key rule. Exclude it; no adapter or data collection.
- **M2 outcome unchanged:** no new source is validated or active. OpenFootball remains `parser_tested`; OpenLigaDB observations remain quarantined. See [SOURCE_REGISTER.md](SOURCE_REGISTER.md#additional-m2-candidate-review--sportscore-and-thesportsdb-reviewed-2026-11-17) for the evidence and decision.

### Continuation update — PR #41 and official-site rights screen (2026-11-17)

- **PR #41 — M2 documentation update (MERGED):** recorded SportScore as discovered/held pending written clarification of long-term private CSV/model-training rights and full competition-wide current-season coverage; excluded TheSportsDB because its shared public key violates the strict no-key requirement. Merged as `f56724b9680dfc5bddb16108160281d2ee2f36c1`. PR CI run #220 passed; post-merge run #221 is being checked separately.
- **Premier League official website:** its terms reserve database/copyright rights and prohibit reuse/redistribution, including creation of a database from site content, and commercial use without prior written approval. Exclude automated collection and downstream use absent express written permission. Its Opta data-source disclosure is not a data licence.
- **Bundesliga official website:** its legal notice expressly reserves TDM rights and prohibits automated programmes/bots from accessing, analysing or downloading content, specifically including AI training. Exclude automated access and AI-training use.
- **WorldFootball.net:** its terms limit use to personal, non-commercial purposes absent express permission. Exclude it from this automated durable CSV/prediction project.
- **Scope:** these are terms-based exclusions; no scraping, probing, or access-control testing was performed. Do not use browser automation or mirrors to bypass these restrictions. The M2 outcome remains unchanged: no new source validated or active. See [SOURCE_REGISTER.md](SOURCE_REGISTER.md#additional-m2-rights-screen--official-league-sites-and-worldfootballnet-reviewed-2026-11-17).

### Continuation update — PR #42 merged and OpenLigaDB score spot-check (2026-11-17)

- **PR #42 — official-site rights screen (MERGED):** merged to main as 0c062eee7b390b74e6ce5c7b95eaa2fc01aba6df. Its pull-request Actions run #222 completed successfully. Premier League website reuse/database restrictions, Bundesliga automated-access/TDM restrictions, and WorldFootball.net's personal/non-commercial limitation are recorded in the source register. No scraping or bypass was performed.
- **OpenLigaDB representative score spot-check:** manually compared six completed observations from artifact 14316714630 against independent published match references: three Premier League and three Bundesliga; all six stored final scores matched. This is sample evidence only. Exact kickoff times, season-wide completeness, all result semantics, and the full observation set remain unverified. Keep every observation quarantined and source status at probe_only; do not promote or train on these rows.
- **La Liga remains excluded from qualification:** the previously confirmed four foreign clubs and 140/380 fixtures involving at least one foreign club remain unresolved.
- **Next acceptance work:** broaden the OpenLigaDB fixture/kickoff/score reconciliation, preserve source-native provenance, and continue M2 candidate qualification without relaxing the no-key, rights, independence, or coverage gates. See the detailed spot-check in SOURCE_REGISTER.md.

### Continuation update — PR #43 merged; expanded OpenLigaDB audit (2026-11-17)- **PR #43 — merged:** documentation-only evidence for the six-match manual score spot-check is now on main. CI Tests run #225 passed before merge; merge commit: 81035dac7fa966926c51d661a502fbe48dedaf44. The GitHub connector has not yet returned a post-merge workflow run for this commit, so post-merge CI is not claimed.
- **Cross-source result reconciliation:** exact date + ordered home/away identity matching (with team aliases) found 115 overlaps between OpenLigaDB and OpenFootball in the 2026/27 PL, Bundesliga and LaLiga artifact rows: 40 PL, 33 Bundesliga, 42 LaLiga. 114 final scores agree; one does not. OpenLigaDB match 86558, AFC Bournemouth–Brentford (2026-09-12), reports 2–1 while OpenFootball reports 2–2. Brentford FC and Premier League official match pages, plus BBC Sport and Sky Sports, confirm 2–2. This demonstrates a real provider score error; agreements are not proof of correctness. Kickoff clock/timezone was not compared because the OpenFootball artifact lacks timezone metadata. Full evidence is in SOURCE_REGISTER.md.
- **LaLiga contamination follow-up:** issue #44 tracks the 4 foreign clubs, 140/380 affected fixtures, four missing official clubs and required roster-validation gate. Racing Santander is treated as an alias of Real Racing Club de Santander, not as contamination.
- **Current decision:** OpenLigaDB remains probe_only; all 1,066 provider observations stay quarantined. No canonical mapping, score promotion, training or prediction use.

### Continuation update — PR #47 merged and new M2 candidate screen (2026-11-17)

- **PR #47 — OpenLigaDB multi-competition roster audit (MERGED):** merged to `main` as `90e2e9fe4e9eec3a30d7ae464736280ac9197e1a`. The PR head commit `af6d47dcd275649bfff1653e7fca291404de8ba5` passed Actions run #237: both the test/lint job and live OpenFootball source smoke-test job completed successfully. The change adds manually maintained 2026/27 Premier League (20 clubs) and Bundesliga (18 clubs) reference registers and re-audits persisted OpenLigaDB observations for La Liga, Premier League and Bundesliga on every collection run. Raw provider observations are not rewritten; all observations remain unverified and prediction readiness remains false. The passing roster checks (PL 20/20 and Bundesliga 18/18) do not validate fixture pairings, kickoffs, score accuracy or completeness. La Liga remains 16/20 with four foreign clubs and 140/380 affected fixtures. No post-merge workflow run has yet been confirmed for the merge commit.
- **New M2 lead — LiveScoreFootball / worldcup26.ir (DISCOVERED / HELD):** the public guide advertises keyless read endpoints and 33 verified competitions, while the API repository describes current verified coverage as focused on England and Spain with further countries planned. Authentication descriptions also conflict across public documentation. The code repository's ISC licence does not license underlying football data; no express rights for automated collection, long-term private CSV storage or AI/model-training use were identified, and the external listener's upstream lineage is not disclosed. No probe or ingestion was performed. See the new candidate entry in [SOURCE_REGISTER.md](SOURCE_REGISTER.md).
- **M2 decision unchanged:** no newly discovered source is validated or active. Continue only after source-specific rights, access, lineage, current-season coverage, freshness and independent reconciliation gates pass.
- **Next operational checkpoint:** verify the normal daily scheduled collection at 06:15 UTC on 2026-11-18 (09:15 East Africa Time). A manual or push-triggered run does not satisfy scheduled-trigger acceptance.

### Continuation update — PR #48 merged; automated cross-source audit added (2026-11-17)

- **PR #48 — merged:** the documentation-only candidate screen and tracker update merged to main as 401e03ac6879e0c3528ecca4a078da1dd16d3e1b. Actions run #239 (44118724932) passed both jobs: Python tests/Ruff and the live OpenFootball source smoke test, including CSV/audit artifact upload. The merged change records LiveScoreFootball/worldcup26.ir as held; it is not an approved ingestion source.
- **Expanded read-only reconciliation:** inspected the original combined artifact (ID 14316714630) and reproduced 844 exact date + ordered-team fixture overlaps across OpenLigaDB PL/Bundesliga/LaLiga. Among 120 completed-score comparisons using explicit After90Minutes semantics, 119 agree and one conflicts (AFC Bournemouth–Brentford, OpenLigaDB 2–1 vs OpenFootball 2–2). Five additional Premier League result overlaps were matched by the expanded explicit alias set versus the earlier 115-row comparison. The independent references already recorded in SOURCE_REGISTER.md support 2–2. OpenFootball is not ground truth; its result data is stale/incomplete, and its timezone fields are blank. The 844 fixture overlaps are not a completeness measure.- **La Liga identity hold remains:** 140 OpenLigaDB observations involve unmapped foreign-team participants; the separate roster audit continues to hold the competition. No fixture or score promotion is authorized.
- **Next implementation:** PR branch audit/openligadb-cross-source-reconciliation adds a deterministic read-only audit module, CLI command, regression tests, and a daily workflow report artifact. It preserves all source observations and canonical datasets; the output explicitly remains probe_only / prediction_ready=false.- **Scheduled-trigger acceptance remains pending:** a push-triggered CI run or manual collection does not prove the daily schedule trigger. Verify the next natural scheduled run at 06:15 UTC on 2026-11-18 (09:15 EAT).

### Continuation update — PR #49 merged; cross-source audit is now part of collection (2026-11-17)
- **PR #49 — merged:** merged to main as `f105159a1995bd3c8336d644269d8b29bd349823`. Final-head Actions run #245 (`44122106383`) passed the Python test suite, Ruff, and the live OpenFootball smoke test with CSV/audit artifact upload. The PR adds seven focused cross-source audit tests, a CLI command, and a scheduled/manual collection step. Post-merge `main` validation has not yet been confirmed separately.
- **Automated audit output:** every successful daily/manual combined collection now runs `openfooty audit-openligadb` and includes `openligadb_cross_source_audit.json` plus `openligadb_cross_source_audit.csv` in the 90-day CSV artifact. The report is timestamped, has a stable CSV header even with zero matches, uses explicit aliases and only After90Minutes scores, excludes ambiguous identities, and cannot change canonical CSVs or provider observations.
- **Current evidence:** artifact 14316714630 reproduced 844 exact date/team fixture overlaps and 120 completed-score comparisons: 119 agreements and one conflict. This is diagnostic evidence only. OpenLigaDB remains probe_only; all provider observations remain quarantined; La Liga roster contamination remains unresolved.
- **Next checkpoint:** verify the first natural scheduled run after this merge at 06:15 UTC on 2026-11-18 (09:15 EAT). Confirm that the new audit report is generated and uploaded, not just that the workflow starts. Scheduled-trigger acceptance remains pending until the actual `schedule` event is observed.

### Continuation update — PR #50 merged; Football Charts candidate screened (2026-11-17)

- **PR #50 — merged:** progress tracker reconciliation merged to main as `90300ed6f34df30b595155e0f440fa4e62cda445`. Actions run #247 (`44122451118`) passed tests/Ruff and the live OpenFootball smoke test with artifact upload. The tracker now records PR #49's merge and the new automated audit evidence. No separate post-merge run is claimed.
- **New M2 candidate — Football Charts:** its historical match/goal-timing dataset is published CC BY 4.0, but covers completed seasons only through July 2026 and documents quality caveats. Its live API offers a no-key tier, but the free terms are personal/research only, prohibit raw redistribution, and require a commercial plan for apps used by others. Upstream match-data lineage is not clear in the reviewed materials. Decision: historical snapshot held for possible historical-only review; live API excluded from the public-app pipeline. No probe or ingestion performed. See SOURCE_REGISTER.md.
- **M2 outcome unchanged:** no new independent current-season source has passed. OpenFootball remains parser_tested; OpenLigaDB remains probe_only/quarantined.
- **Next operational checkpoint:** the first natural scheduled collection after PR #49 merge is due 2026-11-18 at 06:15 UTC (09:15 EAT). Confirm schedule event, successful collection, audit JSON/CSV generation, and artifact upload before marking Layer 10 schedule acceptance.


### Continuation update — PR #51 merged; Football Charts source decision reconciled (2026-11-17)

- **PR #51 — merged:** the source-register review of Football Charts is now on `main` as commit `29d43a3b1ae7370a01842b3849b1b8ee8547fd06`. The PR-head Actions run #249 (`44122702908`) passed both the Python test/Ruff job and the live OpenFootball source smoke test; the smoke-test CSV/audit artifact `openfooty-live-source-smoke-44122702908` (artifact ID `14345517667`) was uploaded. This is PR validation evidence; it is not the scheduled combined collection run.
- **Football Charts decision:** the historical CC BY 4.0 snapshot remains held for possible historical-only evaluation after provenance and data-quality review. The free API remains excluded from this public-app pipeline under its personal/research-only terms and commercial-use restriction. Unclear upstream lineage prevents treating it as independent corroboration. No API call, dataset download, scraping, adapter, CSV ingestion, or prediction use was performed.
- **M2 outcome unchanged:** no new independent current-season source has passed. OpenFootball remains `parser_tested` with a material freshness warning; OpenLigaDB remains `probe_only` and quarantined, including the unresolved La Liga roster contamination. No records are promoted to canonical prediction inputs.
- **Next operational checkpoint:** observe the natural daily `schedule` event for **2026-11-18 06:15 UTC (09:15 East Africa Time)**. Verify that the combined collection actually starts, cache/state is restored, the OpenLigaDB cross-source audit JSON and CSV are generated, and all expected outputs are included in the uploaded artifact. A PR push, smoke-test workflow, or manual dispatch does not satisfy scheduled-trigger acceptance. Layer 10 schedule acceptance remains pending until this evidence is inspected.


### Continuation update — Issue #53 international-results historical source audit (2026-11-17)

- **Read-only qualification performed:** inspected the actual pinned Git blobs for `results.csv`, `shootouts.csv`, `goalscorers.csv`, and `former_names.csv` from `martj42/international_results` commit `b0948cb558c927c357db4067eac5b37b96d0e4bb`. The reproducible file hashes, row counts, coverage counts, data-quality findings, and references are in [INTERNATIONAL_RESULTS_AUDIT_2026-11-17.md](INTERNATIONAL_RESULTS_AUDIT_2026-11-17.md).
- **Coverage observed:** 1,068 FIFA World Cup finals rows plus 8,771 qualifiers; 845 African Cup of Nations finals rows plus 2,387 qualifiers. The data includes 104 rows for the 2026 World Cup and 52 rows for the 2025 AFCON edition across 2025/26. It is a completed-results archive, not a future-fixture feed.
- **Material quality findings:** actual results file has 49,940 rows through 2026-10-06, while the README still claims 49,459 through 2024. No missing scores were found, but one duplicate date/team key has conflicting Tahiti–New Caledonia scores. The 2025 AFCON final is stored as 3-0 Morocco, matching CAF's later forfeit ruling rather than the played 1-0 Senegal result; the source schema does not distinguish these outcome types.
- **Independent spot-check:** four ordinary played-result samples (2026 and 2022 World Cup finals; 2019 and 2023 AFCON finals) agreed with official FIFA/CAF references. A fifth sample, the 2025 AFCON final, exposed the administrative-result semantic issue. This targeted sample is not a dataset-wide accuracy estimate.
- **Decision unchanged:** source remains `discovered` / `held` for historical-only evaluation because record-level upstream provenance/rights are incomplete and the duplicate/outcome semantics need handling. No adapter, project data download, canonical write, identity mapping, training, or prediction use was performed. Issue #53 remains open for any further rights/provenance resolution.
- **Layer statuses unchanged:** this historical archive does not supply upcoming fixtures, kickoff times, or match statistics and does not resolve the current-season freshness or independent-source qualification blockers. It receives no future-fixture or prediction-readiness credit.

### Continuation update — PR #54 merged; international-results audit CI evidence (2026-11-17)

- **PR #54 — merged:** the read-only `martj42/international_results` historical-source audit is on `main` as commit `38b661ec64708da0cc7144affdd3e2995cae9dc5`.
- **Validation:** PR-head Actions run #253 (`44125537173`) passed the Python test suite, Ruff, Git transport verification, and the live OpenFootball collection/audit smoke test. The smoke-test artifact `openfooty-live-source-smoke-44125537173` (artifact ID `14347152413`) was uploaded.
- **Decision unchanged:** the international-results repository remains `discovered` / `held` for historical-only evaluation. Its CC0 statement is promising, but record-level upstream rights/provenance, the conflicting Tahiti–New Caledonia duplicate, and awarded-result semantics still prevent promotion. No adapter, canonical ingestion, training, or prediction use is authorized.
- **Scheduled collection remains pending:** PR #54's live smoke test is not the daily combined collection's `schedule` event. The next natural scheduled acceptance checkpoint remains 2026-11-18 at 06:15 UTC (09:15 EAT), including cache restoration, cross-source JSON/CSV audit generation, and artifact upload.


### Continuation update — PR #54 merged; historical-results audit and next operational checkpoint (2026-11-17)

- **PR #54 — MERGED:** the read-only audit of `martj42/international_results` is on `main` as merge commit `38b661ec64708da0cc7144affdd3e2995cae9dc5`. Final-head Actions run #253 (`44125537173`) passed both the Python test/Ruff job and the live OpenFootball source smoke-test job, including CSV/audit artifact upload. No separate post-merge workflow run has been confirmed.
- **Historical-source decision unchanged:** the archive remains `discovered` / `held` for historical-only evaluation. Its CC0 declaration is promising, but row-level upstream provenance/rights remain unverified; the conflicting Tahiti–New Caledonia duplicate and the 2025 AFCON awarded-result semantics require explicit handling. It supplies no upcoming fixtures or kickoff times and receives no future-fixture or prediction-readiness credit.
- **M1 repeatability remains PASSED:** combined run #44060793385 and repeat run #44079406971 succeeded. The repeat restored cache/state, skipped unchanged OpenLigaDB markers, retained all 1,066 observations byte-for-byte, wrote/updated zero observations, and uploaded its artifact. Do not repeat M1 unless a regression or cache/schema change warrants it.
- **Next operational checkpoint:** observe the natural daily `schedule` event for **2026-11-18 06:15 UTC (09:15 East Africa Time)**. Verify the combined collection succeeds, cache/state is restored, the OpenLigaDB cross-source audit JSON and CSV are generated, and expected CSV/report outputs are included in the uploaded artifact. A PR push, smoke-test workflow, or manual dispatch does not satisfy scheduled-trigger acceptance. Layer 10 schedule acceptance remains pending until the actual scheduled run is inspected.
- **Next development priority:** continue M2 independent-source qualification and OpenLigaDB identity/result verification without relaxing the strict no-key, rights, source-lineage, freshness, and coverage gates. Keep all OpenLigaDB observations and held historical-source rows out of canonical prediction inputs.


### Continuation update — PR #58 merged; refreshed Sporting Events review (2026-11-17)

- **PR #58 — MERGED:** the downstream-aggregator screen is on `main` as merge commit `159f31ef2646fd7c08dadeb7eef0eca3c73b9801`. Final-head Actions run #260 (`44127195631`) passed both the Python test/Ruff job and the live OpenFootball source smoke-test job, including CSV/audit artifact upload.
- **M2 screen:** 4Futbol discloses OpenLigaDB/OpenFootball lineage; Mon Sport Info attributes its dataset to OpenFootball/football.db; FootballRank lists already reviewed Football-Data.co.uk, OpenFootball/footballcsv and martj42 inputs; SportDex is a provider catalogue rather than a match feed. No new independent source passed.
- **Sporting Events re-check:** the general catalogue currently displays 653 football events, while its linked football detail page still reports 171 events and a last update of 2026-08-04. The Premier League detail page exposes only three generic event entries (season opener, opening weekend and Boxing Day), with no individual home/away team fixture rows or kickoff times. The site advertises commercial use with attribution, but the observed records do not meet match-level fixture coverage or freshness requirements. Keep it held as an event-calendar reference only; no adapter or ingestion.
- **M1 repeatability remains PASSED:** do not repeat it without a regression or a material collection/cache/schema change.
- **Next operational checkpoint:** inspect the natural daily scheduled collection at **2026-11-18 06:15 UTC (09:15 EAT)**. Verify the schedule event, restored cache, successful combined collection, cross-source JSON/CSV reports and uploaded artifact. A push, PR smoke test, or manual dispatch is not scheduled-trigger acceptance.
- **Next development priority:** continue M2 independent-source qualification and OpenLigaDB fixture/season/score verification. Keep all OpenLigaDB observations quarantined; no source or record is promoted.


### Continuation update — OpenLigaDB official score spot-check (2026-11-17)

- **New read-only verification:** the repeat artifact was sampled at approximately even chronological intervals: five completed Premier League and five completed Bundesliga observations. The `After90Minutes` score for all ten matched official club/league reports (10/10). Detailed match IDs, kickoff timestamps, source scores, official references and methodology are in [OPENLIGADB_OFFICIAL_SCORE_SPOTCHECK_2026-11-17.md](OPENLIGADB_OFFICIAL_SCORE_SPOTCHECK_2026-11-17.md).
- **Known conflict remains:** OpenLigaDB match 86558 (AFC Bournemouth vs Brentford, 2026-09-12) reports 2-1 while official reports record 2-2. Do not silently correct or promote this record.
- **Decision unchanged:** this targeted sample strengthens the Premier League/Bundesliga score evidence but does not establish full fixture/kickoff accuracy, completeness, freshness, correction reliability or dataset-wide accuracy. La Liga remains contaminated. OpenLigaDB stays `probe_only`; every observation remains quarantined.
- **Next qualification priority:** reconcile complete Premier League and Bundesliga fixture pairings/kickoff instants, quantify score discrepancies beyond the targeted sample, investigate the La Liga season/league contamination, and measure changes over separate scheduled collections. Do not create canonical mappings or prediction inputs.

### Continuation update — OpenFootball kickoff-time coverage audit (2026-11-17)

- **Read-only source audit:** inspected the raw 2026/27 JSON files for all eight configured competitions and compared their `time` fields with the combined collection artifact from run `44079406971` (artifact `14327160033`).
- **Coverage:** 1,413/2,916 fixtures (48.46%) have a source-provided time; 1,503 (51.54%) do not. Coverage ranges from Premier League 380/380 to La Liga 90/380. The normalized `kickoff_time_local` populated counts exactly match the raw source files.
- **Timezone limitation:** no `kickoff_timezone` is populated for any of the 2,916 rows. A supplied local clock value is not an exact UTC kickoff instant. Missing times remain blank; no default time or timezone may be inferred.
- **Decision:** no source or competition status changes. OpenFootball remains `parser_tested`; the time-coverage audit is not an accuracy or prediction-readiness certification. Full method and competition counts are in [OPENFOOTBALL_KICKOFF_TIME_COVERAGE_2026-11-17.md](OPENFOOTBALL_KICKOFF_TIME_COVERAGE_2026-11-17.md).


### Continuation update — OpenLigaDB full Premier League/Bundesliga fixture-pairing and date comparison (2026-11-17)

- **Read-only comparison:** compared the complete 2026/27 Premier League and Bundesliga fixture sets in artifact `14327160033` (run `44079406971`). After conservative club-name normalization, all 686 ordered home/away pairings matched one-to-one: Premier League 380/380; Bundesliga 306/306.
- **Calendar-date differences:** 66 pairings have different dates between providers: Premier League 32/380 (348 same-date), Bundesliga 34/306 (272 same-date). Offsets range from -1 to +2 days. These differences are unresolved, not automatically attributed to either provider.
- **Kickoff limitation:** OpenLigaDB supplies UTC timestamps for all 686 rows. OpenFootball supplies local times for all 380 Premier League rows and 108/306 Bundesliga rows, but no timezone for any row. Direct wall-clock-to-UTC comparison is not valid.
- **Decision:** this strengthens ordered fixture-pair coverage evidence but does not prove schedule accuracy or resolve the 66 date differences. OpenLigaDB remains `probe_only`; observations stay quarantined. No canonical mappings or prediction inputs are created. Full method and limitations are in [OPENLIGADB_FULL_FIXTURE_DATE_RECONCILIATION_2026-11-17.md](OPENLIGADB_FULL_FIXTURE_DATE_RECONCILIATION_2026-11-17.md).


### Continuation update — official OpenLigaDB fixture-date reconciliation (2026-11-17)

- **Read-only follow-up:** checked all 66 Premier League/Bundesliga calendar-date disagreements from artifact `14327160033` against official competition schedules. The complete one-to-one ordered home/away pairing baseline remains 686/686.
- **Official confirmation:** all 32 Premier League date disagreements (Matchdays 10–16) match the dates in the Premier League's November/December 2026 fixture-amendment announcements. Of 34 Bundesliga disagreements, 25 (Matchdays 12–18) match the official DFL matchday schedules. Total: 57/66 date differences (86.4%) corroborated to OpenLigaDB's announced date for this snapshot.
- **Still unresolved at exact-date/time level:** nine Bundesliga Matchday 24 fixtures show OpenLigaDB 2027-03-02 versus OpenFootball 2027-03-03. The DFB confirms the same nine pairings and the official 2–4 March 2027 matchday window, so both provider dates fall inside the window; exact day/time are not yet scheduled. The DFL's 2026-11-05 notice says exact scheduling will be announced no later than the week beginning 2026-12-21. Do not select either provider value as canonical before the exact official schedule is published.
- **Caveats:** the Chelsea–Aston Villa Premier League fixture on 2026-12-21 remains subject to the official EFL Cup contingency. This was a calendar-date check, not a kickoff-time/UTC comparison; OpenFootball has no timezone for these fixture rows. Preserve both raw source values and provenance.
- **Decision unchanged:** the new evidence strengthens date verification for these 57 fixtures but does not establish OpenLigaDB-wide accuracy, completeness, score correctness, correction latency, or freshness. The known Bournemouth–Brentford score conflict and La Liga roster contamination remain. OpenLigaDB stays `probe_only`; all observations remain quarantined. No canonical mapping, training, or prediction use is authorized. M2 and Layer 9 remain in progress.
- **Full evidence:** [OPENLIGADB_OFFICIAL_DATE_RECONCILIATION_2026-11-17.md](OPENLIGADB_OFFICIAL_DATE_RECONCILIATION_2026-11-17.md).
- **Next qualification priority:** resolve the nine Matchday 24 dates after DFL confirmation; continue score/fixture verification and measure changes across separate scheduled collections. Separately verify the next natural scheduled collection on 2026-11-18 at 06:15 UTC (09:15 EAT); a push, manual dispatch, or smoke test does not satisfy scheduled-trigger acceptance.


### Continuation update — La Liga provider-name alias defect found (2026-11-17)
- Reinspected the exact 380-row OpenLigaDB repeat-run artifact and found missing explicit provider-name aliases in `src/openfooty/roster_validation.py`. Examples include `FC Getafe`, `FC Sevilla`, `FC Malaga`, `FC Valencia`, `FC Villareal`, `Espanyol Barcelona`, `Deportivo Alaves`, and `Deportivo A Coruña` (the latter corresponds to official `RC Deportivo`). The documented 16/20 roster alignment must be supported by the code, not just the report.
- A new regression test models the actual provider spellings and the observed 20-club double-round-robin shape. It asserts the correct four foreign clubs, four missing official clubs, 140 out-of-roster fixtures, and all 380 fixtures held.
- Further read-only analysis: the payload has 380 unique match IDs; every club has 19 home and 19 away fixtures; all 190 unordered club pairs occur exactly twice. Against the same-season OpenFootball file, only 110/380 ordered home-away pairings align (101 same calendar date, 9 date differences); 270 do not align, including 130 fixtures whose two participants are roster-listed. OpenFootball is only parser-tested, so this is discrepancy evidence, not ground truth.- **Safety decision:** do not isolate/promote the 240 fixtures that contain only roster-listed clubs. The additional 130 ordered-pair discrepancies demonstrate that roster membership alone is insufficient. Keep all 380 La Liga observations quarantined. No canonical mappings, standings, model training, or predictions are authorized.
- Implementation and regression coverage are in the current PR branch `fix/laliga-provider-name-aliases`; verify CI before merge.

### Continuation update — official La Liga fixture-pair reconciliation (2026-11-17)
- Compared the retained OpenLigaDB 2026 `la1` snapshot (run 44079406971, artifact 14327160033) with the official LALIGA EA SPORTS 2026/27 full-season calendar and official club register.
- The official schedule was checked as 38 matchdays / 380 ordered pairings, with 20 clubs and 19 home plus 19 away fixtures per club. The provider snapshot has 380 unique match IDs and 380 unique ordered pairings.
- **240/380 provider pairings match the official calendar exactly.** All 240 are rows whose two participants are on the official roster.
- **140/380 do not match.** All 140 contain at least one of AFC Ajax, AZ Alkmaar, Excelsior Rotterdam or SC Cambuur; each foreign club appears 19 times home and 19 times away. There are zero unmatched provider pairings with both participants on the official roster. Athletic Club, Atlético de Madrid, CA Osasuna and FC Barcelona are absent from the provider roster.
- The official schedule resolves the earlier 130 roster-only pairings that differed from OpenFootball: those 130 are present in the official LALIGA calendar. OpenFootball is not ground truth for this comparison.
- **Decision:** retain all 380 raw observations in quarantine. The 240 are corroborated for pairing identity only, not kickoff instants, scores, status or completeness. The 140 contaminated rows remain held. No canonical mappings, result promotion, standings, training or prediction inputs are authorized.
- Full method, snapshot hashes and 140 held provider-native IDs: [OPENLIGADB_LALIGA_OFFICIAL_FIXTURE_RECONCILIATION_2026-11-17.md](OPENLIGADB_LALIGA_OFFICIAL_FIXTURE_RECONCILIATION_2026-11-17.md).
- Next: verify official kickoff instants and completed scores for the 240 matching pairings; separately investigate the 140 contaminated rows. Continue to observe the natural scheduled collection on 2026-11-18 at 06:15 UTC (09:15 EAT); manual runs do not satisfy schedule acceptance.


### Continuation update — La Liga official score spot-check (2026-11-17)

- PR #66 merged to `main` as `64071d865cac60bb626d59336b2d361bd79743e9`. PR-head Actions run #275 passed tests, Ruff, Git transport verification, live OpenFootball collection/audit smoke test and artifact upload. Post-merge main run #276 also completed successfully.- Using the same retained OpenLigaDB artifact (run 44079406971, artifact 14327160033), identified 69 completed observations among the 240 official-roster fixture-pair matches.
- Selected ten clean completed matches at approximately even chronological intervals. Extracted only `resultTypeKind == After90Minutes` and compared each score with the official LALIGA 2026/27 matchday results or match page. Result: **10/10 agreed**.- This is targeted sample evidence only. The remaining 59 clean completed scores, 40 contaminated completed observations, kickoff instants, time zones, correction latency and completeness remain unverified.
- **Decision:** all OpenLigaDB observations remain quarantined and `unverified`; no score promotion, canonical mapping, standings, training or prediction use is authorized.- Full method and ten match-level references: [OPENLIGADB_LALIGA_SCORE_SPOTCHECK_2026-11-17.md](OPENLIGADB_LALIGA_SCORE_SPOTCHECK_2026-11-17.md).
- Next: verify the remaining 59 clean completed La Liga scores against official match centres; separately investigate the 40 contaminated completed rows and 140 out-of-roster fixtures. Continue to observe the natural scheduled collection on 2026-11-18 at 06:15 UTC (09:15 EAT).


### Continuation update — complete clean La Liga score reconciliation (2026-11-17)

- The earlier 10-match spot-check was expanded to all completed OpenLigaDB La Liga rows whose participants and ordered pairings match the official LALIGA 2026/27 roster/calendar.
- Compared all **69/69** `After90Minutes` scores against the official LALIGA result pages for matchdays 1–11. **69 agreed; zero disagreements; zero missing official score references.**
- The 40 completed observations involving the four out-of-roster clubs remain excluded and unresolved. The other 171 roster-clean observations are not marked completed in the retained snapshot.
- Full provider-native match IDs, kickoff timestamps, scores and official matchday links are recorded in [OPENLIGADB_LALIGA_COMPLETED_SCORE_RECONCILIATION_2026-11-17.md](OPENLIGADB_LALIGA_COMPLETED_SCORE_RECONCILIATION_2026-11-17.md).
- **Decision:** this completes score cross-checking for the 69 clean completed La Liga rows in this artifact only. All 380 observations remain quarantined and `result_verification_status=unverified`. No canonical mappings, result promotion, standings, training or prediction use is authorized.
- Remaining gates: 140 out-of-roster fixture rows / 40 contaminated completed scores; kickoff UTC/timezone verification; provider correction latency and full-season completeness. Observe the natural scheduled collection on 2026-11-18 at 06:15 UTC (09:15 EAT).


### Provider contamination identity check — 2026-11-17

- Rechecked source metadata for the 380 OpenLigaDB La Liga observations: `league_shortcut=la1`, `league_id=4936`, `league_name=LaLiga EA Sports 2026/2027`, season `2026`.
- The public OpenLigaDB 2026 catalogue independently lists LaLiga as `la1` / ID 4936 and Eredivisie separately as `ERE` / ID 6027. Therefore the observed contamination is not explained by a simple wrong league ID in the retained snapshot.
- The four out-of-roster clubs (Ajax, AZ, Excelsior Rotterdam, SC Cambuur) are listed by the official Eredivisie organisation as Eredivisie clubs. This supports a cross-league contamination diagnosis within the La Liga fixture records, but does not identify whether the fault is in the upstream API, source editing, caching or our collection/import path.
- Next diagnostic: compare provider-native single-match retrieval for affected IDs with the original collection response and persisted CSV rows; retain raw evidence and do not rewrite or drop observations.


### Contaminated La Liga provider-response provenance — 2026-11-17

- A read-only audit compared all 140 out-of-roster rows from retained artifact 14327160033 / run 44079406971 with a fresh season response and all 140 documented individual-match responses.
- All 140 matched the retained CSV on core fields and all 140 fresh season/single endpoint pairs agreed on those fields.
- The original CSV raw record hash matched neither fresh endpoint for any row; the CSV does not retain full baseline raw JSON, so the changed raw fields cannot be identified retrospectively.
- Fresh season and single-match raw payload hashes agreed for 139/140. Match 85382 differed only in goal-event metadata paths under `goals[1]` and `goals[2]` (goal IDs, scorer IDs/names, comments, overtime flags and scoreTeam2); core fixture/result fields still agreed.
- Interpretation: contamination is present in provider-native responses, not introduced by our CSV parsing/upsert path. The precise origin inside the provider's data-entry/storage process remains unknown. Match 85382 goal-event data remains unresolved.
- Full match-level evidence: [provenance artifact](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44141785002/artifacts/14355166916).
- No provider data was changed or promoted. All 380 observations remain quarantined and unverified. Next: correct the audit's CLI summary-key regression, rerun the full provenance audit, and investigate the 85382 goal-event mismatch separately.


- The corrected audit workflow completed successfully on its second full execution: Actions run #3 / 44141785002, artifact 14355166916. The successful artifact is linked in the qualification report. Results reproduced the first refined report: 140/140 core-field matches; 139/140 fresh full-payload hashes agree; match 85382 differs only in goal-event metadata. The CLI summary-key defect is fixed.


### Continuation update — PR #80 merged; OpenLigaDB diagnostic cadence corrected (2026-11-17)

- **PR #80 — MERGED:** the repeated match-85382 endpoint audit now spaces every provider request by 60 seconds, including the boundary between repetitions. Three paired repetitions therefore make six requests with five 60-second waits; the existing 10-minute workflow timeout accommodates the planned run and request timeouts.
- Added a regression test asserting the six-request order and all five configured waits. PR Actions run #44154323709 passed Python tests, Ruff, Git transport verification, live OpenFootball source smoke test, and artifact upload (artifact ID `14360122747`). The merge commit is `f45f0497281f18ae3a8ca2018d2c6d62690cdaa9`.
- **Important distinction:** this validates the diagnostic implementation and its request spacing, not the live OpenLigaDB endpoint comparison. The focused audit workflow remains manual (`workflow_dispatch`) and has not yet been run. No new OpenLigaDB requests or data changes were made by PR #80.
- Match 85382's goal-event discrepancy remains unresolved; all 380 La Liga observations remain quarantined and unverified. Issue #77 remains open for provider explanation and correction evidence.


### Continuation update — OpenLigaDB match 85382 audit completed; PRs #82/#83 merged (2026-11-17)

- **PR #82 — MERGED:** added the maintainer-facing OpenLigaDB La Liga contamination report draft, including all 140 affected match IDs, provenance limitations, and quarantine safeguards. Merged as `144c0fb5d674bfa7f1b51634ecfd07de15aefb13`; PR CI run #304 (`44155453208`) passed. The draft is stored in `docs/OPENLIGADB_MAINTAINER_REPORT_DRAFT_2026-11-17.md`; it has not been submitted to OpenLigaDB. Creating an external issue was blocked by GitHub integration permissions (403); no external issue/email was sent.
- **Repeated match 85382 endpoint audit — PASSED:** Actions run `44155045595` completed successfully and uploaded artifact `14360133868`. Three paired requests were made with 60-second spacing (six HTTP 200 responses). The season and single-match endpoints returned the same three goal records with identical fields by `goalID`; only order differed: season `148052, 148054, 148053`, single-match `148052, 148053, 148054`. Thus the earlier positional comparison was misleading; no per-goal content mismatch was found. This does not establish that the fixture belongs to La Liga or independently verify its result.
- **PR #83 — MERGED:** audit output now distinguishes exact JSON equality from semantic goal-event equality ordered by stable `goalID`; a regression test covers reordered arrays. The maintainer draft now links the completed audit and corrects its interpretation. Merged as `b2777e962bc2504c180135f3bd18f63615c22259`. PR workflow run #306 (`44156489936`) passed unit tests, formatting/lint, and live OpenFootball smoke test/artifact upload. Post-merge `main` run `44156627047` also passed both jobs and uploaded live-source smoke artifact `14361466503`.
- Issue #77 was updated with the audit finding and merge evidence. **All 380 OpenLigaDB La Liga observations remain quarantined and unverified**; no provider observations were changed, no canonical mappings or score promotions were made, and no standings/training/predictions use these records.
- **Remaining OpenLigaDB gates:** investigate why 140 fixtures involving four Eredivisie clubs appear in the `la1` season; independently verify fixture membership, kickoffs/time zones, completeness and correction latency; retain quarantine until each gate passes. External maintainer notification remains pending permission/access.
- **Fresh OpenFootball smoke evidence:** the post-merge live source audit passed with 8 competitions, 2,916 fixture rows, 441 completed-result rows, 156 teams, and zero errors. It still emitted 16 warnings: all eight competitions' latest result was 2026-09-20 (58 days before the 2026-11-17 snapshot), and 447 past-dated fixtures lacked results. This is structural/source retrieval success, not current prediction readiness; OpenFootball remains `parser_tested`.


### Continuation update — expanded international-results source spot-check (2026-11-17)

- Extended the read-only review of `martj42/international_results` without downloading data into project data directories or changing canonical CSVs.
- Added a 10-match 2026 FIFA World Cup knockout sample: **10/10 scores matched** FIFA's official results page.
- Added an eight-match 2025 AFCON sample spanning group stage, quarter-finals, semi-finals, bronze match and final. Seven played-score rows matched CAF official reports; the final's `Morocco 3-0 Senegal` value matches CAF's 17 March 2026 administrative forfeit ruling, while the original played result was `Senegal 1-0 Morocco`.
- CAS heard Senegal's appeal on 8 October 2026 and expects a reasoned award at the end of November 2026. As of 17 November, the case remains pending. Do not reinterpret the AFCON final row as an ordinary played score.
- Full expanded evidence and official links are in [INTERNATIONAL_RESULTS_AUDIT_2026-11-17.md](INTERNATIONAL_RESULTS_AUDIT_2026-11-17.md).
- **Decision unchanged:** keep this candidate `discovered` / `held` for historical-only evaluation. The CC0 licence is promising, but record-level upstream lineage remains unverified, the 1974 Tahiti–New Caledonia duplicate has conflicting scores, and the schema does not distinguish awarded results. No adapter, ingestion, canonical mapping, training or prediction use.


### Post-merge evidence — PR #84 (2026-11-17)

- PR #84 merged to `main` as `894159299b10c8cc10592f2949f69c8305605ffc`.
- PR Actions run (`44157326940`) passed unit tests, formatting/lint, Git transport verification, live OpenFootball collection/audit, and artifact upload (artifact `14361971326`).
- Post-merge `main` run `44157449171` also passed both test and live OpenFootball smoke-test jobs and uploaded artifact `14361307534`.
- This is documentation/source-qualification evidence only. The international-results candidate remains held and is not ingested or used for prediction.


### Documentation reconciliation — match 85382 evidence (2026-11-17)
The qualification and source-register summaries have been aligned with the completed repeated audit (run `44155045595`, artifact `14360133868`). The earlier 139/140 exact raw-payload hash result remains historically correct, but its positional goal-event diff was misleading: both endpoints returned the same goal records and per-goal fields by `goalID`, in different array order. No goal-event content mismatch was found. The La Liga competition contamination remains unresolved, and all 380 observations remain quarantined.


### Continuation update — PR #85/#86 and official La Liga reconciliation (2026-11-17)
- **PR #85 — MERGED:** reconciled PR #84 merge and verification evidence. Merge commit: `640f3c276a3055c2519f6e1f8319e48d2941e734`.
- **PR #86 — MERGED:** corrected the match 85382 endpoint interpretation. The repeated three-pair audit (Actions run `44155045595`, artifact `14360133868`) found the same three goal records and identical per-goal fields by stable `goalID`; only array order differed. PR #86 merged as `3820fc841fd42b703a35dc964ed342c48ba94466`; CI run `44164920145` passed tests, formatting/lint, live OpenFootball smoke test and artifact upload.
- **Official La Liga fixture-pair reconciliation:** all 380 official ordered pairings were structurally checked. Of 380 OpenLigaDB `la1` rows, 240 ordered pairings match the official LALIGA 2026/27 calendar; 140 unmatched rows all contain at least one out-of-roster club. No unmatched row has two official-roster participants. This verifies pairing identity only, not kickoff instants or provider completeness. See `OPENLIGADB_LALIGA_OFFICIAL_FIXTURE_RECONCILIATION_2026-11-17.md`.- **Completed-score reconciliation:** all 69 completed observations among the 240 clean pairings match official LALIGA `After90Minutes` scores (69/69). The 40 completed contaminated observations remain held; all 380 provider observations remain quarantined and `result_verification_status=unverified`. See `OPENLIGADB_LALIGA_COMPLETED_SCORE_RECONCILIATION_2026-11-17.md`.
- **Next acceptance gate:** independently verify kickoff instants/time-zone conversions for the 240 clean pairings, assess provider update/correction latency and season completeness, and keep the 140 contaminated rows held pending provider explanation/correction. Do not promote any observation based on these reconciliations alone.

### Continuation update — La Liga kickoff audit batches 11–13 (2026-11-17)

- **PR #99 — MERGED:** batch 11 recorded six clean matchday 11 kickoff comparisons; all 6/6 exact. Four out-of-roster provider observations were excluded, and four official pairings were absent from the clean provider subset. Merge commit: `d1e7e3467ef90cda89d0463b0bc051078946d412`. CI run `44174050111` passed tests, formatting/lint, live OpenFootball smoke test, and artifact upload.
- **PR #100 — MERGED:** batch 12 recorded eight clean matchday 12 kickoff comparisons; all 8/8 exact. Two out-of-roster provider observations were excluded, and two official pairings were absent from the clean provider subset. Merge commit: `0c50b3fc7f24b40d7d8514d9214261a75abad458`. CI run `44175305936` passed tests, formatting/lint, live OpenFootball smoke test, and artifact upload.
- **PR #101 — MERGED:** batch 13 recorded six clean matchday 13 scheduled-kickoff comparisons; all 6/6 published schedule values match the retained provider UTC timestamps after the documented UTC+01:00 conversion. These fixtures were still upcoming at retrieval time, so this is scheduled-time evidence only, not actual kickoff verification. Four out-of-roster provider observations were excluded, and four official pairings were absent from the clean provider subset. Merge commit: `6a82f3bca455fa5aa10dd4b6438f08d4b9912a37`. CI run `44175537718` passed tests, formatting/lint, live OpenFootball smoke test, and artifact upload.
- All 380 OpenLigaDB La Liga observations remain quarantined and `result_verification_status=unverified`. No canonical mappings, result promotion, standings, training inputs, or prediction inputs were changed.
- Issue #88 remains open. Continue row-level kickoff verification for the remaining clean pairings; recheck matchday 13 actual kickoff instants after the fixtures; separately investigate the 140 out-of-roster observations, provider correction latency, and season completeness.


### Layer 9 cumulative kickoff evidence reconciliation — 2026-11-18

- Matchdays 1–10: 63 exact actual kickoff-instant comparisons (PRs #89–#98).
- Matchday 11: 6 additional exact actual kickoff-instant comparisons (PR #99).
- Matchday 12: 8 additional exact actual kickoff-instant comparisons (PR #100).
- **Actual kickoff evidence total: 77/240 clean ordered-pairing observations.**
- Matchday 13: 6 exact comparisons against the published schedule (PR #101), explicitly classified as scheduled-time evidence because the matches had not yet been played on 2026-11-17. They are not included in the 77 actual-kickoff total.
- **Initial raw/schedule evidence: 83/240**, consisting of 77 actual-kickoff verified and six Matchday 13 schedule-only rows that were later rechecked after completion. A separate 17-row official kickoff overlay is now represented in model features; therefore 100/240 have an exact kickoff in raw data or overlay and 140/240 remain unresolved. No extrapolation is made to unobserved fixtures.
- The scheduled collector workflow definition remains configured for 06:15 UTC daily (cron `15 6 * * *`) with `workflow_dispatch`; configuration inspection alone does not prove that the 2026-11-18 scheduled event fired. A run with event `schedule` and its uploaded artifact must be independently inspected before repeatability is credited.
- All 380 OpenLigaDB observations remain quarantined and `result_verification_status=unverified`. Issue #88 remains open.


### Continuation update — expanded source discovery and rights screen (2026-11-18)

- **open-matchday reviewed and excluded:** although it advertises 75 competitions, daily fixtures/results and selected match statistics, its own terms restrict use to informational/non-commercial purposes. Its README also discloses upstream dependencies including OpenLigaDB, an ESPN site API, football-data.co.uk, FotMob and Soccerway; the compilation does not override those providers' rights. It is not eligible for ingestion, training, prediction or independent corroboration.
- **RadarFooty and BTTS.football reviewed as methodology references, not providers:** RadarFooty discloses underlying feeds including football-data.org/API-Football and OpenFootball; BTTS.football uses OpenFootball for completed-season data and a paid API-Football feed for current-season figures and upcoming fixtures. Neither grants a new independent no-key source for this project.
- **Useful engineering practices captured:** immutable source snapshots/hashes, expected-fixture denominators, explicit missing/awarded/cancelled exclusions, and publication blocks for unresolved score conflicts. These are design references only; no third-party data was copied.
- **Verification direction:** continue targeted read-only comparison against official UEFA, DFB/Bundesliga and LALIGA records for fixture identity, kickoff and score checks. Official sites are not approved bulk scrapers by default; each automated access route still requires a source-specific rights/access screen.
- **M2 outcome unchanged:** no new independent source validated or activated. No provider data, canonical rows, model inputs or competition readiness were promoted. Next source gap is legally reusable current-season match statistics and dependable kickoff/status metadata.


### Continuation update — Layer 7 source discovery expanded (2026-11-18)

- **Cornerflick identified as a promising structured match-data lead:** its public catalogue advertises finished-match JSON/CSV, season result exports, timelines, lineups and team stats (possession/shots/corners), plus freshness and correction metadata. Its CC BY 4.0 applies to Cornerflick's compilation, while underlying match facts are supplied by upstream providers under their own terms. The upstream providers and rights for long-term CSV retention/model/commercial use are not established. Decision: HOLD pending written upstream provenance and permission; no probe or ingestion.
- **World Football Database:** publishes static machine-readable JSON for competitions, seasons, teams and selected recent matches, but explicitly disclaims blanket redistribution rights because records can include separately licensed upstream data. Decision: HOLD pending record-level provenance and written reuse permission.
- **Gamblistics Lab dataset:** potentially useful EPL match/team/player statistics in JSONL, but visible metadata does not yet establish licence, upstream lineage or product/model-use rights. Decision: HOLD; no download.
- **SportsDataVault and Soccer Data API:** documented broader stats coverage, but paid subscription/account terms conflict with the project's free/no-key requirement. Not pursued.
- **Layer 7 remains blocked:** this pass found promising leads, not an approved source. No data was downloaded, no adapter created, and no provider/canonical/training/prediction status changed. Next action is rights/provenance clarification for Cornerflick while M3 OpenLigaDB verification continues.


## Revised execution checkpoint — 2026-11-18 (PRs #165–#169)

This checkpoint supersedes earlier counts where later merged evidence provides a newer denominator or interpretation. Research/qualification evidence remains separate from production readiness.

### Merged evidence updates

- **PR #165 — merged** (`19f3c887873e2989963f98dca15f265e6f2829d1`): OpenLigaDB team ID 356 contamination is established in provider-native LaLiga and UCL records. The same ID is labelled Excelsior Rotterdam in provider rosters and appears in 38 LaLiga rows, eight UCL rows and 34 Eredivisie rows. The LaLiga crosswalk aligns all 38 dates and Barcelona home/away positions; 32/38 opponents match and six do not. The six mismatched provider match IDs are 85344, 85445, 85521, 85561, 85585 and 85670. No global remapping is authorized; affected LaLiga/UCL observations remain quarantined.
- **PR #166 — merged** (`1154e8cf072dc60d4aa34606ed9ceb16f25972b2`): 2. Bundesliga ordered pairings are 306/306 against the DFL baseline; completed results are 99/99; standings aggregates are 18/18. The initial exact UTC kickoff audit was 162/306 through Matchday 18; the latest Matchday 34 check raises the current count to **171/306**. The remaining 135 fixtures (Matchdays 19–33) await exact kickoff times. The DFL's 5 November 2026 notice says exact times were confirmed only through Matchday 18 and that the next scheduling round would be announced no later than the week beginning 21 December 2026: https://www.bundesliga.com/en/bundesliga/news/confirmed-kick-off-times-dates-2026-27-fixtures-23955. Do not infer kickoff instants from provisional date windows.
- **PR #167 — merged** (`9860838c6d03a07f3fe62d7eb9abb6afe2ad02ad`): initial FIFA 104-match reconciliation retained.
- **PR #169 — merged** (`2ec82dbfbe163ad9ec3e8575c8579d5f608b62dc`): corrected FIFA penalty normalization. All 104 cumulative final outcomes match; explicit AfterExtraTime outcomes match 9/9; penalty tallies match 4/4 after subtracting the score after extra time from the cumulative AfterPenalties score. There are zero confirmed penalty-score errors.

### FIFA regulation-time follow-up — still research-only

The 104-row ledger contains 95 provider rows whose resultTypeKind is Unknown; these must not be interpreted as regulation-time scores. FIFA's official Training Centre publishes separate group-stage and knockout match-report hubs covering 72 and 32 fixtures respectively:

- Group stage: https://www.fifatrainingcentre.com/en/fifa-world-cup-2026/match-report-hub.php
- Knockout stage: https://www.fifatrainingcentre.com/en/fifa-world-cup-2026/match-report-hub-knockout-stage.php

The official tournament format permits extra time in knockout matches only; group-stage draws stand. This provides a rule-based route to resolve the 72 group-stage Unknown rows when joined to their FIFA match-specific final-score reports. The remaining 23 Unknown rows are knockout fixtures and require match-specific FIFA report evidence sufficient to establish whether extra time occurred and, if so, the score after 90 minutes. A final-score match alone is insufficient.

A comment on draft PR #164 records this discovery and the next evidence requirements. No Unknown provider result has been relabelled, no official regulation-time value has been promoted, and all World Cup observations remain held pending a complete row-level evidence artifact.

### Current execution queue

1. FIFA: build a 95-row evidence table with match-specific FIFA report URL, official regulation score, extra-time/penalty status, source retrieval timestamp and explicit unresolved state. Resolve group-stage rows from official result reports plus tournament rules; inspect knockout reports individually. Keep any ambiguous row Unknown.
2. Team ID 356: investigate historical provider team-ID provenance and request a provider-side explanation for the six repeated opponent substitutions. Do not remap globally or use the six contaminated fixtures.
3. 2. Bundesliga: recheck official DFL/DFB scheduling notices for Matchdays 19–34; verify each exact local kickoff and Europe/Berlin-to-UTC conversion only after publication.
4. UEFA: complete full-roster, ordered-pairing, kickoff and result reconciliation for UCL (starting with the ID 356 Barcelona fixtures), then UEL (144 fixtures) and UECL (108 fixtures).
5. EPL and Bundesliga: continue competition-specific discrepancy investigations with official match-level references.
6. Correction latency: collect repeat observations on separate days and measure source update/correction delays.
7. Rights and historical qualification: record exact licence, upstream lineage, automated access permissions, retention/model-use conditions and attribution before any source promotion.
8. Final readiness: issue separate per-competition decisions; do not equate discovered fixtures or partial score checks with prediction readiness.

### Production safeguards

Prediction engine, model weights, training observations, canonical mappings and production provider activation remain unchanged. OpenLigaDB research observations remain probe-only/quarantined. No missing values or kickoffs are imputed. Passing tests alone is not source qualification or permission to activate a provider.


### Continuation update — PR #173 duplicate-detail investigation and UEFA rights gate (2026-11-18)

- **PR #173 — merged:** read-only detail-endpoint probes for OpenLigaDB match IDs 87412 (UCL), 87778 (UEL), and 88290 (UECL) merged to `main` as `70ee8c6a91e4d402ddcbf306e11a5d15988d19a2`. The PR head passed Tests #655 and OpenLigaDB qualification #43. Qualification artifact `openligadb-qualification-44352487378` (artifact ID `14450015031`, SHA-256 `6d6aadcc95c233be03be75c4d6930b93727e700775d6034ce14a99ffd521591f`) was downloaded and inspected. All three individual-match requests succeeded; season/detail identity fields (provider match ID, competition, season, kickoff, ordered teams) agreed 3/3; no retrieval or identity errors. The duplicate/conflicting result rows were reproduced in the individual endpoint as well as the season response. This confirms repeatability across two endpoint projections in one observation, not the correct scores or root cause. Preserve all result rows; do not select one heuristically. PR #173's purpose and scope are recorded at https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/pull/173.
- **Post-merge status limitation:** the GitHub workflow-run lookup for merge commit `70ee8c6a91e4d402ddcbf306e11a5d15988d19a2` returned no workflow runs, and combined status returned no status entries. Do not claim a post-merge `main` CI run from that lookup. The two PR-head checks above are verified.
- **UEFA rights gate — Issue #174 opened:** UEFA's published General Terms and Conditions, section 6.2, limit content to personal access/viewing, prohibit systematic collection to create a database, prohibit automated scraping/collection, and prohibit use of UEFA content to develop/train software, models or algorithms (https://www.uefa.com/termsconditions/). The 396-fixture reference reconciliation must not scrape or bulk-copy UEFA pages absent written permission. Issue #174 tracks written permission or an independently licensed alternative, plus the complete acceptance criteria: 36-team rosters per competition, 396 ordered pairings, exact kickoff instants, regulation-time results, row-level provenance and separate UCL/UEL/UECL decisions.
- **Alternative-source screening:** open-matchday provides current-season CSV coverage and claims daily updates, but its own README identifies mixed upstream sources and its disclaimer states that upstream rights remain applicable; its terms are non-commercial only. It is not independent of OpenLigaDB and is not approved as an independent reference or automatic ingestion source. Existing M2 exclusions in SOURCE_REGISTER.md remain in force. No dataset was imported.
- **Current decision:** OpenLigaDB remains probe-only/quarantined; duplicate anomalies remain unresolved; no source promotion, canonical remapping, training, prediction, or model-weight change. Full UEFA reconciliation is rights-blocked pending permission or an eligible independent reference.

- **Additional UEFA reference candidate — Road to Football (DISCOVERED / HELD):** public pages advertise all 396 2026/27 UCL/UEL/UECL league-phase fixtures and show ordered pairings, kickoffs, venues and scores. The reviewed methodology links completed scores to UEFA and says official tables are transcribed, but no explicit data-reuse licence, automated-access permission, durable storage grant, or independent upstream lineage was established. Do not scrape, download its JSON snapshot, or ingest its data. Seek written permission and upstream rights evidence; otherwise it is not an eligible reference. Issue #174 records this hold.

### Continuation update — 2026-11-20: source controls, live probes and OpenFootAPI terms

- **PR #210 — merged** as 9c61e04f1d103b60e71075e253d26ae6162d7953. Qualification reports and the actual CLI now emit provider_requests_attempted, matching transport invocation counts. A regression test covers the CLI output. OpenPlay and WorldCup26 diagnostic probes can return an explicit incomplete report without masking the other source jobs.
- **PR #211 — merged** as 8ee32a94751a8a7f2e61e6d5e01403b58d71b710. The main Tests workflow now treats OpenPlay and WorldCup26 incomplete qualification as non-blocking diagnostic outcomes, while retaining their failed-response evidence and warnings.
- **PR #212 — merged** as 04fde2d89191dceae37ff426781c97a7500de992. P1 source evidence references were reviewed for all eight configured candidates. The matrix now accurately labels formal JSON Schema validation and duplicate-key rejection as PARTIAL rather than complete; no live provider requests or source promotions were made.- **Post-merge main verification:** Actions run 44734680471 completed successfully. The test job reported 200 passing tests and Ruff reported All checks passed; OpenFootball smoke passed; StatsBomb and open-matchday bounded probes passed; openplay and WorldCup26 were recorded as incomplete. WorldCup26 log: requests_attempted=2, provider_requests_attempted=2, QUALIFICATION_INCOMPLETE, and no data was promoted.
- **11footy OFF-path observation:** Actions run 44734135636 on PR #210 completed the forced-OFF path. The log recorded 11footy qualification mode: OFF and provider_requests_sent=0; release download, metadata, signature verification and evidence upload were skipped. This is an observed OFF test, not an ON retrieval or rights approval.
- **OpenFootAPI official terms review:** docs, terms, pricing and coverage were reviewed on 2026-11-20 and recorded in Issue #190. The provider advertises a free Starter tier (5,000 requests/month, 60 requests/minute, no credit card) for fixtures/results/standings/search/health. Its terms permit internal research/model training/evaluation only for data lawfully received and require the account holder to be at least 18. The public demo key is limited and explicitly not intended for integration. No account/key was created and no paid tier is proposed. Upstream restrictions remain independently binding; Football-Data.co.uk-derived rows remain excluded absent permission, and Developer-tier xG/lineups/live events/odds are paid and out of scope.
- **Current source decisions:** StatsBomb and open-matchday have successful bounded samples but no production approval; openplay remains HTTP 404; WorldCup26 remains HTTP 500/HOLD; 11footy remains held for signer/upstream rights; OpenLigaDB remains quarantined; OpenFootAPI remains qualification-only pending actual Starter-key response and per-row provenance checks.
- **No data promotion:** PRs #210 and #211 changed diagnostics, documentation and workflow handling only. No candidate source was activated for production, no canonical records were added, and no model-training or prediction eligibility changed.


### Continuation update — PR #214 formal matrix validation (2026-11-20)
- **PR #214 — merged** as 4b88187c9e6d77d2820c324248e421cbcb03f82a. Added Draft 2020-12 JSON Schemas for both the source capability matrix and runtime source controls, plus jsonschema as a development dependency.
- The capability-matrix tests now use strict JSON loading with duplicate-key rejection, validate both schema documents, validate the matrix and source-control configuration, and retain the existing source-set/control-state reconciliation assertions.
- Main Actions run 44736176336 completed successfully: 203 tests passed, Ruff reported All checks passed, OpenFootball smoke passed, and all candidate diagnostic jobs completed. This verifies schema/duplicate-key controls; it does not approve any source for ingestion or model use.
- P1 matrix validation is now implemented and verified. Source qualification remains incomplete; formal structure validation does not establish data rights, lineage, freshness or model-use eligibility.



### Continuation update — OpenLigaDB moved into general collection (PR #223 merged; 2026-11-20)

- OpenLigaDB's runtime operation is now `collection`, not `quarantine_collection`. The independent source switch and global master switch remain in place, so OFF still prevents provider requests.
- The daily collection workflow now gates the OpenLigaDB collector on `collection` plus the existing reconciliation operation needed by its current audit step. The adapter writes provider-native observations to the project's CSV store and no longer labels the collection itself as quarantine-only.
- The current-season scope remains 2026/27. This expands collection access; it does not claim that the provider supplies detailed event/player statistics or that every competition's records are accurate or complete.
- PR #223 merged as `16e619c24dafc8a06e77c84e2bdb50ccd4d380f1`. Its PR checks passed 233 tests and Ruff; post-merge main run `44764054127` also passed. No live provider collection was triggered by the PR.


### Continuation update — OpenLigaDB shared collection dataset (PR #224 merged; 2026-11-20)

- OpenLigaDB match fields are now flattened into the shared `source_observations.csv` dataset under `fixtures` and `results`, alongside observations from other sources. Fixture fields include competition/season, kickoff, status and both teams; each provider result type is retained as its own result observation.
- The existing `provider_match_observations.csv` output remains as a compatibility export for existing audits. Collection no longer depends on consumers reading only that provider-specific file.
- A deterministic observation key updates the current value for a given source, match and field; different result types remain separate rows. Tests cover shared persistence and repeat-run deduplication.
- This is a storage integration change only. The source adapter still does not provide possession, shots, xG, lineups or player statistics. PR validation is pending.


### Follow-up — OpenLigaDB CLI operation gate (PR #225 merged; 2026-11-20)

- PR #225 merged as `b51e0efa2988bea2b1e09e78116fde76edc6a175`. It aligns the `collect-openligadb` CLI with the general `collection` operation and keeps the separate Football.TXT command on `quarantine_collection`.
- The PR test suite and Ruff passed after correcting a test that protects the Football.TXT-specific operation. This closes the remaining CLI mismatch from PR #223.


## Shared observation ledger expansion — PR #227 merged

PR #227 merged to `main` as `1332e015c5f2ff8d06accf4cb4f5527134117bb7`. OpenFootball's source-provided competition, season, team, fixture and result fields are now flattened into the shared `source_observations.csv` ledger, alongside OpenLigaDB's shared observations. Each observation retains source ID, source URL, retrieval timestamp and parser version. Deterministic observation IDs and upsert-by-ID make repeat collection idempotent for the same source/entity/field.

The collector now reports the shared observation row count. Derived standings and team-performance calculations are deliberately not misrepresented as provider observations. PR check run [44766567719](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44766567719) passed the tests and Ruff. The live-source jobs were skipped on the PR workflow; no live collection or new data totals are claimed from this code change.

Remaining priority: generate a current-season provider × competition × dataset coverage report from actual collected rows, distinguishing present, missing, stale, held and verified evidence. The existing OpenFootball smoke snapshot (2,916 fixtures / 441 results across eight competitions) remains the last documented live data count until a later main-branch collection artifact is inspected.


## Shared ledger and current-season coverage follow-up — PRs #228–#229 merged

- PR #228 merged as `72510882d19772bcf8d6961a9efd9c6122b65af2`; it reconciled this tracker and the current-season audit after OpenFootball shared-observation integration.
- PR #229 merged as `9b8c5d2191136019b7a14123481061fe2c893bf5`. It adds `openfooty coverage-report`, a JSON matrix for current-season competition × dataset coverage and provider × competition × dataset inventory. It reads normalized datasets, shared observations and OpenLigaDB's compatibility export while avoiding double-counting the same source/entity represented in both shared and provider-native files.
- Coverage states distinguish `MISSING`, `STALE`, `HELD`, `VERIFIED`, `PRESENT_UNVERIFIED` and `FRESHNESS_UNKNOWN`. `MISSING` means no matching row exists in the local snapshot; it does not assert that a provider offers the dataset. `VERIFIED` is never inferred from row presence or HTTP success.
- The daily/manual collection workflow now generates `data/processed/current_season_coverage.json`; the existing CSV artifact upload includes the report. PR run [44769758449](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44769758449) passed tests and Ruff. Live-source jobs were skipped on the PR workflow.
- The first actual report output is pending the next scheduled or manually triggered collection run. The last documented live OpenFootball counts remain the 2,916 fixtures and 441 results from run 44742796446 until a new artifact is inspected.
- Next priority: run and inspect a real main-branch collection, then use the report to target the largest current-season data gaps, especially detailed match statistics and player datasets. Do not mark a category present/verified without actual rows and evidence.


## Live coverage report and OpenLigaDB data expansion — PRs #231–#232 merged

- PR #231 merged as `170ddbd5873a722f3afb7cf414ecbbd71a1fef91`. It fixed the coverage CLI's JSON newline serialization and added a regression test that parses the output with `json.loads`.
- Main-branch live OpenFootball smoke run [44770645420](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44770645420) passed and uploaded a valid JSON coverage report in artifact [14648325024](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44770645420/artifacts/14648325024).
- PR #232 merged as `07b90e8cd7b24ec3530308de29d32a7db97c8c77`. It expands OpenLigaDB collection to season teams, league and group standings, goal-getter lists, matchday catalogues, result-type catalogues, per-match goal events and complete raw match payloads. All are written to the shared `source_observations.csv` ledger. Supplemental endpoint failures are recorded per competition/dataset; calls are made only when the existing matchday change marker changes.
- Main-branch smoke run [44771359020](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44771359020) passed tests, Ruff, live OpenFootball collection, coverage generation and artifact upload. Valid report artifact: [14648185931](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44771359020/artifacts/14648185931).
- Latest OpenFootball-only current-season snapshot: 8 competitions, 2,916 fixtures, 441 results, 156 teams, 156 derived standings rows, 156 derived team-performance rows, 27,427 current-season shared observations. Coverage matrix: 128 cells; 40 present, 88 missing, 0 verified, 0 held, 0 stale. All present cells remain unverified.
- The 156 team-performance rows are derived from scores/results, not detailed match statistics. This smoke job did not run OpenLigaDB, so PR #232's supplemental OpenLigaDB datasets are implemented but not yet live-verified. The scheduled daily collection must be inspected before those categories are marked present.
- Next priority: verify the next scheduled full collection and its OpenLigaDB supplemental outputs; then qualify a free current-season source for detailed match statistics, lineups and player statistics. Do not use a source merely because its endpoint exists; confirm actual 2026/27 rows and completeness first.


## OpenLigaDB supplemental-state migration and scheduled-run findings — PR #235 merged

- PR #235 merged as `cca86e623487a86beca95c256633c3cd82934685`; PR-head run [44780165671](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44780165671) passed tests and Ruff.
- The fix versions supplemental OpenLigaDB collection independently of matchday change markers. Legacy cache files created before PR #232 now trigger a one-time supplemental backfill even if matchday data has not changed. A competition is marked migrated only after all supplemental endpoints return the expected response shape; failures remain retryable.
- Scheduled run [44762481174](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44762481174) completed successfully on the pre-#223/#232 main revision and uploaded artifact [14640844257](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44762481174/artifacts/14640844257). It collected 1,112 OpenLigaDB match rows across six competitions (bl1, bl2, ucl, uel2026, uecl2026 and wm26); the cached PL shortcut was unchanged and La Liga/Serie A/Ligue 1/Eredivisie/Primeira Liga were absent from that season catalogue response. The old run did not include the new supplemental datasets.
- The same artifact contains 1,066 roster-audit rows across PL, La Liga and Bundesliga; all 1,066 corresponding fixtures were marked HELD, with 464 out-of-roster team appearances. This is a quality finding, not deletion: provider-native observations remain retained. Cross-source audit compared 120 completed scores: 119 agreements and one PL conflict; this is not proof that the agreeing scores are correct.
- OpenFootball's latest live audit in that artifact reported latest completed result date 2026-09-20 (61 days old at retrieval) in all eight competitions, with 447 past-dated fixtures lacking result rows. The 2,916 fixture rows are present but result freshness is inadequate; do not describe them as fully current.
- PR #235 specifically fixes the missed supplemental backfill risk. The next scheduled full run after #235 must be inspected to establish whether OpenLigaDB teams, tables, scorers, matchdays, result types, goals and match-detail observations are actually collected.
- Added SportsAPI Pro as a tenth source candidate after reviewing its official documentation and terms. It advertises a free 100-request/day plan (no card), with 2026/27 Premier League season evidence and detailed match/player statistics. It remains qualification-only pending a user-owned API key and independent live verification; no account or key was created and no paid plan is allowed.


## Post-PR #236 live qualification refresh — main run 44780602638

- PR #236 merged as f827355d8daab426f98cd8896df654301beaed50. The main-branch run [44780602638](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44780602638) completed successfully: tests and Ruff passed, OpenFootball live collection and coverage report passed, and all four candidate qualification jobs completed. Football.TXT smoke was skipped.
- OpenFootball artifact [14651162628](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44780602638/artifacts/14651162628): 8 competitions, 2,916 fixtures, 441 results, 156 teams, 156 derived standings and 156 derived team-performance rows. All eight competitions' latest completed result date remained 2026-09-20 (61 days old); 447 past-dated fixtures have no result rows. Coverage: 128 cells, 40 present, 88 missing, 0 verified. Shared observations: 27,427, all from OpenFootball in this artifact; no OpenLigaDB rows were included in this smoke run.
- StatsBomb [artifact 14650986751](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44780602638/artifacts/14650986751): 1 successful catalogue request, 80 competition-season rows, still zero 2026/27 catalogue rows.
- Open-matchday [artifact 14651472366](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44780602638/artifacts/14651472366): two successful bounded requests; current 2026/27 EPL sample contains 280 fixtures. It remains an aggregator with unresolved per-row upstream lineage and rights.
- openplay [artifact 14652246647](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44780602638/artifacts/14652246647): two HTTP 404 responses; qualification incomplete.
- WorldCup26 [artifact 14652096858](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44780602638/artifacts/14652096858): fixtures and standings both HTTP 500; qualification incomplete.
- OpenLigaDB's last scheduled full collection remains run [44762481174](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44762481174), which predates PR #232 and #235. Its 1,112 match rows and roster holds are recorded above; the new supplemental backfill has not yet been live-verified.
- Next priorities: inspect the next scheduled full collection for OpenLigaDB supplemental rows; address OpenFootball result staleness and the 447 missing past results; obtain a user-owned free SportsAPI Pro key for a bounded 2026/27 detailed-statistics qualification.

### Continuation update — stratified fixture audit progress (2026-11-21)

- [Interim verification report](STRATIFIED_FIXTURE_VERIFICATION_PROGRESS_2026-11-21.md) records 13 of 548 sampled fixtures reviewed against public publisher schedules/decisions. This is a targeted evidence-development subset, not a random subsample or accuracy estimate.
- Seven sampled fixtures have pairing/date/kickoff corroboration; one has an official kickoff-time conflict; four have postponement corroboration with incomplete original/replacement time evidence; one has postponement, original kickoff and replacement schedule corroborated. All 13 source-family independence classifications remain `unknown`; technical upstream lineage has not been established.
- The 13 future-kickoff/finished-status anomalies remain mixed: official upcoming fixtures, awarded/walkover administrative results, schedule/date/identity conflicts, and unresolved cases. Raw provider values are unchanged and all flagged rows remain excluded from prediction eligibility.
- PR #264 merged as `d12a14b81daf0f16769467628bb71507c6ae3a0e`; Actions run #44817699431 passed 293 tests and Ruff. The verification ledger now separates played, awarded, walkover, postponed, cancelled, scheduled, live and abandoned adjudications from ordinary field match/mismatch outcomes.
- The next freshness snapshots are naturally scheduled for 2026-11-21 06:00 and 18:00 UTC (09:00 and 21:00 EAT). At report time they had not yet occurred; no extra provider requests were triggered.
- **Layer 9 remains IN PROGRESS.** Continue independent-source lineage review and field-level sample checks; do not calculate weighted quality metrics or confidence intervals until evidence records and design limitations permit them. Production ingestion and model use remain blocked.

### Continuation update — EPS Florina official fixture-identity finding (2026-11-21)

- The official EPS Florina 2026/27 schedule lists the relevant round's fixtures as Thyella Filota–Dafni Levaia and Aris Papagiannis–Itia Iteas, with PAS Florina B on a bye. It does not list Iteas Itias–Dafni Levaia. This is strong evidence that the provider's finished 3–0 row is a fixture-pairing/identity mismatch; the exact origin of the premature result remains unknown.
- Issue #253 now records the official federation evidence. Preserve the provider row unchanged and keep it outside prediction eligibility.
- The interim report is updated to distinguish this official pairing mismatch from the remaining unresolved/conflicting anomaly cases. Layer 9 remains IN PROGRESS; no source family has yet passed technical upstream-lineage review.

### Continuation update — reconciled sample review coverage (2026-11-21)

- A private-manifest recheck confirms 7 of the 13 future-kickoff/finished-status anomalies are within the 548-event stratified sample; the remaining 6 are outside the sample.
- The 13 broad schedule/publisher checks are distinct from those 7 anomaly-specific investigations. Therefore 20 distinct sampled rows have received some targeted public-source review, but only 13 are in the broad schedule-check pilot and the 7 anomaly investigations focus on the temporal-status field. These are not uniform six-field verification records or an accuracy estimate.

### Continuation update — EPS Dodecanese administrative award confirmed (2026-11-21)

- The official EPS Dodecanese 2026/27 Group 2 results matrix lists A.S. Apollon Volados–PAS Asklipiou Rodou as 3–0 `α.α.` (administrative award/forfeit). This explains the provider's premature finished result as an administrative outcome, not a match played at the future kickoff timestamp. The exact provider kickoff remains unverified.
- The interim report now classifies this alongside the Chios walkover and Arkadi awarded result, and no longer describes Apollonas–Asklipiou as supported only by conflicting aggregator pages. Keep the original provider row unchanged; the status-adjudication ledger supports `awarded`.
- Layer 9 remains IN PROGRESS. No source permissions, provider values, canonical records or model-use gates changed.

### Continuation update — 38-record six-field verification and lineage status (2026-11-21)

- The latest private offline artifact is [run #44838170501](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44838170501), artifact ID `14679188589`. It was rebuilt from the frozen source snapshot and public evidence packet; no provider/API requests were made.
- The 548-row sample now has **38 structured evidence records**: seven sampled temporal anomalies and 31 broad schedule/publisher checks. This is targeted evidence development, not a random subsample or accuracy estimate.
- Field-level summary: **225/3,288 outcomes populated; 3,063 remain `not_checked`; 510 fixtures have no structured evidence.** Home: 18 match / 18 alias-only / 2 mismatch; away: 24 / 13 / 1; competition: 15 match / 22 alias-only / 1 uncertain; country: 35 match / 513 not checked; kickoff: 21 match / 7 mismatch / 9 uncertain / 1 not found; status: 33 match / 2 mismatch / 2 uncertain / 1 not found.
- Status adjudication is separate from field outcomes: 27 classified (17 scheduled, 6 postponed, 3 awarded, 1 walkover); 521 remain unclassified.
- The packet contains **46 publisher/source families, with zero technically verified independent families**. Website, platform, match-stat and broadcast credits were not misclassified as fixture-feed lineage. All technical upstream lineage remains `unknown`. The lineage register now maps all 46 packet family IDs (46/46, no missing or extra rows), and CI enforces this mapping with a regression test; this is documentation completeness, not an independence upgrade.
- New official-source checks include: Swiss FA's correction of FC Basel 1893 U-21–FC Paradiso from 21 to 22 November; the AFA women's schedule for Gimnasia–Independiente (old schedule, exact division/kickoff uncertain); FSS's current OFK Vršac fixture against GFK Dubočica rather than the provider's Dinamo Jug pairing; and two FAF club views confirming FC Ordino–Penya Encarnada on 21 November at 20:00 local.
- The design still reports `NOT_ESTIMABLE_FROM_CURRENT_DESIGN` for a confidence interval. No weighted accuracy rate should be calculated from this targeted subset.
- **Next:** inspect the natural SportsAPI Pro freshness capture at 06:00 UTC (09:00 EAT) and its artifact, then the 18:00 UTC (21:00 EAT) capture. Do not manually dispatch the freshness workflow. Continue official adjudication of the four unresolved temporal-anomaly cases; do not promote source families or change provider/canonical/prediction eligibility without evidence.



### Continuation update — 44-record offline rebuild (2026-11-21)

- Offline workflow [#44845708911](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44845708911) completed successfully on `main` using qualification artifact `44799888244` and deterministic seed `20261120`. No provider/API requests were made. Private artifact: `sportsapipro-stratified-fixture-sample-44845708911` (artifact ID `14682298850`, SHA-256 `9322c339a11f3047b659d7bc02dd7485371601474c43aed42e81a8e33100d25a`).
- The frozen 2026-11-21 UTC frame contains 6,149 events across 1,340 competitions and 139 countries; the sample contains 548 events, one per non-empty country × provider-prominence-decile × status stratum. The snapshot was captured at `2026-11-20T19:15:07.068670Z`. Six sampled events have unmapped country codes and remain in `UNMAPPED`; no country was inferred. The provider-prominence decile is a popularity proxy, not a sporting tier.
- The refreshed packet contains **44 structured evidence records** and **261/3,288 populated field outcomes**; 504 sampled fixtures have no structured evidence and 3,027 field outcomes remain `not_checked`. Raw field outcomes: home 22 match / 20 alias-only / 2 mismatch; away 27 / 16 / 1; competition 15 match / 28 alias-only / 1 uncertain; country 41 match / 507 not checked; kickoff 26 match / 8 mismatch / 9 uncertain / 1 not found; status 38 match / 2 mismatch / 3 uncertain / 1 not found.
- Separate administrative status adjudications now classify **32** fixtures (22 scheduled, 6 postponed, 3 awarded, 1 walkover); 516 remain unclassified. Administrative awards and walkovers do not establish that play occurred at the recorded kickoff.
- The packet records **54 source families and zero technically verified independent families**. All lineage remains unknown; a publisher/association website is not automatically an independent fixture-feed source. The design has 548 singleton strata, so the current workflow reports the confidence interval as `NOT_ESTIMABLE_FROM_CURRENT_DESIGN`. No global accuracy claim or model-use authorization follows from this targeted evidence packet.
- The offline rebuild does not alter provider data, canonical ingestion, source allowlists, model weights or training inputs. **Layer 9 remains IN PROGRESS** pending technically independent lineage evidence and further field-level checks.
- The next SportsAPI Pro freshness captures remain naturally scheduled for 2026-11-21 06:00 and 18:00 UTC (09:00 and 21:00 EAT). Do not manually dispatch them.


### Continuation update — 45-record verification rebuild (2026-11-21, 03:45 EAT)

- Offline workflow [#44846122913](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44846122913) completed successfully. The job's six-field template, public-evidence join, field summary and private artifact-upload steps all passed. Artifact: `sportsapipro-stratified-fixture-sample-44846122913` (ID `14683112766`, SHA-256 `e525e5b0c78bcdef734fab5d11c8ecadcbc43add504665e3ac70dca0fafafc5d`). This was an offline rebuild from the frozen qualification artifact and public evidence packet; zero provider/API requests were made.
- The private artifact contains 548 manifest rows and 548 six-field verification records; 45 records have structured public-source evidence. **267/3,288 field outcomes are populated; 3,021 remain `not_checked`; 503 fixtures have no structured evidence.**
- Field outcomes: home 23 exact matches / 20 alias-only / 2 mismatches; away 28 / 16 / 1; competition 15 matches / 28 alias-only / 1 mismatch / 1 uncertain; country 42 matches / 506 not checked; UTC kickoff 27 matches / 8 mismatches / 9 uncertain / 1 not found; status 39 matches / 2 mismatches / 3 uncertain / 1 not found.
- Separate status adjudications classify **33 fixtures** (23 scheduled, 6 postponed, 3 awarded, 1 walkover); 515 remain unclassified. The seven added official-publisher checks include Nairobi United–Tusker FC (confirmed kickoff mismatch; status uncertain), SC Bastia–FC Villefranche (pairing/kickoff/status corroborated), Northampton Town–Rochdale, Asteras Aktor U19–Aris U19, Carshalton Athletic–Aveley FC, Wells City–Sidmouth Town, and Bayern U17–Ingolstadt U17 (competition-group mismatch).
- The packet now identifies **55 publisher/source families and zero technically verified independent families**. The lineage register maps all 55/55 IDs, but this is register completeness only; every technical upstream-independence classification remains unverified. The current one-event-per-stratum design still reports `NOT_ESTIMABLE_FROM_CURRENT_DESIGN`; no accuracy rate or confidence interval is claimed.
- [PR #327](https://github.com/CyGhJa002/OpenFooty-Data-Engine/pull/327) merged as `a0c3bf5f7d175179bc3d7833fb4a36ae4487bfad` after its Tests workflow [#44846188999](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44846188999) passed. It records the preceding 44-record checkpoint; this 45-record update reconciles the tracker with the later interim report and artifact.
- No provider configuration, source allowlists, canonical ingestion, production data, model weights or training inputs changed. SportsAPI Pro remains qualification-only; **Layer 9 remains IN PROGRESS**. The 06:00 UTC / 09:00 EAT freshness capture is still upcoming; inspect the natural scheduled run after it occurs and do not manually dispatch it.


### Evidence-packet reconciliation — 46 public cases vs 45 private artifact (2026-11-21)

- The current public interim report contains **46** structured public-evidence cases, but the latest successfully rebuilt private artifact [workflow #44846122913](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44846122913) still contains **45** structured evidence records. Its field totals and status-adjudication totals must be labelled as 45-case artifact figures, not 46-case figures.
- The 46th public case is **Viktoria Mitte U17–SC Borsigwalde U17**. FUSSBALL.DE lists 21 November 2026 at 11:15 CET in the Verbandsliga, but explicitly warns that its displayed fixtures are provisional and have not yet been approved by the league administrator. Preserve this as provisional/uncertain; do not count it as a confirmed scheduled fixture or include it in the private artifact totals until a new offline artifact is successfully built. Sources: [Viktoria Mitte U17 FUSSBALL.DE page](https://www.fussball.de/mannschaft/viktoria-mitte-u17-viktoria-mitte-berlin/-/saison/2627/team-id/019BNC67HG000000VV0AG811VULDG4DT) and [SC Borsigwalde FUSSBALL.DE page](https://www.fussball.de/mannschaft/sc-borsigwalde-sc-borsigwalde-berlin/-/saison/2627/team-id/011MI9VJH0000000VTVG0001VTR8C1K7).
- The 45-case artifact remains 267/3,288 populated field outcomes, 3,021 `not_checked`, 503 fixtures without structured evidence, and 33 status adjudications. Do not silently revise these counts to include the public-only 46th case.
- The natural SportsAPI Pro freshness workflow is defined in `.github/workflows/sportsapipro-freshness.yml` with cron `0 6,18 * * *` UTC. It enforces the global/source qualification switches, samples at most six requests per run, compares with the previous successful snapshot when available, and uploads a run-specific artifact. Do not manually dispatch this provider workflow to simulate a scheduled capture.


### Continuation update — 46-record private verification rebuild (2026-11-21, 03:51 EAT)

- Offline workflow [#44846575643](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44846575643) completed successfully on `main`; all sample, six-field template, public-observation join, field-summary and artifact-upload steps passed. No provider/API requests were attempted.
- Artifact: `sportsapipro-stratified-fixture-sample-44846575643`, ID `14683575600`, SHA-256 `54c44b9488a0313053353311f93e2948c3fb0f89cc49400f9f0a1526b2ed75f7`. The downloaded ZIP was independently hashed and matched GitHub's artifact digest.
- The artifact retains the frozen 548-event manifest and 6,149-event frame (frame SHA-256 `d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec`; snapshot captured `2026-11-20T19:15:07.068670Z`). It contains **46** fixtures with structured evidence, up from 45; **273/3,288** field outcomes are populated and **3,015** remain `not_checked`; 502 fixtures have no structured evidence.
- The newly joined 46th record is event `17522211`, Viktoria Mitte U17–SC Borsigwalde U17. FUSSBALL.DE supports the pairing, country and competition alias, but explicitly labels the fixture provisional/not yet approved. Kickoff is minute-aligned (11:15 CET / 10:15 UTC) but remains uncertain; status remains uncertain. It is included as a structured evidence record, not as a confirmed scheduled fixture.
- Field outcomes: home 24 match / 20 alias-only / 2 mismatch; away 29 / 16 / 1; competition 15 match / 29 alias-only / 1 mismatch / 1 uncertain; country 43 match / 505 not checked; kickoff 27 match / 8 mismatch / 10 uncertain / 1 not found; status 39 match / 2 mismatch / 4 uncertain / 1 not found.
- Separate administrative status adjudications remain **33** (23 scheduled, 6 postponed, 3 awarded, 1 walkover); 515 remain unclassified. The one-event-per-stratum design still reports `NOT_ESTIMABLE_FROM_CURRENT_DESIGN`. The packet identifies 55 source families and **zero technically verified independent families**. Weighted descriptive fields in the generated summary are not a global accuracy estimate and must not be promoted to one.
- This 46-record private artifact supersedes the earlier 45-record artifact for the current checkpoint; the 45-record artifact remains retained as historical evidence. Canonical ingestion remains false, model use remains unauthorized, and prediction_ready remains false. Layer 9 remains IN PROGRESS.


### Continuation update — DFBnet upstream and rights disclosure (2026-11-21)

- Official DFB disclosures confirm that DFB GmbH & Co. KG operates DFBnet and FUSSBALL.DE, and that FUSSBALL.DE amateur-football fixture/result data comes from the DFBnet database. The sampled Viktoria Mitte U17–SC Borsigwalde U17 listing is therefore DFBnet-backed.
- This resolves the technical upstream for the FUSSBALL.DE amateur-data presentation, not the upstream used by SportsAPI Pro. DFBnet and FUSSBALL.DE remain one DFB publisher family; no independent-family credit is awarded.
- DFB's terms restrict database content to private use absent permission, reserve commercial use and commercial text/data mining, and prohibit unauthorized automated scraping. The disclosure does not grant rights to ingest, redistribute or commercially use these records. Keep this evidence research-only and do not activate DFB data for production/model use.
- Sources: https://www.dfb.de/datenschutz-im-fussball · https://www.dfb.de/nutzungsbedingungen (sections 5, 7.1, 7.3–7.4) · https://www.fussball.de/newsdetail/dfbnet-in-neuem-erscheinungsbild/-/article-id/172860
- Result: one source-specific lineage path clarified; **55 publisher families, zero technically verified independent families** remains the packet-level status.

### Continuation update — FA Full-Time platform lineage and feed-access finding (2026-11-21)

- The FA confirms that league/club administrators use Full-Time League Administration to create leagues and fixtures and submit results. Full-Time supports fixture generation, rescheduling and spreadsheet uploads, so the platform's role is established but the event-specific upstream for Wells City–Sidmouth Town is not.
- The FA states public Full-Time feed snippets were removed from public pages after unlicensed websites scraped fixtures/results across leagues; snippets are available to logged-in league/team administrators. Do not scrape or reuse bulk feeds without permission.
- FA Full-Time remains a separate official platform publisher, but no independence credit is awarded against the Western League or SportsAPI Pro without event-specific source-path evidence.
- Sources: https://www.thefa.com/about-football-association/full-time-faqs · https://grassrootstechnology.thefa.com/support/solutions/articles/48001158072-embedding-league-tables-fixtures-tables-full-time-feeds- · https://fulltime.thefa.com/home/features.html


### Continuation update — SportsAPI Pro upstream disclosure and evidence-access gate (2026-11-21)

- SportsAPI Pro's public terms describe an aggregated service using public sources, original processing and licensed third-party providers, but do not name those providers or expose event-level upstream mappings. The 55 publisher families therefore cannot yet be matched to the provider's actual source chain.
- The terms permit internal audit retention of raw responses but prohibit publishing/sharing raw responses in bulk and say customers should not identify upstream providers in product, marketing or documentation without written agreement.
- Resolution path: obtain a confidential per-event/per-competition lineage attestation and written permission to retain and, where allowed, disclose provenance metadata for the audit. Until then all 55 source families remain `unknown` for independence; zero are verified independent.
- Source: https://sportsapipro.com/terms (last updated 1 September 2026).


### Continuation update — per-stratum summary backfill completed (2026-11-21, 04:44 EAT)

- PR #340 merged as `68f7a6f0837f5f22570e0fbbe1226a39485a293d`; its Tests workflow #44851682589 passed, including tests and formatting/lint. The source-change filter kept live source probes skipped.
- PR #341 merged as `1348b0db99bf4a074757adef52a2d04817d5c842`; workflow #44851859677 passed tests/lint and the offline summary backfill. All live OpenFootball, Football.TXT and candidate-source probes were skipped.
- Private summary artifact: `fixture-verification-summary-by-stratum-44851859677`, ID `14685671628`, SHA-256 `cdc589dd11271f3c95dccd9a7683382eccde94d6fa3599a57eb7837e1e6b7519` (verified locally against GitHub's artifact digest).
- Summary includes 548/548 stratum summaries, all singleton, covering the 6,149-event frame. It records 548 fixtures, zero pending, 55 source families and zero technically verified independent families.
- Decided/raw mismatch results: home 46/2 (4.35%); away 46/1 (2.17%); competition 45/1 (2.22%); country 43/0 (0%); kickoff 35/8 (22.86%); status 41/2 (4.88%). The remaining field outcomes are not checked, uncertain or not found as detailed in the interim report.
- Weighted mismatch rates are home 0.33%, away 0.17%, competition 9.35%, country 0%, kickoff 4.25%, status 0.36%. These are conditional on decided weight only and are not global accuracy estimates.
- Per-stratum output includes frame event/competition counts, sample count, sampling fraction, exact raw denominators, raw mismatch rates, weighted totals and weighted mismatch rates. Singleton strata mean confidence intervals remain not estimable.
- No provider/API requests, production collection, source activation, canonical ingestion or model use occurred. Layer 9 remains IN PROGRESS pending evidence coverage and independent lineage verification.


### Continuation update — raw payload provenance inspection (2026-11-21)

- Inspected all 30 saved raw response files in the retained SportsAPI Pro qualification artifact. No event-level upstream source/provider identifier was present.
- The only 31 occurrences of a key named `source` were 30 `timezone.source=auto` settings and one root-level `source=live` request setting; no `provider`-named keys were present. These values are not data-lineage metadata.
- This independently confirms that the retained API payloads cannot be joined to the 55 public publisher families by upstream source identity. The provider's confidential lineage attestation remains required.


### Continuation update — frozen-frame reproduction and field-level coverage (2026-11-21)

- Retrieved the retained private SportsAPI Pro full-pagination artifact from run [#44799888244](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44799888244), artifact ID `14660807543`. The original capture contains all 27 schedule pages, 9,731 unique event IDs, and 6,149 events in the required half-open UTC day interval.
- Independently rebuilt the 6,149-event frame from the retained raw pages. Its SHA-256 exactly matches the frozen frame: `d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec`.
- Re-ran the deterministic sampler with seed `20261120`. All 548 selected event IDs and their order match the retained private manifest exactly. The original frozen sample has not been replaced or edited.
- Current private evidence coverage: 46/548 fixtures have at least one structured evidence record; 43 have all six fields checked; 3 have partial field coverage; 502 have no checked fields. Across 3,288 possible field outcomes, 273 are populated and 3,015 remain `not_checked`.
- The previous `pending_fixture_count=0` means only that every sample row has a verification-record object. It did not mean all fields were checked. PR #344 merged to main as `a9969bad5788f9a3b6fe5a9a20987d3ff94952b1`; it adds explicit field-level completeness metrics and regression coverage.
- The 548-stratum design still has one selected event per stratum, so a design-based confidence interval remains not estimable from this frozen sample. The 55 source-family IDs are mapped, but zero are technically verified independent of SportsAPI Pro.
- The reconstruction and audit were offline and made zero provider requests. The global and SportsAPI Pro switches were not changed; canonical ingestion and model use remain disabled. Layer 9 remains IN PROGRESS.


### Continuation update — 54-case evidence expansion (2026-11-21)

- Public evidence packet now contains 54 sample fixtures and 62 distinct source-family IDs; the lineage register maps all 62/62. All 62 remain `unknown` for upstream independence; zero are technically verified independent of SportsAPI Pro.
- Offline rebuild completed successfully in [workflow run #44874081316](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44874081316), private artifact ID `14695481136`, artifact digest `2365ab808cc3100ed6480cf50b7d1d97c29d630e246fd0f1fca0a627873b148d`.
- The frame remains 6,149 events and the sample remains 548 fixtures. Frame SHA-256 is unchanged: `d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec`; deterministic sample seed `20261120` and manifest hash `466868e1c84c2a2ec4a7c3fb9ae12775980450be3b5c90a4b0391fdbbc0f0400` are unchanged.
- Field coverage: 54 fixtures have at least one checked field; 51 have all six fields checked; 3 are partial; 494 have no checked fields. Of 3,288 possible field outcomes, 321 are checked and 2,967 remain `not_checked`.
- The official Pro League evidence records a one-hour kickoff discrepancy for KAS Eupen–Sporting Hasselt: 15:00 CET converts to 14:00 UTC, while the provider sample says 15:00 UTC.
- The official NFSBiH U17 schedule does not list the provider's Sloga Doboj–Sarajevo pairing in Round 14; it lists different opponents for both clubs. The two fields are recorded `not_found`, not as a proven cancellation or false fixture.
- The Marconi status remains uncertain because the captured official pages do not establish its post-kickoff state. Other new cases preserve official name variants as `alias_only` where appropriate.
- The 548 strata still have one selected event each; confidence intervals remain not estimable. No global accuracy claim is made.
- Offline rebuild made zero provider requests. SportsAPI Pro remains enabled for qualification only; no allowlist change, canonical ingestion or prediction use was made. Layer 9 remains IN PROGRESS.


### Continuation update — 65-case evidence expansion (2026-11-21)

- Public evidence packet now contains 65 sample fixtures and 71 distinct source-family IDs; the lineage register maps all 71/71. All 71 remain `unknown` for upstream independence; zero are technically verified independent of SportsAPI Pro.
- Offline rebuild completed successfully in [workflow run #44874851702](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44874851702), private artifact ID `14694914965`, artifact digest `65ce2d0f0f4d881597a9e3f6a32c998dce783d3ecf93ddfdb3b81a76cdc1419d`.
- The frame remains 6,149 events and the sample remains 548 fixtures. Frame SHA-256 is unchanged: `d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec`; deterministic sample seed `20261120` and manifest hash `466868e1c84c2a2ec4a7c3fb9ae12775980450be3b5c90a4b0391fdbbc0f0400` are unchanged.
- Field coverage: 65 fixtures have at least one checked field; 62 have all six fields checked; 3 are partial; 483 have no checked fields. Of 3,288 possible field outcomes, 387 are checked and 2,901 remain `not_checked`.
- The official Pro League evidence records a one-hour kickoff discrepancy for KAS Eupen–Sporting Hasselt: 15:00 CET converts to 14:00 UTC, while the provider sample says 15:00 UTC.
- The official NFSBiH U17 schedule does not list the provider's Sloga Doboj–Sarajevo pairing in Round 14; it lists different opponents for both clubs. The kickoff and status fields are `not_found`, not a proven cancellation or false fixture.
- The Veleçiku–Gramshi case preserves a time conflict: the FSHF PDF lists 15:00, while local reporting says the match was moved to 13:00; the provider matches the reported revision, but kickoff remains uncertain pending an updated federation notice.
- The Bermuda fixture demonstrates a UTC/local-date boundary: 21:00 AST on 20 November converts to 01:00 UTC on 21 November. The post-kickoff status remains uncertain.
- Central Argentino–Villa Cubas was scheduled for 22:15 Argentina time on 20 November (01:15 UTC on 21 November); a post-match report confirms a 2–1 result. The provider's pre-kickoff status was appropriate.
- FSHF's Partizani U17 and KFF Vllaznia PDFs contain 00:00 or ambiguous status fields; these remain uncertain, not forced into a mismatch.
- The 548 strata still have one selected event each; confidence intervals remain not estimable. No global accuracy claim is made.
- Offline rebuild made zero provider requests. SportsAPI Pro remains enabled for qualification only; no allowlist change, canonical ingestion or prediction use was made. Layer 9 remains IN PROGRESS.


### Continuation update — 68-case evidence and identity queue (2026-11-21)

- PR #352 added two official Bulgarian fixture checks and one Albanian FSHF schedule check. PR #353 corrected the exact raw Etropole home-team name and added the offline identity register and unresolved queue.
- Latest private rebuild: [workflow run #44876550515](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44876550515), artifact ID `14695649741`, SHA-256 `5dbee1a2b69d84f6f4b34bf6f28c6735ea891e2c63185c6b7a596266d6e9ee11`.
- The original frame and frozen sample are unchanged: 6,149 events; 548 fixtures; frame SHA-256 `d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec`; sample seed `20261120`; manifest SHA-256 `466868e1c84c2a2ec4a7c3fb9ae12775980450be3b5c90a4b0391fdbbc0f0400`.
- Public evidence coverage: 68 fixtures have at least one checked field; 65 have all six fields checked; 3 are partial; 480 have no checked fields. Of 3,288 possible field outcomes, 405 are checked and 2,883 remain `not_checked`.
- Source-family lineage register maps 74/74 source-family IDs. All 74 remain `unknown` for technical upstream independence; verified-independent families: 0.
- The new private identity register contains 209 evidence-backed mappings: 123 teams, 57 competitions, 17 countries and 12 fixture identities. Of these, 113 are exact evidence-supported mappings and 96 are documented alias mappings. Every promoted mapping has a canonical ID, evidence references and an original-observation hash.
- The private unresolved identity queue contains 3,137 items, all retaining original observations and hashes and none promoted to a canonical ID:
  - 972 team identities
  - 477 competition identities
  - 123 country identities
  - 536 fixture identities
  - 491 fixture-status verification items
  - 538 competition-season records awaiting explicit season metadata
  - Status breakdown: 2,496 unverified; 538 missing season metadata; 34 ambiguous; 26 alias review; 25 held uncertain; 17 held conflict; 1 missing source identifier.
- The sample does not expose an explicit `season_id` or season label. The queue records that gap instead of inferring a season. Ambiguous and conflicting mappings remain held.
- The identity build is offline-only and made zero provider requests. The 548-stratum design still has one event per stratum, so confidence intervals remain not estimable and no global accuracy claim is made.
- SportsAPI Pro remains enabled for qualification only. Full schedule pagination is capped at 30 requests per run and two daily runs are budgeted at no more than 60/100 requests. Global and provider switches remain ON; OFF still means zero requests. No canonical ingestion, training or prediction use is enabled.
- The 06:00 UTC scheduled freshness run did not appear; repository Actions settings allow scheduled workflows and no manual dispatch was made. The next scheduled checkpoint is 18:00 UTC.
- Layer 9 remains **IN PROGRESS**. The unresolved queue is now generated and actionable, but its 3,137 items and the 0/74 independent source-family result still require resolution.


### Freshness schedule reliability mitigation — proposed (21 November 2026, 09:41 EAT)

- The 06:00 UTC SportsAPI Pro scheduled run was not visible in Actions by 06:41 UTC. This is not evidence that the event was permanently dropped; GitHub documents that schedule events can be delayed or dropped during high load, especially at the start of an hour.
- PR #354 was superseded after main advanced with the 68-case evidence and identity-queue build; its first CI run also exposed a test that hard-coded the old cron minute. The corrected replacement updates that regression test to assert the off-hour schedule.
- The replacement changes the two daily captures from `0 6,18 * * *` to `17 6,18 * * *`, preserving the twice-daily cadence and full pagination cap of 30 requests per run (at most 60/100 free-tier requests per day). After merge, the next scheduled capture is expected at 18:17 UTC / 21:17 EAT.
- No manual provider dispatch, switch change, operation-allowlist expansion, production collection, canonical ingestion, training or prediction use is performed.


### Layer 9 country-evidence completion — offline rebuild pending (21 November 2026)

- Added official country evidence to the three fixtures that were previously partial only because their country field was unchecked: Chadlington–Stonesfield (England), AO Pyrgos Pyrgiou–AO Leon Afrodision (Greece), and AMS Nikopoli B–AS Makedonikos Litis B (Greece).
- Evidence uses the official Witney league match page plus The FA's County FA directory, the Hellenic Football Federation's official decisions, and the local EPS Chios / EPS Macedonia association pages.
- Added two publisher families (`the-fa`, `epo`) to the public evidence packet and lineage register. Register coverage is now 76/76; all 76 remain technical-independence unknown and contribute zero independent-source credit.
- The latest private artifact still reports 3 partial records and 74 source families because it predates these additions. The stratified audit workflow is push-to-main and will rebuild the private verification and identity artifacts after merge. Do not credit the three country checks or change summary denominators until that artifact is inspected.
- No provider requests, sample changes, source-switch changes, allowlist changes, canonical ingestion, training or prediction use were made.


### Layer 9 rebuilt checkpoint — 68/68 investigated fixtures complete (21 November 2026, 09:48 EAT)

- Post-merge offline rebuild: workflow [#44877146128](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44877146128), private artifact ID `14696910631`, SHA-256 `78825a03c609edbf651629f1a62f9c5a3f4eb4f2170fdff54abf5b3156d8eba1`.
- The three country fields added in PR #356 are now incorporated. All 68 fixtures in the public evidence packet have all six fields checked; 480 sampled fixtures have no field evidence. Total populated field outcomes: 408/3,288; not_checked: 2,880.
- Frozen frame/sample unchanged: 6,149 frame events; 548 sample fixtures; seed `20261120`; frame SHA-256 `d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec`; manifest SHA-256 `466868e1c84c2a2ec4a7c3fb9ae12775980450be3b5c90a4b0391fdbbc0f0400`.
- Source-family register: 76/76 mapped, 0 technically verified independent. Confidence intervals remain not estimable because all 548 strata are singletons.
- Identity register: 243 evidence-backed mappings (123 teams, 57 competitions, 33 countries, 30 fixtures); unresolved queue: 3,103 items (972 teams, 477 competitions, 107 countries, 518 fixtures, 491 status items, 538 missing season metadata). The offline rebuild attempted zero provider requests.
- Global and SportsAPI Pro switches remain ON; SportsAPI Pro remains qualification-only. Full schedule pagination is preserved at 30 requests per run and at most 60/day across two scheduled captures. The schedule now runs at minute 17 UTC; first natural post-change capture is pending at 18:17 UTC / 21:17 EAT. No manual freshness dispatch was made.
- The documented `GET /v2/football/match/{matchId}` detail endpoint is the next technical probe target. It may enrich same-provider metadata and reveal candidate identifiers, but it will not be counted as independent corroboration. No separate legal-review milestone is a blocker.
- Layer 9 remains IN PROGRESS because 480 fixtures lack field evidence, no independent source families are verified, and confidence intervals are not estimable. No canonical ingestion, training, prediction use or model-weight changes occurred.


### Layer 9 full-capacity match-detail probe scheduled (21 November 2026)

- Added `.github/workflows/sportsapipro-match-detail-probe.yml`, scheduled at 12:17 UTC, between the two full schedule snapshots at 06:17 and 18:17 UTC.
- Daily request budget is now explicit: 30 full-pagination schedule requests + 40 match-detail requests + 30 full-pagination schedule requests = 100/100 free-tier requests/day. No paid tier is used.
- The probe downloads the latest private Layer 9 sample artifact and the previous probe-state artifact, then selects up to 40 previously unprobed sample fixtures. It retains raw match-detail responses, response hashes, season/team/competition identifiers, and any keys resembling source/provider/origin/feed/upstream metadata.
- Match-detail data are from SportsAPI Pro itself: they are useful for same-provider consistency and identity/season enrichment, but never count as independent corroboration. `customId` and `detailId` remain opaque candidate identifiers until cross-walk evidence proves their meaning.
- The script rechecks `global` + `sportsapipro` + `qualification` before every provider request; OFF or disallowed operation yields zero requests. Provider-wide auth/rate-limit failures stop the run early.
- The manual full-qualification workflow is now default-off for SportsAPI Pro unless an explicit quota override is supplied, preventing accidental use beyond the scheduled 100/day budget. Other candidate sources are unaffected.
- The first natural probe is scheduled for 12:17 UTC / 15:17 EAT after merge. It will not change canonical ingestion, training, prediction use or model weights.


### Continuation update — indexed Layer 9 cross-check and provider no-contact hold (2026-11-22)

- PR #433 added the offline indexed cross-source candidate engine, its tests, documentation and private-artifact workflow step. PR #434 refined comparison semantics: club/competition name variants are review candidates, narrative statuses are not forced into conflicts, and kickoff times are compared only when a timezone is explicit.
- A local offline replay against the retained 1,001-event verification artifact found 92 eligible same-event/rescheduled-event observations, 217 ineligible or unassessed observations, and nine source-family pairs requiring lineage review. The initial replay's apparent name/status conflicts were reduced to review variants or not-comparable values by PR #434.
- PR #435 adds field-level upstream lineage. For FC Nantes–Grenoble rescheduling, both club notices attribute the change to the LFP and the LFP's official notice confirms it. The affected kickoff/status evidence is now grouped under the documented shared upstream family `lfp-official`, without changing the clubs' publisher IDs or unrelated team/competition/venue evidence. This removes one false independent-source candidate; the remaining eight pairs still require lineage review. Verified independent pairs remain 0.
- The cross-check report is a triage aid, not identity adjudication. It performs zero automatic identity promotions, leaves ambiguous/conflicting records held, and keeps canonical ingestion and prediction readiness false.
- Per the user's explicit instruction, SportsAPI Pro is now disabled in `config/source_controls.json` and the capability matrix, with no allowed operations. Its scheduled freshness and match-detail workflows are converted to manual-only and remain gated OFF. Source-switch-only edits no longer trigger live provider smoke tests. Existing retained artifacts remain available for offline audit; no new provider requests or external contact are permitted without specific explicit user permission.
- The latest field-level lineage and no-contact changes are in PR #435 and remain subject to required CI. The offline artifact rebuild is expected after merge; do not manually dispatch provider workflows.
- Layer 9 remains **IN PROGRESS**. The new algorithm accelerates evidence review but does not yet prove independent source families or complete all required identity and field-verification work.


- Workflow safeguard finding during PR #435: an existing pull-request trigger caused one unintended Voetbal in België quarantine collection before the trigger was removed. The run captured 8 fixtures (raw SHA-256 `d4fa9b92763420c2c646d661cf1f05f38d1a5014e1b15a288480d1a0ab70dffe`, artifact ID `14765055503`). It did not promote data: canonical ingestion, training and prediction remain false. PR #435 removes the pull-request trigger; the existing hourly scheduled and manual quarantine collection remain separate. No SportsAPI Pro request was made by this run.

- A second pre-existing pull-request trigger also started one OpenLigaDB quarantine collection attempt (run 45048847678). Its first API read timed out after 25 seconds; the workflow failed before producing a quarantine artifact. No fixture was promoted. PR #435 removes the pull-request trigger from this collector as well; the existing hourly and manual schedules remain. Do not rerun this failed collection merely to clear the check.


### Layer 9 final acceptance — complete (22 November 2026)

- PR #436 merged as `a90273644a07bf4a9981cbf6fa5aff7286fa276a`; it adds the reproducible acceptance validator, tests, private workflow step and public completion report.
- Required Tests workflow #45049547535 passed. The source-related live probe job was skipped.
- The offline acceptance replay passed 10/10 checks: 185 verified mappings have evidence and hashes; 57 ambiguous mappings remain held; all 5,322 unresolved queue items have no canonical links and retain original hashes; six-field verification records exist; and eight cross-source lineage pairs are held, not promoted.
- Layer 9 completion is defined by the PDF: hold ambiguity, evidence verified mappings, preserve original observations. An empty unresolved queue and a non-zero independent-family count are not acceptance requirements. Unknown source lineage remains an explicit data-quality backlog and is never promoted.
- The post-merge private audit workflow is configured to rebuild the detailed JSON/Markdown acceptance artifact from previously retained data only. Its run is not independently inspectable through the current GitHub connector; the offline replay is the verified evidence for this checkpoint.
- **Layer 9: COMPLETE.** Canonical ingestion, training, prediction readiness and model use remain false. Layer 10 and other project work are not included in this completion.


## Revised guideline source register and activity gates — implementation

The source registry now contains the complete field set from section 6 for all 12 configured sources. Unknown reviewer, exact retrieval timestamp, raw payload location or payload hash values remain null where the existing evidence does not establish them. The registry preserves existing statuses and source switches.

A central status-to-operation gate now supplements the global switch, per-source switch and exact operation allowlist. `HELD` and `REJECTED` block all operations; `TECHNICAL_TEST_ONLY` permits qualification only; `QUARANTINE_ONLY` permits only qualification and the explicit `quarantine_collection` operation; and collection/downstream statuses are further restricted by each source's operation allowlist. Downstream activities require `DOWNSTREAM_USE_APPROVED` and their own explicit allowlist entry.

OpenLigaDB and Voetbal in België collection entry points now request `quarantine_collection`, preserving their raw/quarantine-only storage boundaries. The shared website extractor's OpenLigaDB policy uses the same operation. No source was promoted, no global/per-source switch was enabled, and no prediction/training permission was added.


## OpenFootball collection / promotion separation — COMPLETE (23 November 2026)

- PR [#477](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/477) merged to main as `ca604677c93b85a493286f36098586bbfb0ed57e`.
- OpenFootball retrieval now retains exact checked-out payload bytes in a source-specific quarantine directory, with SHA-256-addressed raw evidence and a separate normalized-observation envelope.
- Each envelope records both the adapter's provider source ID (`openfootball_football_json`) and exact registry ID (`openfootball`). The bridge is an explicit mapping; unknown identifiers fail closed.
- `collect-openfootball` stages only; it no longer writes competitions, seasons, teams, fixtures, results, standings or team-performance rows to canonical CSVs. Explicit `canonical_ingestion=false` and `prediction_use_authorized=false` markers are retained.
- The separate `promote-staged-openfootball` path verifies raw evidence hashes and paths, checks record/envelope provenance consistency, preflights the whole batch through the shared `canonical_ingestion` activity gate, and refuses conflicting natural keys rather than silently overwriting them.
- PR validation run [#45145452770](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45145452770) passed **581 tests** and Ruff. Live-source jobs were skipped on the PR validation path.
- OpenFootball's source status and permissions are unchanged: collection only, with no canonical-ingestion permission. Promotion remains blocked under the current registry with zero canonical writes. No provider collection workflow was manually dispatched and no records were promoted.
- The CSV backend still writes datasets individually; cross-dataset transactional atomicity remains a prerequisite before broad production promotion.


## Recoverable canonical promotion transactions — implementation in review

- Added a multi-dataset CSV transaction API that prepares every replacement file and backup before replacing any canonical dataset.
- A durable transaction manifest distinguishes prepared and committed transactions. If the process is interrupted before commit, the next store initialization/read restores prior files and removes newly created partial outputs.
- Canonical promotion now builds all replacement snapshots after whole-batch authorization and conflict checks, then submits them through one transaction rather than sequential per-dataset upserts.
- Tests cover successful multi-dataset commits, rollback after a replacement error, recovery after simulated process termination, and authorized promotion through the transaction API.
- Important boundary: filesystem renames cannot provide simultaneous visibility of multiple CSV files to concurrent readers. This is recoverable transaction safety, not full database isolation. No production promotion or source-permission change is part of this milestone.


## Recoverable canonical promotion transactions — COMPLETE (23 November 2026)

- PR [#479](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/479) merged as `d91266fd0d261b7cb8e0b42c5fddc732cfc2b506`.
- CI run [#45146969133](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45146969133) passed **585 tests** and Ruff.
- Canonical promotion now stages all replacement CSV files and backups, writes a transaction manifest, replaces the datasets, and records commit only after all replacements complete.
- Interrupted prepared transactions are rolled back when the store is next initialized or read. Failure-injection tests cover rollback on replacement error and simulated process termination/restart.
- Authorized promotion uses the single multi-dataset transaction API after whole-batch rights and conflict checks.
- This provides recoverable commit/rollback, not simultaneous multi-file visibility to concurrent readers. A transactional database remains preferable for concurrent production access.
- No source permission changes, live provider collection, or record promotion occurred.


## Layer 4 continuation checkpoint — 23 November 2026

Layer 4 remains **IN PROGRESS**. The following evidence and safeguards were added on `main`:

- [PR #541](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/541) — OpenFootAPI qualification is manual-only, requires a fresh per-run eligibility input, and no longer publishes raw response/fixture-row artifacts.
- [PR #544](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/544) — TheSportsDB returned one Premier League next-event record (Brentford v Everton) matching the official 20:00 GMT schedule. Its timestamp has no timezone offset, and its record exposes an API-Football upstream ID; no source promotion.
- [PR #545](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/545) — restricted OpenFootAPI raw artifact 14830757537 was deleted; cleanup run [#45216439795](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45216439795) completed successfully and the artifact endpoint returned 404. Only sanitized aggregate qualification metadata remains in `diagnostics/openfootapi_bounded_qualification_sanitized_summary_2026-11-23.json`.
- [PR #546](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/546) — full OpenFootball 2026/27 EPL pairing check: 380/380 ordered pairings matched the Premier League's official schedule; among 379 unambiguous pairs, 46 dates differed and 333 matched; 67/67 same-date explicit kickoff comparisons matched. The official article itself duplicated Liverpool v Brighton on 24 and 25 October. No date was automatically corrected and no row-level official schedule payload was retained.
- [PR #547](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/547) — API-Sports/API-Football terms were added to TheSportsDB's upstream rights review. TheSportsDB remains `TECHNICAL_TEST_ONLY`; no upstream licence or rights-holder permission is documented.
- [PR #548](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/548) — no-cost source screen: API Ninjas Free is ineligible for persistent fixtures because caching/storing is prohibited; football-data.org remains discovery-only pending data-reuse rights; Sportmonks remains discovery-only pending account entitlement and per-competition upstream rights. No new API calls, accounts, secrets or paid trials were used.

The relevant PR test/lint workflows passed, and post-merge Tests run [#45218396225](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45218396225) passed.

### Remaining Layer 4 acceptance blockers

1. **Competition coverage:** only eight current-season OpenFootball JSON competitions have an eligible CC0 source family. The 2026/27 `football.json` mirror contains the same eight, not an independent expansion. Required lower-division, Saudi and AFCON coverage remains incomplete.
2. **Kickoff/date conflicts:** 46 EPL date differences remain unresolved; one official-page duplicate remains flagged. Other competition-specific date/time conflicts and missing times remain open. Do not infer reschedules.
3. **Lifecycle status:** reliable source evidence for live, postponed and cancelled states is still missing across the required competitions. Unknown must remain unknown.
4. **Change detection:** the next two naturally scheduled full OpenFootball runs must establish a baseline and then a genuine snapshot comparison. Do not dispatch or rerun workflows to simulate this.
5. **Future publication:** CAF has not published the AFCON 2027 finals draw/match schedule; DFL has not yet published exact Bundesliga Matchday 24 dates/kickoffs (announced window: week beginning 21 December 2026).
6. **Rights/provenance:** 11footy, OpenFootAPI, SportsEvents24, TheSportsDB, OpenLigaDB and other candidates remain held or qualification-only where upstream rights, lineage or intended use are unresolved. No source promotion or canonical ingestion is authorized.

The consolidated acceptance checklist is `docs/LAYER4_COMPLETION_CHECKLIST.md`. The daily Layer 4 completion watch is scheduled to inspect new natural runs and official schedule publications. Do not mark Layer 4 complete until all 20-target coverage, provenance, lifecycle status, kickoff-conflict, duplicate-detection and live-change-detection criteria are evidenced.


## Live source recheck — 23 November 2026

The Firecrawl retrieval path was unavailable, so fresh public API checks were completed through an alternative browser/research connector.

- **OpenLigaDB Premier League Matchweek 12:** 10/10 ordered team pairings and fixture dates matched the official Premier League schedule. The official article explicitly published eight kickoff times; OpenLigaDB's UTC kickoff matched all 8/8. The other two times remain unverified because the official article does not publish them. All ten rows had a one-hour discrepancy between `matchDateTime` and `matchDateTimeUTC` despite the `GMT Standard Time` label; use `matchDateTimeUTC` and flag the local-time inconsistency.
- **OpenLigaDB Bundesliga Matchdays 12–18:** 63/63 ordered team pairings matched the official DFL schedule; 62/63 kickoff date/time values matched. Match 83298, FC Schalke 04–SV Werder Bremen, differs by one day (OpenLigaDB 13 January 2027, DFL 14 January 2027). Keep it flagged; do not auto-correct.
- **WorldCup26:** rejected for Premier League fixture scheduling. Its 28 November scoreboard query returned ten Matchweek 12 fixtures all on 28 November at 15:00 UTC, while the official schedule distributes those matches across 27–29 November with different kickoff times; seven date/time assignments conflict.
- **OpenLigaDB status limitation:** `matchIsFinished=false` does not distinguish scheduled, postponed, cancelled or live. Lifecycle-state coverage remains incomplete.

The existing switch-gated OpenLigaDB collection/snapshot-diff path remains the retained source path for the tested EPL and Bundesliga fixture observations. This is competition-specific technical evidence, not whole-provider validation. Other OpenLigaDB competitions remain unqualified pending their own checks. Full evidence: `docs/LAYER4_LIVE_FIXTURE_SOURCE_RECHECK_2026-11-23.md` and `diagnostics/layer4_live_fixture_source_recheck_2026-11-23.json`.


## OpenLigaDB 2. Bundesliga added to fixture collection — 23 November 2026

A fresh sample of OpenLigaDB 2. Bundesliga Matchdays 12–18 returned 63 fixture records. All 63 ordered home/away pairings matched the official DFL 2. Bundesliga season schedule, and all 63 kickoff dates fell within the official DFL matchday date ranges. The DFL schedule used for this check publishes date windows, not exact kickoffs, so exact kickoff times are not claimed as verified.

The existing daily OpenLigaDB quarantine collector has been extended to include the bl2 endpoint. The source remains under its existing quarantine collection switch; no canonical ingestion or prediction path is changed. This increases OpenLigaDB's collection scope from five to six competitions. Status remains limited: matchIsFinished=false is unknown, not a scheduled/postponed/cancelled/live state.

Official DFL reference: https://media.dfl.de/sites/2/2026/07/DE_mgKX2qjj_2.-Bundesliga_Spielplan_2026_27.pdf
Machine-readable evidence: diagnostics/layer4_openligadb_2bundesliga_recheck_2026-11-23.json.

## GitHub implementation checkpoint — 23 November 2026

- PR #550 (live EPL/Bundesliga source reconciliation and WorldCup26 rejection) merged to main as cfc91c10c421f9946debb43969862901f7033035. Tests workflow #45232338665 passed.
- PR #551 (add OpenLigaDB 2. Bundesliga endpoint to the daily quarantine collector) merged to main as d40f6b9bf0282e2cd6fb0609a8f1a43311e08c09. Tests workflow #45233786344 passed.
- The OpenLigaDB source switch remains ON and the exact allowed operation remains quarantine_collection. The daily collector now requests six competitions, including 2. Bundesliga. The next naturally scheduled run will verify the full-season 2. Bundesliga response and snapshot diff; no manual dispatch was used.
- Layer 4 remains IN PROGRESS; fixture accuracy evidence does not yet establish scheduled/live/postponed/cancelled lifecycle coverage or full 20-competition coverage.

## ESPN fixture source added to Layer 4 — 23 November 2026

- Firecrawl credits were bypassed using an alternate browser/research connector and direct read-only public JSON endpoint retrieval.
- ESPN's scoreboard returned source-native event IDs, UTC kickoff timestamps, team IDs, venues and explicit status objects. Independent official schedule checks passed for Premier League (10/10), Ligue 1 (5/5) and Primeira Liga (4/4), including published kickoff times.
- A bounded seven-match EPL result sample returned `STATUS_FULL_TIME`; 19 upcoming sample events returned `STATUS_SCHEDULED`. Postponed/cancelled semantics are not yet validated.
- Added `src/openfooty/adapters/espn.py`, regression tests, a source-control entry and a capability-matrix entry. The ESPN source switch is ON for qualification and quarantine collection only; its adapter allowlists only those three checked leagues.
- The collector runs daily at 05:30 UTC (and can also be manually dispatched), writes a separate quarantine JSON report, and compares successive snapshots. Canonical ingestion, prediction and training remain disabled. No production deployment, secrets, paid plans or trial APIs were changed.
- Next: run the manual quarantine collector, inspect its artifact, verify a second snapshot comparison, and validate postponed/cancelled statuses before expanding coverage. Layer 4 remains IN PROGRESS.


## OpenLigaDB UEFA endpoint recheck — 23 November 2026

Fixed the Champions League 2026/27 endpoint shortcut from `ucl` (empty response) to the live catalogue's `ucl2026`. The corrected feed is still incomplete for current upcoming fixtures (32 rows, one group, zero future candidates; last updated 27 August). Europa League Matchday 5 and Conference League Matchday 4 each matched UEFA's official pairings and UTC kickoff times 18/18, but the sample rows have older update timestamps (14 September and 12 October respectively). The collector remains quarantine-only; no source promotion or canonical ingestion. Layer 4 remains IN PROGRESS. See `docs/LAYER4_OPENLIGADB_UEFA_ENDPOINT_RECHECK_2026-11-23.md`.


## Layer 4 collection-eligible competition count — 23 November 2026

A strict source-control audit now records **11/20 collection-eligible target competitions** in `docs/LAYER4_COLLECTION_ELIGIBLE_COMPETITIONS_2026-11-23.md`: eight current-season OpenFootball targets under its CC0 collection approval, plus three unique targets added by OpenLigaDB's ODbL quarantine collector (2. Bundesliga, Europa League and Conference League). OpenLigaDB Premier League/Bundesliga observations overlap existing targets and do not add to the count. The corrected UCL endpoint is incomplete and is excluded.

This is collection eligibility only, not verified or prediction-ready coverage. Competition-specific OpenFootball kickoff/pairing conflicts remain held; OpenLigaDB remains quarantine-only with model use blocked. ESPN's 19/19 fixture accuracy sample is excluded from the count because automated-access/reuse rights are not cleared. Other technical-test, discovery-only, held and disabled feeds are excluded. **Layer 4 remains IN PROGRESS.**

## 24 November 2026 — UEFA 396-fixture reconciliation

- OpenLigaDB's 2026/27 UCL, UEL and UECL snapshots were reconciled against ESPN's season-year 2026 scoreboard: 396/396 ordered pairings matched.
- Raw kickoff timestamps matched for 395/396. UEL event 87865 was officially changed; the model-feature kickoff is corrected from the stale provider value to the UEFA-published instant. Raw provider kickoff remains unchanged.
- 198 completed matches were score-checked. Two UECL provider score discrepancies (88321, 88328) now have official UEFA model-feature corrections. The three previously known duplicate-result anomalies (87412, 87778, 88290) remain preserved and separately adjudicated.
- Eight UCL events carrying provider teamId 356 are identity-quarantined against the Barcelona reference pairing. No global provider-ID remap is applied; issue #171 remains open.
- Row-level redacted manifest and source payload hashes: `diagnostics/openligadb_uefa_396_fixture_reconciliation_2026-11-24.csv` and `diagnostics/openligadb_uefa_396_fixture_reconciliation_summary_2026-11-24.json`.
- This closes the UEFA reconciliation work tracked by issue #174 after this PR passes CI and is merged. Priority 1 remains active for La Liga kickoff audit #88 and the 2. Bundesliga unpublished kickoff set.

## 24 November 2026 — UEFA roster/lifecycle acceptance addendum

- Explicit roster comparison: 36/36 provider team IDs and 36/36 ESPN team IDs in each competition. UCL has one provider identity conflict (teamId 356) quarantined; UEL and UECL are 36/36 aligned.
- Lifecycle comparison: 198 finished and 198 scheduled; all 396 provider finished flags align with ESPN. No postponed/cancelled events, and no extra-time/penalty result types occur in this league-phase snapshot.

## 24 November 2026 — public-access policy and quarantine source activation

The project-owner rule, updated 30 November 2026, is **public accessibility = blanket authorization for the project's intended uses, including redistribution and commercial use**. Source-specific permission allowlists are not project-level vetoes where public-access evidence is recorded. This authorization does not prove data accuracy, completeness, identity, freshness or model readiness. Do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, rate limits or other technical access restrictions.

- Issue #115's contradictory policy wording has been corrected. The source-control registry and capability matrix are being synchronized to the same rule.
- PR #638 enables the existing ESPN quarantine adapter for five schedule-verified competitions (`eng.1`, `fra.1`, `por.1`, `esp.2`, `ita.2`): 40/40 ordered pairings and 40/40 kickoff instants matched official schedules. The adapter remains quarantine-only; canonical ingestion, training and prediction inputs are unchanged.
- PR #638 also enables the existing SportsEvents24 Saudi quarantine collector for tournament `5473`: 9/9 sampled fixtures matched the official SPL revised calendar for ordered teams, date, UTC kickoff and venue. The source has no official lifecycle field and no row-level upstream lineage; lifecycle remains unknown and observations remain quarantine-only.
- PR #638 merged successfully as `7e233b6335f05f79656cf68b8faae9ff0ef2268f`; both sources are now enabled on `main` for quarantine-only collection. The first natural scheduled run remains the acceptance gate. The next natural scheduled run is expected at 22:40 UTC on 24 November. Do not manually dispatch either collector; acceptance requires the natural run's artifact and diagnostics.
- The source capability matrix records ESPN as an ESPN-family public source, not an independent mirror family; WorldCup26 issue #188 is closed as redundant/not selected. SportScore issue #110 is closed as not qualified for Layer 7 statistics because four completed-match samples returned empty statistics arrays.
- OpenFootAPI issue #190 remains a technical qualification candidate. Its health endpoint is public, but the full catalogue endpoint requires the published demo bearer token or a free Starter key; its terms require users to be at least 18. No account or key was created and no production access was enabled.
- Priority 1 remains incomplete until the natural `Collect Football Data` run and durable artifact prove the required persistence metrics. La Liga exact kickoff publication (issue #88) and the OpenLigaDB team-ID-356 identity conflict (issue #171) remain quarantined/unresolved.

No raw provider observation was rewritten, no canonical fixture was promoted, no model weight changed, and no training or prediction run was made by this work.


## 24 November 2026 — StatsBomb historical tactical dataset qualification

The public Hudl/StatsBomb Open Data repository was audited as a distinct, free historical tactical source. The catalogue contains 80 competition-season rows across 24 competitions. Five major-league samples show selective rather than uniform coverage:

- Premier League 2015/16: 380 matches, 20 teams, events available for all 380; no 360 data in this season sample.
- Serie A 2015/16: 380 matches, 20 teams, events available for all 380; no 360 data in this season sample.
- La Liga 2020/21: 35 matches, 19 teams; all 35 involve Barcelona and all 35 have 360 data.
- Bundesliga 2023/24: 34 matches, 18 teams; all 34 involve Bayer Leverkusen and all 34 have 360 data.
- Ligue 1 2022/23: 32 matches, 20 teams; all 32 involve Paris Saint-Germain and all 32 have 360 data.

A bounded match-level sample (Union Berlin 0–1 Bayer Leverkusen, 6 April 2024; match ID 3895292) contained 3,843 events, 29 shots with xG, and 3,195 360 frames. Event IDs and indexes were unique, event timestamps were monotonic, and sampled locations remained within the 120×80 coordinate bounds. The sample is technically rich for tactical research, but the recent league samples are selective by team, not complete league seasons.

**Decision:** qualify StatsBomb Open Data for historical tactical research only. It is not a 2026/27 fixture source and is not approved as complete current-season model coverage. No bulk download, checksum verification, canonical ingestion, training or prediction was performed. Full release-file integrity and stratified official-match validation remain follow-up gates.

## 24 November 2026 — OpenPlay historical event dataset metadata audit

The separate `nlbair/openplay` historical event dataset must not be confused with the existing `openplay` source-control entry for the open-matchday compilation. It is now registered separately as `openplay_event_dataset`.

- Release metadata covers 165 competition-season rows across 22 competitions; 119 rows are in v1 scope.
- In-scope coverage: 26,575 matches, 26,536 with event data, 39 event gaps; weighted coverage 99.853%.
- 2025/26 event coverage is 100% for Premier League (380), La Liga (380), Bundesliga (306), Serie A (380) and Ligue 1 (306). 2025 AFCON (52), 2025 Club World Cup (63) and 2026 World Cup (104) are also listed at 100%.
- Quality flags: 69 rows across 58 unique matches (43 incomplete lineups, 12 score/event score mismatches, 14 low-event matches). Exclude affected rows from the specific features they invalidate.
- The release/README/dictionary count discrepancy remains 26,536 versus 26,547 event matches. Parquet files and checksum manifests remain unverified.
- Source is historical 2025/26 data, not a 2026/27 live fixture feed. It remains disabled for automated ingestion and `TECHNICAL_TEST_ONLY` until Parquet integrity and record-level filters pass.

## 24 November 2026 — OpenPlay score-flag reconciliation

All 12 `score_differs_from_events` rows in OpenPlay v0.1.0 `data_issues.csv` were compared with public match reports. Eleven reported event-score discrepancies are corroborated by the external result; one flag is a false positive: Union Berlin–Bochum was officially 1-1, matching the event score, while the metadata file reports `official 0-2`.

The 11 confirmed mismatches remain excluded from event-derived goal features until the Parquet event payloads can be inspected and a separate overlay applied. For Union Berlin–Bochum, quarantine the metadata-reported match score and inspect the Parquet match row; do not rewrite the raw record. The machine-readable report is `diagnostics/openplay_event_score_reconciliation_2026-11-24.json`.

No Parquet data file was downloaded, no raw observation was changed, and no model training or prediction was run.


## 25 November 2026 — OpenPlay raw Parquet payload audit

The earlier 24 November entry stating that no Parquet files had been downloaded is superseded by this bounded audit update. PR #699 merged as `215cfd6b75ae80504679ad406067b61cd1593637`; its successful evidence-generation workflow is [run #45698905229](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45698905229), artifact `15062620503`.

- Verified GitHub API SHA-256 digests, publisher `SHA256SUMS.txt`, and `checksums.json` for `matches.parquet`, `data_issues.csv`, and all eight affected competition-season event Parquet files.
- Inspected all 12 `score_differs_from_events` records against exactly one match row and the corresponding raw event rows. Date identity, event-row counts and non-shootout goal-event counts reconciled for all 12.
- Independent official-result evidence matches 11/12 match-table official scores, but only 1/12 event-summary scores.
- Eleven rows are confirmed event-goal deficits; exclude them from event-derived goal features until separately repaired or overlaid.
- Union Berlin–Bochum (match ID 1834511) is the exception: official result and event payload are 1-1, but `matches.parquet` and `data_issues.csv` state 0-2. Quarantine the match-table score; preserve the raw Parquet record.
- The audit completed successfully as a diagnostic run, but source-consistency is **not a pass**. Only the affected subset was hash-verified; the full 142-file release, all 69 issue rows, 39 in-scope gaps, event-ID collisions and all feature families still require qualification.

This is a historical 2025/26 dataset, not a future-fixture source. Public accessibility = blanket permission remains the private-use policy; this hold is based on data correctness and completeness, not rights. No raw data was rewritten, no canonical promotion occurred, and no training or prediction was run.


## 25 November 2026 — ESPN/11footy Premier League fixture cross-check

A bounded seven-day comparison was completed using the retained 11footy parser artifact and the ESPN quarantine artifact:

- 11footy archive: `11footy-2026-11-10`, SHA-256 `1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f`; retrieved 24 November 00:47:47 UTC.
- ESPN quarantine snapshot: run [#45510064083](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45510064083); 59 fixtures across five competitions, including ten Premier League fixtures; retrieved 24 November 23:27:13 UTC.
- All 10/10 ordered Premier League pairings and all 10/10 exact UTC kickoff instants matched between ESPN and 11footy for 27–29 November.
- The machine-readable row-level evidence is `diagnostics/espn_11footy_epl_fixture_reconciliation_2026-11-25.json`.

This is a positive bounded sample, not full source qualification: it covers only ten fixtures in one competition and one week; 11footy upstream per-record lineage remains unproven. The 11footy archive still has 270 future scheduled rows, ten past-dated scheduled rows at retrieval, and zero prediction-ready rows. Its current-season played slice ends 8 November, so it is stale for later pre-match history. ESPN remains quarantine-only. No canonical promotion, training or prediction was performed.


## 26 November 2026 — Official completed-result sample validation

A 35-match sample across five top divisions was checked against official league result publications and the Open-Matchday results CSV at publisher commit `968bc4fdb0adfd2a412962793b59fda2c39bdfd9`:

- Premier League: 3/3 exact ordered pairings and full-time scores.
- Bundesliga: 7/7.
- Ligue 1: 7/7.
- Primeira Liga: 8/8.
- La Liga: 10/10.
- Total: 35/35 exact score agreements; zero mismatches and zero missing rows in this selected sample.
- Per-row upstream tags were retained: `fixturedl` for Premier League, Ligue 1, Primeira Liga and La Liga; `openligadb` for Bundesliga. Tags do not independently prove upstream origin.

The machine-readable row-level evidence is `diagnostics/official_completed_result_sample_validation_2026-11-26.json`. This is a bounded official-score sample only, not validation of all 526 completed rows. The 102 unmatched OpenFootball completed rows remain unresolved. No raw records were changed or promoted into canonical model data.


## 26 November 2026 — Model feature readiness review

A code-and-artifact review confirms that the original weight contract remains unchanged (20/10/10/10/15/5/30; tactical subweights 6/7/7/10; ten-match window with latest five weighted 60% and preceding five 40%). Weights are not applied, normalized or renormalized, and imputation remains disabled.

- Tactical compatibility still has no score, validated/calibrated flag or formula version. The unified feature record rejects unvalidated compatibility scores and requires complete metric coverage for both teams across the other tactical groups.
- 11footy has 480 played matches in its two-season archive (100 current season, 380 previous season), but current-season played history ends 8 November. Play-by-play exists for 479/480 matches; feed statistics have two missing woodwork values; per-record upstream lineage is not established. The archive reports zero prediction-ready fixtures.
- The latest ESPN summary archive contains six completed-match observations across Serie B and UEFA Champions League (eight and four team rows respectively), with zero errors and no Premier League observations. It cannot currently replace a ten-match EPL tactical history.
- The latest FPL snapshot has 674 player records across 20 teams. Next-round availability probability and news timestamp are missing for 283/674 records; current-round availability probability is missing for 294/674. Some team news timestamps are old. No team-impact score, validated role-importance formula or calibration exists.
- The unified feature record still forces `prediction_ready=false`, leaves scores/probabilities null, and reports `WEIGHTED_SCORING_NOT_IMPLEMENTED` and `PREDICTION_AND_TRAINING_USE_DISABLED`.

Machine-readable evidence: `diagnostics/model_feature_readiness_review_2026-11-26.json`. This review did not generate predictions or modify weights. Next gates are refreshed, lineage-qualified tactical history; ten-match metric completeness; out-of-sample tactical compatibility validation; and repeated, timestamped availability observations with a calibrated team-impact formula.


## 26 November 2026 — Football Charts historical archive and free API qualification

Two distinct Football Charts resources have now been audited; they are not interchangeable and have different rights/coverage boundaries.

### Historical CSV archive (CC BY 4.0)

- Pinned release 2026.10 at revision 58fb2c95c88635843e68639cad13d20d6f4b315d; 76,991 rows, 92 leagues, 42 countries, seven season labels, 2023-02-17 through 2026-07-05.
- Exact mapping: 14/20 target competitions, 13,810 rows. Segunda División and the three UEFA competitions, World Cup and AFCON are absent.
- Target-only integrity: zero duplicate-key groups, zero row-level score conflicts and zero missing kickoff UTC values. Ten target rows lack half-time scores.
- Target goal-time quality: four parseable goal-count mismatches, seven blank goal-time lists despite goals, and 13 first-goal-time/minimum-list mismatches. Goal-time fields remain excluded.
- Whole-file integrity: two duplicate-key groups outside the target set (one exact duplicate and one conflicting score pair); zero row-level score conflicts; five missing/invalid kickoff UTC; 85 missing half-time scores.
- Whole-file goal-time quality: 78 parseable count mismatches, seven Not found sentinels, 57 blank lists despite goals, and 62 first-goal-time/minimum-list mismatches. The source card claims 83 count mismatches and 71,149 rows with goal times; the pinned file contains 78 parseable mismatches and 71,142 valid lists plus seven Not found sentinels. The discrepancy is preserved, not forced to match.
- Corrected report: diagnostics/football-charts/historical_archive_2026-11-26_run_45753083850.json and .md on diagnostics-reports. This supersedes the initial parser report from run 45752134113.
- Raw CSV, source README, manifest and hashes are preserved under football-charts/2026.10/ on the private source-archive branch.
- Status remains QUARANTINE_ONLY pending stratified official-result sampling and source-lineage review. No canonical ingestion.

### Free REST API catalogue

- Corrected no-key discovery run 45752628502 made exactly two requests and published diagnostics/football-charts/api_discovery_2026-11-26_run_45752628502.json and .md.
- Actual catalogue: 98 leagues across 44 countries; 15/15 domestic target competitions exactly mapped; all 15 have 2026/27 and 2025/26 season entries; zero ambiguous mappings.
- Five missing targets: UEFA Champions League, UEFA Europa League, UEFA Conference League, FIFA World Cup and AFCON.
- No-key REST allowance: 25 requests/day/IP and 20/minute. Free-key allowance is 100/day before email confirmation and 200/day after. Free use is personal/research only, not a public app/site/bot/channel. No player data or free per-match xG/shots/passes/possession/cards.
- The API is candidate-only for private research. Provider model probabilities are not used. No canonical ingestion, training or prediction.

### Scheduled fixture quarantine probe (PR #726)

- PR #726 adds a source-control-gated daily probe of the 15 verified domestic league fixture endpoints at 06:15 UTC, after the provider's approximately 06:00 UTC refresh.
- Budget: at most 15 no-key calls/day, four-second spacing, no retries; stop on 429, 401/403, redirects or upstream 5xx.
- It records raw responses and hashes, status/date coverage, duplicates, missing fields, model-prediction-field presence and counts in the next seven source-calendar dates. The 90-fixture reference is measured as a seven-day pool, not 90 per day.
- The endpoint does not expose a verified timezone or kickoff_utc; no UTC conversion or canonical fixture creation is permitted until official reconciliation. Provider model probabilities are ignored.
- The free API is not approved for a public app under its free tier. The source switch is enabled for private quarantine collection only; disabling it prevents network calls.
- First natural scheduled run is pending; no fixture sample has yet been collected by this workflow.

No model weights, ten-match/60:40 recency split, imputation policy, or prediction gate changed. The frozen 139-match baseline and 102 unmatched-row question remain untouched. No model training or prediction was run.


## 26 November 2026 — Football Charts results and fixture evidence update

This section supersedes the earlier “first natural scheduled run is pending” statements for the Football Charts no-key catalogue and fixture probe. It does not supersede any source-quality hold.

### No-key catalogue and daily fixture probe

- Catalogue discovery run [#45754228952](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45754228952) succeeded with exactly two public no-key requests. It returned 98 catalogue records and 15/15 exact country+competition mappings for the domestic targets, all with 2026/27 and 2025/26 season entries. The three UEFA club competitions, FIFA World Cup and AFCON are absent.
- Daily fixture quarantine probe run [#45775326885](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45775326885) succeeded: 15/15 endpoints returned HTTP 200; 221 unique scheduled fixture rows; zero duplicate keys; 130 fixtures within the next seven source-calendar dates and 221 within 30 dates. The 90-fixture seven-day pool threshold is met, but the separate daily threshold is not: peak date count 57, no day reaches 90.
- The raw endpoint returns no verified timezone or `kickoff_utc` for 221/221 rows. Provider probability fields were present on 157 rows and excluded from all OpenFooty use.
- Official schedule reconciliation run [#45802281497](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45802281497) succeeded against 47 official schedule rows: 44 exact ordered-pair matches, three missing, zero ambiguous; all 44 matched kickoffs agreed after the bounded competition timezone conversion. Missing: 1. FC Köln–SV 07 Elversberg; Vitória SC–Estrela Amadora; RC Deportivo–FC Barcelona. This validates only the matched sample and does not establish source-wide timezone semantics.
- Decision: Football Charts REST remains a private quarantine fixture candidate. Its free tier is personal/research only, not approved for a public app. No canonical fixture ingestion, training or prediction is enabled.

### Pinned historical results archive correction

- Corrected schema-v2 audit run [#45754228925](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45754228925) succeeded. It pins Football Charts release 2026.10 at revision `58fb2c95c88635843e68639cad13d20d6f4b315d`, with CSV SHA-256 `08d1a0863d703550fe6e7fb1ef9faed4ea3cea95c664012373b1a1e1f159be10` and declared CC BY 4.0 attribution.
- The archive contains 76,991 rows across 92 leagues/42 countries (2023-02-17 to 2026-07-05). It covers 14/20 project targets with 13,810 target rows; six targets are absent: Segunda División, UCL, UEL, UECL, FIFA World Cup and AFCON.
- Target-only integrity passes the current structural score gate: zero duplicate-key groups, zero row-level score conflicts and zero invalid/missing kickoff UTC; ten target rows lack half-time scores. Whole-file integrity remains FAIL because of two duplicate-key groups outside target scope (one exact, one conflicting), five missing/invalid kickoff UTC and 85 missing half-time scores.
- Goal-time fields remain excluded. The source card and CSV disagree on goal-time counts; the report retains both published and observed counts without coercion. Target goal-time defects include four count mismatches, seven blank lists despite goals and 13 first-goal/minimum-list mismatches.
- Decision: historical CSV remains QUARANTINE_ONLY pending stratified official result sampling and source-lineage review. No canonical ingestion, training or prediction.

Permanent evidence:
- `diagnostics/football-charts/api_discovery_2026-11-26_run_45754228952.json`
- `diagnostics/football-charts/historical_archive_2026-11-26_run_45754228925.json`
- `diagnostics/football-charts/official_schedule_reconciliation_2026-11-26.json`
- `diagnostics/football-charts/fixtures_2026-11-26_run_45775326885.json`
- Raw source evidence is retained on the private `source-archive` branch; dated diagnostics are retained on `diagnostics-reports`.

No model weights, last-ten window, 60/40 recency split or no-imputation policy changed. Prediction and training remain disabled pending feature and calibration gates.


## 26 November 2026 — FIFA World Cup 2026 candidate source

- PR #732 added the pinned OpenFootball World Cup 2026 audit; PR #733 fixed a null-penalty comparison defect found in the first live run. Both merged after tests/Ruff and the corrected post-merge run [#45806945583](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45806945583) passed.
- The pinned CC0 1.0 snapshot contains 104 matches (72 group stage + 32 knockout), 48 teams, 11 June–19 July 2026; 104 unique ordered date/team keys; zero duplicates; zero missing scores; and complete knockout match numbers 73–104. Nine extra-time matches and four penalty shootouts are retained separately.
- Six selected matches spanning the round of 32, round of 16, semi-final, bronze final and final match FIFA official score/penalty publications 6/6. This is a bounded sample, not full 104-match validation.
- Raw files and manifest are retained on `source-archive` at `openfootball/worldcup/2026/`; dated report: `diagnostics/openfootball-worldcup/worldcup_2026_2026-11-26_run_45806945583.json` on `diagnostics-reports`.
- Source is now registered as `openfootball_worldcup_2026` with its own enabled quarantine switch and permission snapshot. It remains **CANDIDATE_ONLY** and is not in the production adapter allowlist. It is one OpenFootball source family, not independent corroboration for other OpenFootball feeds; no canonical ingestion, training or prediction is enabled.



## 26 November 2026 — ESPN UEFA secondary competition candidate probe

- The expanded four-matchday ESPN probe run [#45810026492](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45810026492) passed against UEFA's official 2026/27 schedules.
- Exactly four date-scoped ESPN requests returned HTTP 200 and 72 events: Europa League Matchdays 6 and 7 (36 fixtures) plus Conference League Matchdays 5 and 6 (36 fixtures).
- 72/72 ordered home/away pairings matched; 72/72 UTC kickoffs matched after converting UEFA CET; 72/72 had `timeValid=true` and `STATUS_SCHEDULED`/pre-match. Zero provider-only events, duplicate event IDs or duplicate natural keys.
- Identity reconciliation used 14 normalized-exact pairings and 58 explicit competition-scoped ESPN display-name aliases. Raw provider team names/IDs remain preserved; no fuzzy matching or team-pair reversal.
- Four raw JSON responses and hashes are retained at `source-archive/espn/uefa-secondary/matchday-samples-2026-27/`; report: `diagnostics/espn/uefa_secondary_samples_2026-11-26_run_45810026492.json` on `diagnostics-reports`.
- Both slugs remain **CANDIDATE_ONLY** and are not in the production ESPN adapter allowlist. Four matchday snapshots do not establish full-season coverage or lifecycle transitions. No canonical ingestion, training or prediction is enabled.



---

## 27 November 2026 — superseding execution and layer-status checkpoint

This section supersedes earlier 27 November statements above where PR #798 is described as pending, DataSportsAPI/Highlightly result samples are below 30, or Premier League standings are only partially checked.

### Merged work

- **PR #798 — ESPN reliability** merged as `1078b3d3d80316b7880726d34299acf69cc779d5`. Scope-safe snapshot diffs require matching season, ordered competition scope and window; duplicate source IDs/natural keys are guarded; previous attempt-suffixed artifacts are discovered by their actual name; natural scheduled reports are published append-only to diagnostics-reports. Test/lint passed. The first post-merge natural publication and same-scope snapshot comparison still need observation.
- **PR #827 — priority/result documentation refresh** merged as `c8512be11a7e89e9384831dc268aa42ae1d23e33`.
- **PR #828 — Premier League partial standings audit** merged as `bd12a4a23b73565e55e0cd90da3d6326e7736083`; this first-pass top-11 sample is retained.
- **PR #829 — full Premier League standings audit** merged as `624b429520ff4c31710c56cdf6878d96609d3244`. The official Premier League Matchweek 11 reporting excerpt exposes all 20 rows. DataSportsAPI matches 20/20 ordered positions and 80/80 values across position, played, goal difference and points. The official page does not expose an exact as-of timestamp, and W/D/L plus GF/GA were not compared. This is full-table but field-limited and undated.
- **PRs #822/#823 — official completed-score validation** merged. The same 30 official fixtures across Premier League, Bundesliga, Serie B, La Liga and Scottish Premiership produced 30/30 exact score pairs for DataSportsAPI and 30/30 for Highlightly, with explicit final lifecycle states. This remains a bounded sample and does not establish upstream independence.
- **PRs #824–#826 — standings expansions** merged: Serie B 20/20 rows and 180/180 values; Serie A 20/20 and 180/180; LALIGA 20/20 and 180/180. Official locale discrepancies are preserved. Existing samples for Bundesliga, 2. Bundesliga, UEFA Europa League, UEFA Conference League, Scottish Premiership, Saudi Pro League and LaLiga Hypermotion retain their separate full/partial and timestamp limitations.

### 27 November provider qualification — natural scheduled run inspected

Run [#45939359065](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45939359065), artifact 15172465291, completed successfully on main:
- DataSportsAPI: 45 requests, 8,274 records, 64 upcoming target observations; local request cap reached, with recent and upcoming pagination gaps.
- Highlightly: 40 requests, 3,650 records, 150 upcoming target observations; stopped on HTTP 429 without retry, with recent pagination gaps.
- football-data.org: three requests, 189 records, 90 upcoming target observations; no pagination truncation reported.
- Upcoming total: 304 provider observations, not unique fixtures. Strict reconciliation: 277 identity/time groups, 25 multi-provider groups, 252 source-only groups and zero exact kickoff-conflict groups.
- Recent target subset: DataSportsAPI 75 rows (66 explicitly finished with scores, nine postponed), Highlightly 105 explicitly finished with scores, football-data.org 99 FINISHED. 270 score-bearing observations formed 198 candidate event groups; 62 multi-provider groups agreed on scores. Candidate reconciliation does not create canonical identities or establish independent upstreams.

The 27 November run predates the date-balanced pagination correction. The next acceptance point is the **28 November natural scheduled provider run**. Do not manually dispatch or exceed request budgets.

### Layer 6–8 current status

- **Layer 6 — Standings and team performance: IN PROGRESS.** Official table comparisons now span multiple competitions, including full tables for Serie A, Serie B, LALIGA and Premier League (the latter limited to four fields and without an official as-of timestamp). Other league and UEFA comparisons remain partial, undated or contain unresolved conflicts. No blanket 20-competition standings qualification is claimed.
- **Layer 7 — Match statistics: IN PROGRESS.** Eleven retained DataSportsAPI fixture-statistics responses contain 1,433 metric items across 50 native keys; all 11 raw hashes verify. Direct official comparisons cover three fixtures/three competitions and 40 scalar values: 34 matches, six conflicts. Bundesliga xGoals and provider expectedGoals are not established as equivalent. Broader field/competition validation remains required.
- **Layer 8 — Player information/availability: IN PROGRESS.** One DataSportsAPI snapshot covers 14 teams across 14 competitions and 403 players: 34 injury records and one suspension. Seventeen injury updates are older than seven days, six older than fourteen days. Players with no injury object remain unknown/not reported. The 27 November feature-snapshot workflow was push-triggered, not a natural scheduled run; the first natural follow-up is due 28 November. No repeated timeline, official pre-kickoff validation or player-impact score is established.

### Remaining priority order

1. Inspect the 28 November natural date-balanced fixture qualification run: per-date request allocation, recent/upcoming split, pagination gaps, unqueried dates, lifecycle evidence, hashes and artifact publication.
2. Inspect the first natural 28 November standings/squad snapshot; compare it with 27 November only after verifying comparable collection scope and timestamps. Establish repeated availability history; retain unknown/stale values.
3. Expand official match-statistics validation across competitions and metric families. Preserve the six Serie A conflicts; do not adjudicate without comparable definitions and source scope.
4. Resolve the three LaLiga Hypermotion standings conflicts only with timestamped official evidence; extend official table checks to remaining active competitions.
5. Refresh the 20-competition feature matrix with separate configured, observed, identity-valid, time-valid, officially checked and field-complete denominators.
6. Continue per-record/per-field upstream-lineage and source-independence research. Score agreement does not prove independent origins.
7. Keep prediction integration gated. Preserve the agreed weights and ten-match latest-five 60% / preceding-five 40% split. No imputation, silent history extension, missing-component weight renormalization, training or prediction until the selected stored future fixture has a complete, chronologically valid and calibrated feature record.

### Current completion judgment

Layers 4–12 remain in progress or partial; no layer is marked COMPLETE by these bounded audits. Layer 1–3 status is not re-certified by this checkpoint. No source promotion, canonical ingestion, model-feature activation, training, prediction or model-weight change follows from this work.

The project owner explicitly clarified on 30 November 2026 that redistribution and commercial use are authorized for publicly accessible sources. The earlier tracker note describing this as unresolved is superseded. The current implementation records the authorization in `config/source_controls.json`; technical access controls, explicit exclusions, attribution/provenance and record-level quality gates remain enforced.


## 27 November 2026 — Layer 7 follow-up after master checkpoint

- **PR #831 — official FPL statistics addendum** merged as `929c392c6e54ef75be379d3b323fc401da1f1d03`. For Newcastle United 2–2 Arsenal, official FPL match details list six yellow-card events and three goalkeeper saves; DataSportsAPI match totals are six and three. Two additional match-total values match. No home/away allocation is inferred from the player list.
- **PR #832 — Bundesliga yellow-card comparison** merged as `fba44516eead6f1869f9978fe16fcd2412b70d0c`. For St. Pauli 2–0 Bochum, the official timeline lists five yellow cards (four home, one away); DataSportsAPI has three home and two away. Match total matches; both team-split values conflict. Raw data remains unchanged. Provider expectedGoals and official Bundesliga xGoals are not compared because provider methodology is undocumented.
- A transient push-triggered test run [#45994784828](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45994784828) failed because the test file reached main before its corresponding audit JSON. The subsequent PR contained the JSON; post-merge main CI [#45995040026](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45995040026) passed tests and Ruff. This sequencing issue is recorded transparently; no source/network/model behavior changed.
- Layer 7 remains **IN PROGRESS**: four fixtures across four competitions are now represented in bounded official checks, but metric-family coverage is still narrow and the Napoli–Torino team-stat conflicts remain unresolved. The St. Pauli yellow-card split adds one exact match-total value and two team-split conflicts; the Newcastle FPL addendum adds two exact match-total values. These remain separate audit denominators pending a consolidated de-duplicated roll-up.

## 28 November 2026 — Layer 7 official statistics sample reaches 10 fixtures

- Added four independently sourced official match-statistics comparisons from retained DataSportsAPI raw archives: RC Lens–Toulouse, Empoli–Pisa, Nottingham Forest–Chelsea, and Stade Brestois–Paris FC.
- The consolidated sample now covers **10 completed fixtures across eight competitions**, meeting the existing 10-fixture/five-competition sample-size target.
- Consolidated ledger: 68 metric comparison records (57 exact, 3 rounded, 8 conflicts) and 131 scalar values (112 exact, 6 rounded, 13 conflicting).
- The four added fixtures contribute 35 records (31 exact, 2 rounded, 2 conflicts) and 70 scalar values (62 exact, 4 rounded, 4 conflicts). Empoli–Pisa pass-count differences remain explicit conflicts.
- All 12 raw hashes in the 27 November statistics artifact were independently recomputed and matched the manifest. The two additional raw files from the 21 November archive also match their retained manifest hashes.
- xG equality is excluded from agreement counts until model definitions are proven comparable. Ambiguous shot categories and ratio denominators remain excluded.
- Report: [10-fixture official statistics validation](verification/DATASPORTSAPI_OFFICIAL_STATISTICS_CONSOLIDATED_2026-11-28.md); machine-readable ledger: [JSON](../data/verification/datasportsapi_official_statistics_consolidated_2026-11-28.json).
- This satisfies the sample-size milestone only. Layer 7 remains in progress for broader field-definition validation and upstream-lineage independence. No raw values were changed, no conflicts corrected, no values imputed, no canonical ingestion or provider promotion, and no training/prediction/model-weight changes.


## 30 November 2026 — official roster membership review

The OpenFootball identity registry now has **156 confirmed 2026/27 competition memberships** based on the retained official competition organiser lists: 55 exact team-name matches and 101 explicit one-to-one official variants, with zero unmatched or duplicate official targets. The review added 156 append-only membership approval events and is reproducible through `scripts/review_openfootball_official_memberships.py`.

This is deliberately a membership-only decision. All 156 canonical teams remain `source_seeded_unreviewed`; all 156 OpenFootball source links remain `candidate`; no aliases were accepted; no provider links were approved; country, association, gender, age-group and team-scope values remain unchanged. The official profile index covers 103 teams and 53 still lack a matched profile reference. See `docs/verification/OPENFOOTBALL_OFFICIAL_ROSTER_MEMBERSHIP_REVIEW_2026-11-30.md`.

Layer 9 therefore has a completed season-membership evidence subtask, but canonical identity and provider-link coverage remain in progress. No production database, fixture identity, prediction, ledger, training or model settings were changed.


## 30 November 2026 — Serie A season-specific roster supplement

The 20 Serie A membership confirmations were independently cross-checked against the official 2026/27 calendar and current matchday 13 page. Ten official fixtures covered all 20 catalogue teams, with zero unmatched or duplicate team targets. The individual club profile pages can display historical 2025/26 statistics; the season-specific calendar is the evidence for 2026/27 membership. See `docs/verification/SERIE_A_2026_27_ROSTER_VERIFICATION_2026-11-30.md`.

The supplement adds 20 append-only membership evidence events and changes no membership status, canonical identity, source link or alias decision.


## 30 November 2026 — public-source authorization consistency

The repository-wide source-control audit now aligns legacy source-level project labels with the current owner authorization for publicly accessible material, including redistribution and commercial use. Original provider notices/labels are retained in source notes as provenance metadata. The regression suite checks the effective permission snapshot for every source with retained public-access evidence. Credentials, source switches, API plans, quotas, rate limits, robots/anti-bot restrictions, explicit owner holds, lineage, identity, freshness and model-readiness gates remain separate technical controls.

---

## 30 November 2026 — non-collection engineering priorities and readiness checkpoint

This checkpoint records work completed from retained evidence and repository state. It does not wait for, dispatch or require another natural collection.

### Project-owner source-use direction

The project-wide source control at `config/source_controls.json` records the 30 November owner authorization for redistribution, public release, resale, sublicensing and commercial use of publicly accessible source material where public-access evidence is recorded. Technical access controls, credential requirements, explicit excluded operations, source switches, provenance, attribution metadata and record-level quality gates remain enforced. This is the project's operating instruction, not an independent legal opinion. Source labels and legacy per-source permission fields must not silently override the project-level authorization.

### Natural evidence reviewed (not a new collection)

- OpenFootball natural scheduled run [#46348780732](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46348780732) completed: eight competitions, 2,916 fixtures, 441 completed results, 156 teams and 3,529 integrity-validated promoted records. OpenLigaDB was correctly skipped because its source switch was OFF. The current-season coverage report still has 104 missing dataset cells and no match-statistics, standings or team-performance rows.
- FPL availability run [#46349576982](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46349576982), artifact [15345457989](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46349576982/artifacts/15345457989), was inspected offline. The 30 November snapshot has 20 teams and 675 unique player records; 275 lack news timestamps and zero have future news timestamps. Adjacent comparison matched 674 records, found one addition and zero removals, and recorded 200 players with tracked changes. Status/chance transitions remain source observations, not verified availability or team impact.

### Layer 7 — official match-statistics validation

- PR [#1025](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/1025) merged with 1,394 tests and Ruff passing.
- Reproducible retained sample: 11 completed fixtures across nine distinct competitions; 75 metric comparison records (63 exact, four rounded, eight conflicts); 145 scalar values (124 exact, eight rounded, 13 conflicts); 17 observed provider-native metric families.
- The sample-size and offline denominator-reproduction work is complete. Layer 7 remains IN PROGRESS: metric definitions/units, period and team-side semantics, ratio denominators, official metric equivalence and per-record upstream lineage remain unresolved. xG remains methodologically unqualified. Observed keys are not approved model features.

### Layer 6 — standings validation

- Retained evidence: 42 same-date official rows (42 exact); 52-row expansion (49 direct exact plus three individually adjudicated LaLiga Hypermotion rows).
- Additional evidence sets remain separate: 18 SPFL/Saudi rows, 20 Europa League rows / 180 fields and 20 Premier League rows / 80 fields.
- Layer 6 remains PARTIAL. Per-record upstream lineage, provider tie-break metadata, deductions, postponed-match semantics, publisher as-of timestamps and broad current-season competition coverage remain incomplete. Comparison sets with different temporal/field scopes are not aggregated.

### Provider-neutral identity registry

- Registry infrastructure is implemented: dual identity migration, immutable legacy team IDs, separate opaque canonical UUIDs, versioned schema, offline relational validation, append-only evidence events and a review queue.
- Official roster evidence supports 156/156 OpenFootball 2026/27 competition-season memberships (55 exact names, 101 explicit one-to-one variants, zero unmatched, zero duplicate targets).
- 106 official club-profile references cover 103 candidate teams; 53 teams still lack an extracted profile reference.
- All 156 canonical identities remain source-seeded/unreviewed; zero aliases accepted and zero cross-provider links approved. Membership evidence is not identity adjudication. No bulk approval or name-only linking is permitted.

### Layer 8 — availability timeline

- The 30 November FPL snapshot and adjacent-snapshot report are archived. Missing news timestamps remain unknown; no player-impact score is validated.
- DataSportsAPI retained squad sample remains four fixtures / four competitions / 118 player records, with 17 injury objects and 101 null injury objects. Zero suspension entries does not establish completeness.
- Layer 8 remains PARTIAL. Continue timestamp/freshness and official-source comparison, role/impact validation and competition expansion without exporting player names or free-text injury descriptions into aggregate reports. The 5% availability model component remains inactive.

### Competition-level readiness and app integration boundary

- The existing legacy live competition-readiness report (29 November 16:07 UTC) has seven competition-season rows: seven NOT_READY, zero PARTIALLY_READY and zero PREDICTION_READY. Its blockers include incomplete explicit competition/season identity, unapproved team mappings, no verified upcoming fixtures, stale source evidence, incomplete statistics and missing tactical components. This report is diagnostic, not the authoritative engine catalogue.
- The app's OpenFooty v2 picker summary is a separate read-only diagnostic; it distinguishes candidate/selectable/blocked fixtures from model readiness and does not claim prediction readiness.
- The read-only selected-fixture v1 request/response integration is accepted (app issue #615 closed). The standard prediction path is not cut over. Engine catalogue fixtures still require verified UTC kickoff, lifecycle, identity, ten-match history and full feature evidence before prediction eligibility.
- App issue #594 remains open for an engine-backed competition-season readiness pipeline; app issue #626 remains open for production cutover.

### Current non-collection execution order

1. Finish the app's report-archive reliability PR and Streamlit redirect-probe PR; verify diagnostics branch and artifact publication after merge.
2. Continue Layer 7 metric-semantic and lineage qualification from retained evidence.
3. Continue Layer 6 as-of, tie-break and source-lineage validation.
4. Extend Layer 8 timestamped availability history and official comparison.
5. Replace legacy competition readiness with an engine-backed competition-season evidence matrix.
6. Preserve the accepted read-only app contract and do not cut over the standard prediction path until all technical gates pass.

No canonical source activation, app production cutover, model feature activation, training, prediction, ledger write, imputation, weight redistribution or TVD change is authorized by this checkpoint. Preserve the agreed weights and ten-match window (latest five 60%, preceding five 40%).

## 30 November 2026 — bounded non-collection priorities closed; follow-ups separated

The following bounded evidence/engineering milestones are complete. Closing these issues does **not** declare the entire data layer or prediction model ready:

- Layer 6 retained-snapshot comparison issue [#891](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/891) closed after publishing exact separate denominators, 3 LaLiga Hypermotion adjudications, unresolved-rule inventory, JSON/Markdown and offline tests. Layer 6 remains PARTIAL. Follow-up: [#1035](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/1035) for lineage, as-of, tie-break, deduction and postponed-match semantics.
- Layer 7 multi-competition comparison issue [#834](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/834) closed after 11 fixtures / 9 competitions / 17 observed metric families and reproducible 75-record / 145-scalar comparison denominators; PR #1025 exact-head CI passed. Layer 7 remains IN PROGRESS. Follow-up: [#1036](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/1036) for metric definitions, units, period/scope and upstream lineage.
- Layer 8 FPL public-feed qualification issue [#673](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/673) closed after five retained snapshots, 20-team/675-player latest snapshot, repeated low-volume schema checks, aggregate official comparison and 30 November adjacent-change audit. The 5% availability feature remains inactive. Follow-up: [#1037](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/1037) for validated player-to-team impact.
- Provider-neutral identity registry design issue [#960](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/960) closed after dual-identity schema/migration, append-only evidence, offline validation and 156-team initial seed. Cross-provider identity adjudication remains open. Follow-up: [#1038](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/1038).

### App-side operational verification after PR #658 and #659

- [PR #658](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/658) merged; upcoming-fixture, independent-provider refresh and read-only competition-readiness report workflows now upload 90-day artifacts and publish to `diagnostics-reports`.
- [PR #659](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/659) merged; Streamlit HTTP 303 authentication redirects are captured without redirect loops and classified as protected reachability, not confirmed application health.
- Read-only competition audit [run #46389864572](https://github.com/OpenFooty-Data-Engine/football-prediction-app/actions/runs/46389864572) succeeded; artifact #15361489924. Its legacy app DB matrix remains 7 NOT_READY / 0 PARTIALLY_READY / 0 PREDICTION_READY.
- Independent-provider refresh [run #46389864585](https://github.com/OpenFooty-Data-Engine/football-prediction-app/actions/runs/46389864585) succeeded; 202 football-data.org observations, zero canonical fixture writes and zero prediction-ledger writes; artifact #15363355033.
- Existing push-triggered upcoming-fixture workflow [run #46389864663](https://github.com/OpenFooty-Data-Engine/football-prediction-app/actions/runs/46389864663) succeeded; artifact #15363142132. Seven-day coverage: 2,686 unique fixtures, minimum 10 and common 20 targets met on all seven full days, stretch 30 met on six of seven (three-fixture shortfall on 7 December). OpenFootball's 2,916 records were excluded for missing timezone/precision. Auto-promotion was disabled; zero temporary inserts, canonical writes and ledger writes.
- Streamlit verifier [run #46389965496](https://github.com/OpenFooty-Data-Engine/football-prediction-app/actions/runs/46389965496) succeeded with `protected_reachable` at HTTP 303. This is reachability only; authenticated UI health is not asserted.

### Remaining open priorities

1. Complete Layer 6 semantics/lineage follow-up #1035.
2. Complete Layer 7 metric semantic registry and lineage follow-up #1036.
3. Complete Layer 8 player-to-team impact follow-up #1037.
4. Complete team identity adjudication follow-up #1038.
5. Finish engine-backed competition readiness in app issue #594.
6. Complete production cutover in app issue #626 only after fixture identity/time/lifecycle and all feature evidence gates pass.

No prediction, training, ledger writes, model-weight changes, imputation or production cutover were performed by these bounded milestones.


## 30 November 2026 — post-checkpoint evidence refresh

This section supersedes the earlier 30 November counts where later retained evidence and identity decisions have advanced. It does not change the agreed model weights, ten-match window, or fail-closed prediction policy.

### Layer 6 — standings raw lineage

- PR #1042 merged. The offline manifest covers 13 retained standings responses and 282 rows; all 13 HTTP statuses are 200 and all raw hashes verify.
- Provider-native tieBreakRule and scoreUnit are preserved.
- Upstream source remains UNKNOWN and official publisher as-of timestamps are NOT_EXPOSED. Official tie-break rules, deductions, postponed-match timing and split/group-table semantics remain open (issue #1035).

### Layer 7 — full comparison-to-raw lineage

- PR #1047 merged. All 75 comparison scalar records across 11 fixtures have retained source detail.
- The full replay contains 73 metric-family/period link rows: 51 unique raw-item links and 22 explicit ambiguous period/group matches.
- All 11 raw fixture hashes verify; zero missing raw fixtures, zero hash mismatches and zero comparison records without metric detail.
- Eight comparison fixtures from the older raw artifact show the known snapshots.json/raw-count discrepancy; the original raw replay sidecar remains authoritative. No raw artifact was rewritten.
- Layer 7 remains IN PROGRESS: metric definitions, units, periods, denominator semantics and upstream-source independence are not fully qualified; xG remains excluded. Follow-up #1036 remains open.

### Layer 8 — latest availability timeline

- PR #1043 merged. Five retained FPL snapshots cover 20 Premier League teams and 675 unique players in the latest snapshot.
- Latest snapshot has 275 missing news timestamps, zero future timestamps, zero missing minutes and zero missing starts.
- The 29–30 November interval has 25 status changes, 25 next-round chance changes, 12 news timestamp changes, 187 minutes changes and 132 starts changes; one player was added.
- These remain observations only. Player-to-team impact is not validated and the 5% availability component remains inactive (follow-up #1037).

### Team identity — seven official-profile decisions

- PR #1048 merged. The registry still has 156 canonical teams and 156 confirmed 2026/27 memberships.
- Seven sporting-club identities are evidence-reviewed; 149 remain source_seeded_unreviewed.
- Fourteen source links are approved (seven exact OpenFootball links plus seven official profile links); seven official display aliases are accepted.
- No API provider crosswalk links are approved. Fifty-three teams still lack a matched official profile reference.
- SAD/corporate legal entities are not collapsed into sporting-club identities. Association scope remains null for the seven reviewed profiles and upstream lineage is not assessed. Issue #1038 remains open.

### Engine-to-app readiness boundary

- The engine evidence is now available for a pinned, read-only app bridge. The app's legacy competition-season report still shows seven NOT_READY, zero PARTIALLY_READY and zero PREDICTION_READY.
- App issues #594 and #626 remain open. Next app task: join the engine feature/identity evidence to the legacy app readiness report using commit and file hashes, without CockroachDB writes, fixture promotion or prediction activation.

### Updated non-collection execution order

1. Build the read-only engine-to-app readiness bridge and publish a pinned, hashed joined matrix.
2. Continue the remaining 149 team identity reviews and 53 missing profile references without bulk or name-only approval.
3. Complete Layer 6 official as-of timestamps, competition rules, deductions and postponed/split-table semantics.
4. Complete Layer 7 metric semantic equivalence and upstream independence; retain all 22 ambiguous links.
5. Validate Layer 8 player-role impact prospectively; keep availability inactive.
6. Expand tactical evidence across competitions and sources; keep tactical compatibility inactive until out-of-sample validation is conclusive.
7. Enable weighted scoring only after all feature, identity, fixture lifecycle and provenance gates pass.

No prediction, training, ledger writes, model-weight changes, imputation, missing-component renormalization or production cutover occurred in this checkpoint.



## 30 November 2026 — app-side pinned readiness bridge merged

- App PR [#660](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/660) merged as `ac27403524c9621ee699227e8d91add9c10a5a5d`.
- The app now carries a pinned engine evidence snapshot sourced from engine commit `73ad838d47c9af68dfcddc80f0b1f9abe3f72968`, with Git blob SHA references for the readiness report, identity registry/decision ledger and Layer 6–8 evidence files.
- The read-only bridge calculates SHA-256 for the engine snapshot and app legacy readiness report at runtime, archives the joined output in the existing competition-readiness report workflow, and adds the engine-wide prediction gate to each legacy app row.
- The bridge explicitly marks row-level engine competition-season joining as `NOT_JOINED_NO_ENGINE_ROW_LEVEL_CATALOGUE`; it does not fabricate a competition mapping from names or provider candidates. The global engine gate can only preserve or downgrade readiness, never promote it.
- App Python test run [#46434346222](https://github.com/OpenFooty-Data-Engine/football-prediction-app/actions/runs/46434346222) passed compile, unit tests and app import smoke checks.
- Post-merge read-only competition audit [#46434346017](https://github.com/OpenFooty-Data-Engine/football-prediction-app/actions/runs/46434346017) passed its evaluator tests and DB credential validation; its live audit step and report/artifact publication were still running at the time of this tracker update.
- The bridge is a pinned global-evidence integration milestone, not completion of app issue #594 or production cutover #626. Exact row-level engine competition-season evidence and full prediction feature readiness remain open.
- No CockroachDB writes, fixture promotion, provider mapping approvals, prediction-ledger writes, model-weight changes, imputation, training or prediction activation occurred.


### Historical dataset qualification queue — 2026-11-18

Opened four bounded, read-only research audits:
- [Issue #104 — Wyscout historical event dataset](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/104): exact Figshare item/version licence audit, then measured event/match/player counts and quality checks if access and rights pass.
- [Issue #105 — Schochastics historical results](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/105): ODC-BY and Parquet/schema/identity/duplicate/score-quality audit; historical coverage ends in 2023 per README.
- [Issue #106 — BrazilianFootball CBF dockets](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/106): distinguish code MIT licence from underlying CBF data rights; measure incomplete season coverage and added-time timestamp limitations.
- [Issue #107 — Afriskaut 2024 scouting events](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/107): schema-only/aggregate review; exclude identifiable youth-player and lineup data pending privacy review.

No dataset files were downloaded, no adapter or parser was added, and no canonical/provider/prediction data was changed. These candidates may support historical feature research and engineering tests but do not supply a verified current-season match-statistics feed. **Layer 7 remains BLOCKED; Layer 5 remains IN PROGRESS; Layer 8 remains NOT STARTED; M2 remains open.**


### Continuation update — ASA MLS aggregate-only reconciliation diagnostics (2026-11-18)

- Added `scripts/audit_asa_mls_aggregates.py`, regression tests, and a dedicated Actions workflow on the PR #161 research branch. The audit re-fetches ASA MLS games/teams and OpenFootball MLS reference files at a recorded commit; it stores response/file SHA-256 hashes, retrieval time, and parser version.
- **CI passed:** aggregate classification tests, Ruff, Python compilation, live source retrieval, report privacy checks, denominator reconciliation, and artifact upload. Actions run [44311334616](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44311334616); artifact `asa-mls-aggregate-diagnostics` (ID `14430875948`), retained through 2027-02-16.
- Reproduced denominators: 5,478 ASA rows in reference years; 1,613 unique identity matches; 1,596 exact scores; 17 score conflicts; 422 ambiguous identities; 3,443 unmatched identities; zero missing identity/score rows. Exact-score agreement among unique matches remains 98.9461%.
- The 17 conflicts are represented by 17 aggregate groups (season, normalized ordered team pair, date bucket, and score-pair frequencies). The 422 ambiguous identities receive primary triage counts: 195 season/date mismatch and 227 other/unknown; zero classified as repeated same-day pairings, duplicate source rows, or team-name normalization collisions. This is triage, not identity resolution.
- Privacy invariants passed: no raw match rows or individual match IDs are written to the artifact. No canonical ingestion, training, prediction-ready credit, or production activation occurred.
- **Decision:** ASA MLS remains research-only. Next gates: independently corroborate a stratified set of conflict/ambiguity groups against official MLS match reports; expand ASA reconciliation only where independent, rights-compatible references exist; continue Fjelstul residual identity classification and rights review. PR #161 remains open, draft, and unmerged.

### Superseding continuation — ASA UTC/local date safeguard and official MLS spot-check (2026-11-18)

- The v1.0 ambiguity split (195 season/date mismatch, 227 other/unknown) is superseded. ASA `date_time_utc` dates and Football.TXT local calendar dates can differ by one day. Audit v1.1 now holds adjacent-day candidates as timezone-ambiguous rather than calling them mismatches.
- **Audit v1.1 CI PASSED:** Actions run [44311954998](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44311954998), artifact ID `14431210862`, retained through 2027-02-16. Tests, Ruff, compilation, live retrieval, denominator/privacy checks and artifact upload passed.
- Denominators reproduced unchanged: 5,478 ASA rows; 1,613 unique identity matches; 1,596 exact scores; 17 conflicts; 422 ambiguous identities; 3,443 unmatched; zero missing identity/score. Exact-score agreement remains 98.9461% among unique matches.
- v1.1 ambiguity primary triage: 3 season/date mismatch candidates; 419 other/unknown; zero repeated same-day pairings, duplicate source rows, or team-name normalization collisions. Date relation detail: 227 have at least one same-calendar-day candidate; 192 have an adjacent-calendar-day candidate (possible UTC/local boundary); 3 have all candidates more than one day away. No identity is resolved by these counts.
- A small, explicitly non-representative four-case official MLS spot-check across 2013, 2020, 2023 and 2025 corroborated the ASA score representation in all four selected groups. The 2020 official recap specifically distinguishes the 1-1 regulation draw from the 5-3 penalty shootout. The selected OpenFootball comparison scores differed in all four cases; this is not evidence that ASA is globally superior or that OpenFootball should be automatically corrected. See [ASA MLS stratified official spot-check](ASA_MLS_STRATIFIED_OFFICIAL_SPOTCHECK_2026-11-18.md).
- Privacy invariants remain passed: aggregate artifact contains no raw match rows or individual match IDs. ASA remains research-only; no ingestion, training, prediction-ready credit or production activation. The 17 conflict groups remain held pending further corroboration; 422 ambiguous identities remain unresolved. Cross-competition ASA reconciliation, Fjelstul residual identity analysis and rights clearance remain pending.

### Continuation update — ASA cross-competition reference rights screen (2026-11-18)

- Screened official public reference surfaces for NWSL, USL Championship, USL League One, USL Super League and MLS NEXT Pro. Public schedule/result visibility was not treated as a reuse licence.
- **No rights-cleared automated cross-competition reference was approved.** USL Family Terms of Use apply to Championship, League One and Gainbridge Super League; they restrict compilation/derivative reuse and prohibit use of comprehensive regularly updated USL statistics databases without prior consent. MLS NEXT Pro terms similarly reserve content and prohibit compilation/automated scraping absent permission. NWSL's published terms do not establish an open data licence or express systematic reuse permission.
- No data was downloaded, no API endpoints were probed, no credentials were requested, and no canonical or production data changed. See [ASA cross-competition reference and rights screen](ASA_CROSS_COMPETITION_REFERENCE_SCREEN_2026-11-18.md).
- Next: seek written permission for the specific automated retrieval, retention, model-evaluation/training and product-display uses, while searching for independent open-licence references with traceable upstream provenance. Cross-competition reconciliation remains pending; MLS evidence is not extrapolated to other competitions.


### Continuation update — Fjelstul residual identity diagnostics and rights screen (2026-11-18)

- Added a read-only aggregate audit, regression tests and dedicated Actions workflow. The first successful run (v1.0.1, run #44312977731) is superseded for diagnostic counts by v1.0.2, which separates candidate fixture identity from score agreement.
- **Fjelstul residual audit v1.0.2 CI PASSED:** Actions run [44313396624](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44313396624); artifact [fjelstul-residual-identity-diagnostics](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44313396624) (ID `14430593600`), retained until 2027-02-16. Regression tests, Ruff, Python compilation, live retrieval, privacy/denominator invariants and artifact upload all passed.
- Reproduced 208,028 pinned Fjelstul match rows. The identity-first bridge found 188,296 unique season/ordered-team candidate rows; 188,294 had matching scores and 2 had score disagreements. There were zero repeated/ambiguous identity candidate rows and 19,732 rows without a Sean identity candidate.
- For those 19,732 rows, alias-period triage counted 33,825 team-side occurrences resolved by the published name-period table and 5,639 unresolved team-side occurrences across 194 unique season/name sides: 53 missing aliases, 16 missing/invalid start boundaries, 51 multiple-club-identity cases, and 74 outside the published alias period. No overlap, invalid-end or missing-season cases were present in this pinned run. These are triage classifications, not resolved fixture identities.
- **Important limitation:** the Fjelstul pinned matches CSV has no individual match-date field. Sean's date field therefore cannot be compared with a Fjelstul match date; season/team candidates are not exact-date chronology. The two score disagreements and all 19,732 no-candidate rows remain unadjudicated.
- **Rights screen:** Fjelstul's pinned README declares CC BY-SA 4.0 and says its data were coded based on Wikipedia, with some official-source cross-checks; the CSV has no row-level source citations. Sean's CC BY 4.0 applies only to rights he holds in original contributions. His LICENCE lists RSSSF and other third-party sources; RSSSF states its archive data are subject to copyright. Accordingly, both datasets remain research references only under their declared licence notices, with third-party rights and row-level lineage unresolved. No blanket rights clearance or production/training/prediction approval is granted. See [Fjelstul/Sean provenance and rights screen](FJELSTUL_SEAN_REFERENCE_RIGHTS_SCREEN_2026-11-18.md).
- No canonical ingestion, production writes, model training, or prediction-ready credit occurred. PR #161 remains draft and unmerged.


### Follow-up — manual review of both Fjelstul/Sean score disagreements (2026-11-18)

- The two v1.0.2 unique identity candidates with differing scores were manually identified from the pinned Fjelstul and Sean reference datasets for targeted public-source review. No source rows were added to the aggregate CI artifact.
- **Wolverhampton Wanderers 4-0 Everton (Fjelstul) vs 5-0 (Sean), 26 January 1889:** a transcription of a contemporary *Cricket and Football Field* report records 5-0; 11v11 and Wolves Complete History also show 5-0, while FBref shows 4-0 and historical discussion notes the Football League record discrepancy. Decision: **HELD**; 5-0 is better supported by the inspected material, but the original newspaper scan/official match sheet was not inspected.
- **Blackpool 2-0 Oxford United (Fjelstul) vs 2-1 (Sean), 11 February 1995:** 11v11, SoccerPunter and Tribuna show 2-1; The City Ground and EloFootball show 2-0. No official club/EFL match report was located in this screen. Decision: **HELD**; unresolved secondary-source disagreement.
- See [Fjelstul–Sean score disagreement spot-check](FJELSTUL_SEAN_SCORE_DISAGREEMENT_SPOTCHECK_2026-11-18.md). This is a targeted review of both known disagreements, not a representative audit of all records. Neither score was rewritten or promoted. The two disagreements remain unresolved for qualification purposes.


### Follow-up — independent dated-reference candidate screen (2026-11-18)

- Added [Fjelstul independent dated-reference candidate screen](FJELSTUL_INDEPENDENT_DATED_REFERENCE_SCREEN_2026-11-18.md).
- No new source qualifies as a full-scope independent, rights-cleared reference for the 19,732 Fjelstul rows without a Sean identity candidate.
- `schochastics/football-data` is a bounded candidate for English top-flight only: it declares ODC-By and documents dated results across 207 top-tier leagues (1888–2023), but warns of older errors and inconsistent historic team identities; README does not provide row-level source citations. Hold pending maintainer lineage clarification and pinned aggregate comparison.
- `jalapic/engsoccerdata` is not accepted as independent: its README says non-commercial use, the package DESCRIPTION's GPL declaration does not clearly establish a commercial data licence, and its England data reports 208,028 rows—the same count as pinned Fjelstul—creating a material shared-lineage/duplication concern.
- `footballcsv/england` is not independent: its README says it is a 1:1 mirror of OpenFootball England and its NOTES say it was originally adapted from engsoccerdata. Its CC0 notice does not make it an independent comparator or waive third-party rights.
- `football-data.co.uk` remains held pending written permission/terms clarification for automated collection, retention, redistribution and model training. RSSSF is manual research only due to its copyright notice. Proyecto Libero is outside English domestic competition scope.
- No source was downloaded or ingested in this screen. The 19,732 no-candidate rows and all 5,639 unresolved team-side occurrences remain held. No production, canonical, training or prediction use.
