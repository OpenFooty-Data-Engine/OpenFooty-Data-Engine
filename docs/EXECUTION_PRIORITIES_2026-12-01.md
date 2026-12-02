### Offline fixture review packet — 2 December 2026

- Workflow [#46813587182](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46813587182) successfully expanded the existing retained OpenFootball artifact into a 2,916-row review queue: 30 audited rows preserved and 2,886 explicitly unaudited rows added, across eight competitions.
- All 2,916 remain not selection-ready, with identity pending, lifecycle unknown, confirmation unconfirmed, current-schedule reconfirmation required and source timezone blank. No IDs, mappings or approvals were created.
- The 30-row historical official cross-check records 30/30 fixture identity corroborations, 29 official time verifications and one broadcaster-only time; OpenFootball clock outcomes are 9 match, 12 mismatch, 8 missing and one broadcaster match.
- Artifact #15572103647 includes the expanded JSON packet and blank-decision human-review CSV. This is a review aid, not an app picker catalogue or verified current schedule. No provider requests or collection occurred.

### P12.2 evidence recheck — 2 December 2026

- Engine PR #1120 adds an offline regression test for the retained 380-link cross-source fixture candidate snapshot: 329 exact candidates, 51 blocked kickoff conflicts, zero approved, 380 unreviewed timezone assumptions. Tests/Ruff and offline qualification passed (runs #46813183292 and #46813183230).
- Latest canonical SoS offline build run #46812832011 used the retained 11footy artifact only: 760 history inputs, 0 projected, 270 targets, 270 blocked, 0 features. The identity registry validates, but the 11footy source namespace has 0 approved exact-scope source links.
- OpenFootball source documentation does not define the timezone for its date/time fields. The Europe/London interpretation therefore remains an unreviewed cross-source assumption; no candidate fixture link can be approved while that state remains unreviewed.
- No new collection, provider calls, approvals, canonical fixture IDs, predictions or training.

### P12 update — 2 December 2026: catalogue pin and team-link approval controls

- App PR #711 corrected the exact P12.1 engine catalogue path and Git blob pin; the three candidate competition-season rows now match the committed engine diagnostics catalogue. App Python 3.11 checks, tests and smoke-check passed (run #46812282950). The stale predecessor PR #706 was closed.
- Engine PR #1118 added a targeted two-person approval gate for future approved 11footy source links. **Superseded on 2 December 2026** by the single authenticated owner rule implemented in engine PR #1123. Preserve PR #1118 as historical implementation evidence; do not treat its two-person count as the current requirement. Candidate rows still cannot carry review metadata.
- Candidate evidence tests verify the membership file's Git blob pin, exact 20 membership decision joins and absence of any promoted 11footy registry link. Engine tests/lint and offline qualification passed (runs #46812745460 and #46812745514).
- No 11footy links were approved; all 20 candidates remain unapproved and stale for current fixture selection. No natural collection, provider requests, DB writes, predictions or training occurred.

# OpenFooty + Football Prediction App — execution priorities

**Updated:** 2 December 2026  
**Purpose:** authoritative technical execution order for the coordinated two-repository project. This supersedes earlier priority checkpoints where they conflict.

## Governing rules

1. **Project-owner public-access rule (ADP-08):** public accessibility is blanket owner authorization for intended project uses, including collection, retention, canonical ingestion, analytics, research, training, evaluation, prediction, public-facing app use, redistribution and commercial use. The project owner makes legal/rights decisions; the assistant and development agents handle technical work only. Do not add source-specific legal permission vetoes.
2. **Technical access controls remain mandatory:** do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks, rate limits or other access controls. Source switches and request budgets remain operational controls.
3. **Unlimited fixture acceptance:** accept any number of valid fixtures returned by a source. There is no minimum or maximum daily fixture count, no required target volume, and no highlight cap. Zero fixtures is a valid collection outcome; one, seven, twenty, one hundred or more are also valid. Pagination, batching and deduplication must scale to the returned volume. Data quality—not count—controls verification and canonical promotion.
4. **Repository ownership:** OpenFooty owns source discovery, collection, raw evidence, normalization, canonical identity, provenance, lifecycle and data contracts. The prediction app consumes versioned engine outputs read-only and owns feature construction, readiness, predictions, ledger, result reconciliation and model evaluation.
5. **No fabricated data:** preserve missing, ambiguous, conflicting and stale values explicitly. No imputation, guessed timezone, hidden defaults or missing-component weight redistribution.
6. **Prediction protection:** retain the agreed model weights and ten-match window (latest five 60%, preceding five 40%). Do not tune weights until sufficient chronological evaluation evidence exists.
7. **Offline-first execution:** work on code, contracts, tests, retained artifacts and documentation without initiating new natural collection or provider calls unless the project owner explicitly requests them.

## Completed priorities

### P1 — Shared contract and unlimited fixture acceptance

**Technical status: COMPLETE.**

- Engine PR #1088 merged: removed the fixture-count cap from the OpenFooty catalogue.
- The system accepts zero or any number of valid fixture candidates; count targets are not acceptance gates.
- Volume handling belongs in pagination/batching and diagnostics, not row rejection.

### P2 — Read-only engine/app integration and fixture-readiness validation

**Implementation status: COMPLETE; operational evidence gates remain open.**

- Engine PR #1089 merged: schedule-evidence v2, separate 24-hour freshness checks, reviewed schedule-derived kickoff, timezone/DST validation and source/schedule conflict handling.
- App PR #684 merged: matching v2 schema and semantic validation; app remains read-only.
- CI: engine 1,596 tests and 87 subtests passed; app 1,355 tests and 105 deployment smoke checks passed.
- The reviewed schedule-evidence v2 snapshot and approved canonical fixture/team/scope registry are not yet populated. Live credential smoke testing remains pending. Until those inputs exist, zero fixtures may be selectable; this is a correct fail-closed outcome, not a collection-count failure.

### P3 — As-of standings deduction event safety

**Technical status: COMPLETE; source adjudication remains partial.**

- Engine PR #1090 merged: official-primary evidence requirements, explicit standings as-of and evidence-knowledge cutoffs, no-look-ahead behavior, retrospective reconstruction marked ineligible for model features, explicit register-completeness evidence and v2 event/result schemas.
- CI: 1,610 tests and 87 subtests passed; Ruff passed.
- This does not promote 11footy observations into official disciplinary decisions, resolve the Juve Stabia as-of evidence gap, or adjudicate the nine Saudi postponements. Layer 6 source adjudication remains partial.

## Remaining execution order

### P4 — Historical results and form (Layer 5)

**Technical status: COMPLETE for retained evidence scope. Wider multi-competition data coverage and model-feature approval remain open; no new collection was performed.**

- Engine PR [#1092](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/1092) merged as `9b3cb495f9e52445af7a531c4d8a79fe01b3b187`.
- App PR [#686](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/686) merged as `62c33f1e3938556488778ba78bf23fc57c56e4ff`.
- Engine CI: 1,626 tests and 87 subtests passed; Ruff passed. App CI: 1,361 tests and 105 deployment/import smoke checks passed.
- The engine resolves the selected season and its immediately preceding season from retained `seasons.csv`; missing or ambiguous metadata fails closed. The app pins and independently validates the same v2 evidence schema read-only.
- The v2 contract carries per-match season IDs, fixture/result/model-feature provenance, 64-character record hashes, optional source-update timestamps, score semantics and correction lineage.
- Both sides enforce exact fixture/team/competition identity, completed/final lifecycle, strict pre-kickoff chronology, retrieval-before-kickoff and source-update-before-kickoff when supplied. No imputation or model-score calculation is performed.
- History is chronological, ten matches maximum, latest five weighted 60% and preceding five 40%. Weighted features remain null unless all ten matches exist; venue-specific history remains partial when evidence is insufficient.
- OpenLigaDB raw result scores are not used alone: history requires one matching completed model-feature observation, fixture identity status `MATCHED` or `NOT_APPLICABLE`, and explicit `After90Minutes` semantics. Corrections preserve their ID, basis, source URLs, available source hash/license and verification time; unknown/after-penalties semantics are excluded.
- Offline audit of the retained 11footy Premier League slice: 760 records (480 played, 280 scheduled); 270 future-dated targets at snapshot time; 540 team-side histories and 5,400 pre-kickoff history references passed chronology checks with zero leakage. 459/540 venue samples had ten matches; 81 remained at five without imputation.
- Separate retained checks: official result sample 35/35 exact score agreements; OpenFootball cross-source sample 139/139 matched score agreements; 102 unmatched OpenFootball rows remain unresolved.
- No historical record was promoted to model features or training. All 480 11footy historical candidates still require review; the retained snapshot is stale and does not establish broad multi-competition coverage.

### P5 — Standings and team performance (Layer 6)

**Technical status: COMPLETE for the offline reconstruction, comparison and supported rule-ranking pipeline. Official source coverage/adjudication remains partial; no standings have been promoted to canonical or model features.**

Merged implementation:
- Engine PR [#1093](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/1093) and app PR [#687](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/687): deterministic as-of team-performance reconstruction and read-only consumer.
- Engine PR [#1094](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/1094) and app PR [#688](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/688): official snapshot comparison, machine-readable conflicts and opponent-strength summaries.
- Engine PR [#1095](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/1095) and app PR [#689](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/689): evidence-gated rule-based ranking and read-only consumer.
- Engine PR [#1096](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/1096): ranking input hardening and explicit DFL shared-position handling.
- Latest engine CI: 1,648 tests and 87 subtests passed; Ruff passed. Latest app CI: 1,378 tests and 105 smoke checks passed. Engine/app contract schemas are byte-identical.

Technical coverage:
- The reconstruction accepts any number of fixtures, derives overall/home/away played, W/D/L, goals, goal difference and clean sheets, and applies strict final-lifecycle, identity, as-of, retrieval/update chronology and provenance checks. Exclusions are reason-coded; no score or missing result is imputed.
- Points require explicit official points-rule evidence. Final points require complete official result and deduction registers at the same as-of instant. The merged P3 deduction evaluator is reused; an empty event list is not treated as proof of a complete register.
- Opponent strength is the mean opponent points per match across accepted fixtures, computed only when the complete as-of table and points are available. Opponent IDs and sample counts are carried so the app independently recomputes the value.
- The official-table comparator requires an exact competition/season/as-of match, complete official register, primary authority, approved review, retained artifact/hash, retrieval/review chronology and verified team identities. It records exact values and conflicts separately; incomplete official snapshots are blocked.
- Rule ranking currently supports DFL 2026/27 Bundesliga and 2. Bundesliga tie handling, plus RFEF 2026/27 Primera and Segunda final-classification two-club/unique mini-table cases. Unsupported scopes, missing rule evidence and unresolved ties remain blocked with explicit position ranges. Provider positions are not treated as canonical ranks.
- Both repositories consume versioned contracts read-only across the boundary. Canonical standings and model-feature eligibility remain false; no prediction weights, feature activation or readiness behavior changed.

Remaining Layer 6 evidence limitations are not concealed by the technical completion: official as-of table snapshots and rule evidence are not yet complete across all competitions; RFEF fair-play/remaining multi-club tie evidence may remain unresolved; the Juve Stabia evidence gap and nine Saudi postponements remain source-adjudication blockers. No new natural collection was performed, and this work does not establish live multi-competition coverage.

**Acceptance:** the offline pipeline reconstructs and compares team-performance values when the official evidence is complete, applies only supported/evidenced tie-break rules, and preserves all unsupported or conflicting cases as machine-readable blockers. No canonical/model promotion occurs.

### P6 — Match statistics (Layer 7)

**Technical status: COMPLETE for the retained offline evidence scope. Official-source lineage and semantic qualification remain open; no metric is approved for model use.**

Completed technical work already present on main:

- The retained official-comparison sample covers 11 fixtures across nine competitions and contains 75 metric comparison records: 63 exact, four rounded and eight conflicts.
- The raw-lineage audit verifies all 11 raw response hashes and links 73 metric rows to raw evidence: 51 unique links and 22 ambiguous links. All ambiguous candidates are retained; no period or group is guessed.
- The raw evidence linker preserves provider-native period, group key/name, metric key/name, kind, higher-is semantics, display strings, numeric values and ratio totals.
- The metric-family coverage audit reproduces the retained denominators and inventories 17 metric families across the observed competitions.
- The fail-closed comparison gate requires an explicit evidence-backed semantic mapping and exact metric key, period, group, unit, kind and home/away orientation. Ratio comparisons additionally require separate denominator-equivalence evidence and both numerator/denominator values.
- Missing values remain missing; conflicts remain conflicts; explicit rounding tolerance is required. No implicit unit conversion, period inference, denominator inference or side swapping occurs.
- xG remains excluded pending methodology equivalence; tacklesWon remains excluded unless its ratio denominator is established.
- Offline regression tests cover raw hash validation, unique and ambiguous links, period-specific matching, missing raw records, conflict preservation, metric-family denominators and comparator behavior.

**Acceptance:** the retained comparison and raw-lineage pipeline is reproducible, source-native semantics are preserved, and unresolved/missing/conflicting observations remain explicitly blocked. The latest main CI for commit `75d7292b8bb284241b58d7fe333184595d07eee2` passed the engine test workflow (1,648 tests plus 87 subtests) and Ruff.
**Remaining evidence limitations (not technical pipeline failures):**

- All 17 semantic families remain unapproved for model use.
- Upstream DataSportsAPI publisher lineage and official-source independence remain unresolved.
- 22 of 73 raw-item links remain ambiguous because the comparison evidence does not uniquely identify period/group; these must not be resolved by guessing.
- Eight comparison conflicts and 13 scalar conflicts remain visible and unresolved.
- Eight snapshot-summary/raw-item-count discrepancies remain flagged for historical artifacts; raw hashes and raw payloads are not rewritten.
- No Layer 7 metric has been activated as a model feature. This completion does not make the app prediction-ready or authorize feature activation.

**Evidence:** [Layer 7 completion review](verification/LAYER7_TECHNICAL_COMPLETION_REVIEW_2026-12-02.md), [semantic registry](../data/verification/layer7_metric_semantic_registry_2026-11-30.json), [raw lineage audit](LAYER7_FULL_METRIC_RAW_LINEAGE_2026-11-30.md), [comparison gate](LAYER7_FAIL_CLOSED_METRIC_COMPARISON_GATE_2026-12-01.md).

### P7 — Player availability (Layer 8)

**Technical status: COMPLETE for the retained evidence scope. Data coverage and player-impact readiness remain PARTIAL; the 5% feature remains inactive.**

Existing implementation verified and retained:

- The FPL collector stores minimal availability metadata with provider-scoped player/team IDs, raw status codes, chance values, news timestamps, season minutes/starts and payload/snapshot hashes. Names and free-text injury news are excluded.
- The FPL consumer selects the latest integrity-verified snapshot retrieved strictly before target kickoff, requires exact one-to-one canonical-team mapping, reports caller-defined freshness, and supports the Premier League only. Unsupported competitions fail closed.
- The Layer 8 timeline records adjacent status/chance/timestamp/participation changes and counts missing, invalid and future timestamps without imputing values.
- The DataSportsAPI audit preserves injury-object, null-object, official call-up, team-news and suspension evidence as distinct categories. Null injury objects remain unknown; call-up absence is not proof of injury; zero suspension entries do not establish completeness.
- The role/importance contract requires provider-scoped player identity, approved canonical team/season mapping, source-backed roster/tactical-role distinction, pre-kickoff timestamps, validated performance metric semantics, same-team/season/role replacement evidence and prospective multi-round validation.
- The player-impact readiness builder explicitly blocks scoring, training and prediction until the evidence requirements pass.

Technical corrections merged:
- [PR #1098](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/1098): aligned the timeline's status/chance vocabulary with the FPL adapter, including valid raw status code `n`.
- [PR #1099](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/1099): removed silent zero defaults for missing squad, injury, suspension and official-comparison counts; totals are now emitted only when all fixture counts are valid and complete, with explicit completeness summaries.
- [PR #1100](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/1100): rejects booleans where integer IDs or chance values are required, avoiding Python's `bool`-is-an-`int` equivalence.

**Acceptance:** retained observations are source-scoped, timestamp-checked, status-preserving and fail-closed; missing/stale evidence remains unknown; the system does not generate an unvalidated player-impact score. Main CI for commit `29a7483a2bec7fce8c1f03a5e660f2b8dbc46cb8` passed 1,655 tests, 87 subtests and Ruff.

**Remaining evidence limitations (not hidden by technical completion):**

- Five retained FPL snapshots cover the Premier League only: 675 unique players and 3,371 records. The latest snapshot has 275 missing news timestamps.
- Four selected DataSportsAPI team/fixture audits cover four teams across four competitions: 118 squad records, 17 with injury objects, 101 without injury objects and zero suspension entries. This is not broad competition coverage.
- The retained readiness report does not provide a missing-chance count; it remains unreported rather than assumed zero.
- Approved player-to-canonical-team/season mappings and official match-specific tactical-role joins are not available across the retained evidence.
- Expected minutes, player importance, replacement-adjusted impact and prospective player-to-team outcome impact remain unvalidated.
- Suspension completeness and upstream provider independence remain unresolved.
- No player-impact score or Layer 8 feature has been activated. The existing 5% weight is unchanged.

**Evidence:** [Layer 8 technical completion review](verification/LAYER8_TECHNICAL_COMPLETION_REVIEW_2026-12-02.md), [availability timeline](../data/verification/layer8_availability_timeline_2026-11-30.json), [player-impact readiness](../data/verification/layer8_player_impact_readiness_2026-11-30.json), [role/importance contract](../data/verification/layer8_role_importance_contract_2026-12-01.json).

### P8 — App feature adapter and standard readiness

**Technical status: COMPLETE for the currently published OpenFooty v1/v2 response contracts. Prediction readiness remains BLOCKED.**

Merged in app repository [PR #690](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/690), main commit `2fe0f8b394f5fdb8ac04dc3da33467f7aef60c4d`.

- Reuses existing v1/v2 validators and profile adapters; no duplicate contract implementation.
- Maps source fixture IDs and UTC kickoffs into the existing model feature-snapshot aliases while preserving source-native history arrays and order.
- Creates a deterministic, SHA-256-addressed `openfooty-model-evidence-snapshot-v1` containing the existing model feature snapshot, complete model-shaped profiles, statistics, availability, provenance, freshness, v2 home/away evidence and explicit missingness.
- Supports optional strength-of-schedule, standings-reconstruction, official-standings-comparison and table-ranking contracts through the existing read-only validators.
- Archives the snapshot in the OpenFooty selected-fixture path before the prediction gate.
- Missing or invalid optional contracts force standard readiness false. The app never substitutes another provider for an OpenFooty-selected fixture.
- Every model component score, including all four tactical subcomponents for both teams, remains null in the evidence snapshot. Prediction, ledger-write, imputation and weight-redistribution flags remain false.

**Acceptance:** deterministic evidence snapshots; strict fail-closed readiness; no partial standard prediction; read-only engine boundary. App main passed 1,391 Python tests and 105 deployment-verification checks.

**Remaining contract-delivery blockers:** the current v1/v2 selected-fixture response does not supply the standalone strength-of-schedule, standings-reconstruction, official-standings-comparison and table-ranking artifacts. The adapter records these as `NOT_SUPPLIED` and blocks readiness. The v2 response's history/statistics/availability fields and home/away evidence are validated and preserved, but this does not make Layer 7/8 production-ready or supply approved component scores.

**Evidence:** [P8 app completion review](https://github.com/OpenFooty-Data-Engine/football-prediction-app/blob/main/docs/verification/OPENFOOTY_FEATURE_EVIDENCE_SNAPSHOT_V1_COMPLETION_2026-12-02.md).

### P9 — Prediction ledger, results and learning evaluation

**Technical controls: COMPLETE. Actual calibration and accuracy evaluation: BLOCKED by the repository-visible ledger evidence.**

Completed without duplicating the existing ledger/result/evaluation pipeline:

- PR #692: strict timezone-aware source timestamps and non-boolean probability/score validation.
- PR #693: persist the standard prediction-action decision and component-readiness evidence in each new prediction record; keep these fields immutable across duplicate-record merges.
- Existing JSONB storage persists the full prediction record, including model version, weights, feature snapshot and readiness decision.
- Result reconciliation continues to require exact provider fixture identity, participants, competition/season, completed state and explicit final-score evidence.
- Existing evaluation continues to compute accuracy, Brier score, log loss, calibration bins and model-vs-Opta comparisons only from verified results and strictly pre-kickoff predictions.

Repository-visible `football_prediction_ledger.csv` audit: 9 rows; 4 non-empty kickoff timestamps (all timezone-naive); 5 missing kickoff timestamps; 0 timezone-aware kickoffs; 3 legacy `prediction_before_kickoff=True` flags; 2 verified-result rows and 2 score pairs. The evaluator now rejects all nine rows for pre-match evaluation because kickoff evidence is missing or timezone-naive. The tracked CSV has no feature-snapshot columns; live JSONB contents were not queried.

No retained calibration report was found. Therefore no accuracy/Brier/log-loss conclusion is made and no model weights are changed.

**Acceptance:** the technical path cannot accept naive source timestamps or boolean numeric evidence; immutable readiness, feature snapshot and model-version data are stored with new predictions; only verified results and strictly pre-kickoff predictions are eligible for evaluation.

**Evidence:** [P9 ledger/evaluation integrity review](https://github.com/OpenFooty-Data-Engine/football-prediction-app/blob/main/docs/verification/P9_PREDICTION_LEDGER_EVALUATION_INTEGRITY_2026-12-02.md).

### P10 — Cross-repository evidence bundle and app consumption

**TECHNICAL INTERFACE COMPLETE — EVIDENCE COVERAGE BLOCKED**

Merged implementation:

- Engine PR #1104 adds `openfooty-prediction-feature-bundle-v1`, its strict schema, offline builder and CLI. It packages the existing strength-of-schedule, standings reconstruction, official standings comparison and table-ranking contract wrappers for one exact v2 fixture.
- The engine validates each supplied contract schema, exact fixture/team/competition/season/kickoff binding and strict pre-kickoff timing. It records payload hashes and emits explicit `NOT_SUPPLIED`, `INVALID`, `MISMATCHED`, `NOT_PRE_KICKOFF` and `SCOPE_UNVERIFIED` statuses.
- The prediction fixture workflow publishes `prediction_feature_contract_bundle_v1.json` alongside the existing v1/v2 response artifacts. The v1/v2 contracts themselves remain unchanged.
- App PR #694 adds the bundle consumer. The app validates schema, request correlation, exact fixture identity, envelope SHA-256, per-contract payload SHA-256 and status/payload consistency before exposing payloads to the existing contract consumers.
- The selected-fixture evidence snapshot records the bundle and blocks any missing, invalid, mismatched, scope-unverified or non-feature-eligible contract. No direct provider fallback or duplicate calculation was introduced.
- Fixture volume remains unrestricted. The workflow uses retained artifacts only; no natural collection is required to exercise the technical interface.

**Validation:** Engine PR #1104: 1,662 tests and 87 subtests passed; Ruff passed. App PR #694: 1,397 Python tests passed. Post-merge main-branch validation is tracked independently. App deployment verification: 105 checks passed.

**Important coverage limitation:** `data/prediction_feature_contracts/<canonical_fixture_id>/` currently contains the input-format README but no fixture-scoped payload wrappers. Therefore all four optional contract entries are currently `NOT_SUPPLIED`. When standings, official-comparison or table-ranking wrappers are supplied, the engine conservatively marks their competition/season label scope `SCOPE_UNVERIFIED` until canonical competition/season ID resolution is independently verified. A published bundle is not the same as feature eligibility or prediction readiness.

**Acceptance:** the read-only engine-to-app transport, request/fixture binding, hashes, contract-status propagation, app snapshot integration and fail-closed behavior are implemented and tested. No model score is activated, no prediction or ledger write is made by the bundle workflow, and no weight changes occur.

**Evidence:** [P10 feature-bundle integration review](verification/P10_FEATURE_BUNDLE_V1_2026-12-02.md).

### P11 — Source-native SoS fixture identity bridge

**TECHNICAL IDENTITY BRIDGE COMPLETE — SOURCE COVERAGE BLOCKED.**

The P10 bundle exposed a source/canonical identifier mismatch: the strength-of-schedule producer's `target_fixture.fixture_id` is source-native, while the app's selected fixture ID is canonical. Treating those identifiers as interchangeable would reject valid SoS evidence.

Merged corrections:

- Engine PR #1106 adds `source_id` and `source_fixture_id` to the versioned bundle fixture identity.
- SoS target matching now requires exact `source_id` + `source_fixture_id` equality against the v2 response's `source_identity`.
- The same match separately verifies source competition/season, exact UTC kickoff, canonical home/away team IDs and pre-kickoff as-of time.
- App PR #696 validates both canonical and source identity fields against the v2 response and adapted fixture context.
- The engine and app schemas and regression fixtures now carry both identity namespaces. No source-native ID is promoted to a canonical ID.

**Validation:** Engine PR #1106: **1,663 tests + 87 subtests passed; Ruff passed**. App PR #696: **1,399 tests passed**. Post-merge main checks are tracked separately.
**Retained evidence limitation:** the latest existing canonical SoS build artifact (workflow run [46688352293](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46688352293)) reports 760 history rows, 270 target fixtures, zero approved source links, zero projected history rows and zero emitted SoS features. The identity bridge is now correct, but it cannot create a feature where upstream exact scoped source links are not approved.

**Acceptance:** source-native fixture IDs are no longer compared as canonical IDs; the bundle and app preserve and validate both namespaces. No source collection, identity approval, model score, prediction or ledger write is performed.

**Evidence:** [P11 source-native SoS fixture binding review](verification/P11_SOURCE_NATIVE_SOS_FIXTURE_BINDING_2026-12-02.md).

### P12 — Canonical competition-season crosswalk and retained contract population

1. Resolve the missing app-to-engine competition/season crosswalk only from exact, reviewed identifiers and retained evidence. The current scope catalogue explicitly reports `NOT_JOINABLE_NO_APPROVED_APP_TO_ENGINE_COMPETITION_SEASON_CROSSWALK`; do not override it.
2. Reuse existing source-link and identity review artifacts to resolve exact source-to-canonical team links. The latest SoS artifact reports zero approved exact-scoped source links; do not treat candidate links as approved.
3. Once the required scope evidence exists, populate fixture-scoped SoS, standings reconstruction, official standings comparison and table-ranking wrappers under `data/prediction_feature_contracts/<canonical_fixture_id>/`.
4. Require exact canonical fixture/team identity, source namespace and source fixture ID, competition/season scope, timezone-aware UTC kickoff, pre-kickoff as-of time, schema validity and retained provenance/hash.
5. Keep incomplete history, unverified rules, unsupported tie-breaks, missing official as-of times, stale artifacts and unresolved source lineage explicit and ineligible.
6. Reuse existing producers/consumers only. No direct provider fallback, duplicate calculation, fuzzy ID matching, imputation or fabricated approval.
7. Keep fixture volume unrestricted and do not initiate natural collection solely to pass technical gates. Preserve model weights, TVD, feature formulas, ten-match history and 60/40 recency policy.

### P12 implementation status — 2 December 2026

- **P12.1 export:** app read-only CockroachDB export succeeded in workflow run [#46771807843](https://github.com/OpenFooty-Data-Engine/football-prediction-app/actions/runs/46771807843): 4 leagues, 7 seasons, 168 provider links and 3 legacy approval-audit rows. The separate app-to-engine review queue has 3 competition and 3 current-season candidates. The 3 legacy audit rows are competition-only and lack reviewer identities; there are no season approval-audit rows. La Liga 2 and the three 2025/26 app seasons remain unmapped. The approved crosswalk remains empty.
- **P12.1 approval gate (historical implementation):** app PR #708 originally enforced two distinct reviewer identities, evidence references and an explicit UTC review timestamp. The two-reviewer requirement was superseded on 2 December 2026 by the authenticated single-owner policy; see app PR #715 and `docs/PROJECT_OWNER_APPROVAL_POLICY_V1.md`. The pinned crosswalk blob was refreshed.
- **P12.2 identity bridge:** engine PR #1108 and app PR #698 added the additive cross-source fixture identity schema/consumer while preserving P11 exact same-source checks. Engine/app PRs #1109/#699 originally added two-person review; that human-count requirement was superseded on 2 December 2026 by the single-owner policy and the follow-up alignment in engine PR #1123 and app PR #715. Engine PR #1112 and app PR #708 reject whitespace-normalized duplicate reviewer identities. Retained fixture comparison remains 329 exact candidates and 51 kickoff conflicts; none is approved.
- **P12.3 team candidates:** engine PR #1110 added 20 current-season 11footy EPL team-link candidates. All remain unapproved; the retained source snapshot is stale and no 2025/26 membership is inferred.
- **P12.4 freshness:** app PR #701 enforces ADP-01's 24-hour maximum across selected fixture, schedule, SoS target and historical/opponent provenance. The selected v2 source-record hash must match the bundle-bound cross-source registry.
- **P12.5 wrappers:** all four contract entries continue to be published with explicit `NOT_SUPPLIED`/blocked states when payloads are absent. No feature values or wrapper evidence are fabricated. Actual fixture-scoped payload delivery remains blocked by identity/scope/history evidence gaps.
- **P12.6 bundle integration:** engine PR #1111 embeds the cross-source registry in the bundle hash; app PR #702 validates and consumes only that bundle-bound registry and its contract payloads. The committed registry has zero links, intentionally.
- **Current status:** the engine bundle and app consumer are technically coordinated, but no fixture meets the full P12 acceptance gate. No natural collection, provider write, approval, prediction, training, ledger write or model-setting change was performed.

- The latest live read-only audit [run #46773794280](https://github.com/OpenFooty-Data-Engine/football-prediction-app/actions/runs/46773794280) reports 7/7 competition-season rows `not_ready`, 0 partially ready, 0 prediction-ready and 0 verified upcoming fixtures. The engine bridge reports 0 approved crosswalk mappings; all seven app rows are `MISSING_APP_CANONICAL_IDENTITY`. The archived reports are [competition readiness](https://github.com/OpenFooty-Data-Engine/football-prediction-app/blob/diagnostics-reports/reports/competition_readiness/latest.md) and [engine bridge](https://github.com/OpenFooty-Data-Engine/football-prediction-app/blob/diagnostics-reports/reports/competition_readiness/engine_bridge_latest.md).


**Acceptance:** at least one existing retained fixture has fully reviewed, fixture-bound contract wrappers that pass the engine bundle and app validators. Until then, the app continues to block standard prediction.

## Current project-wide blockers

- No reviewed schedule-evidence v2 snapshot or complete approved canonical fixture/team/scope registry; app fixture selection remains fail-closed.
- P4 technical history/form contract and retained-scope audit are complete; wider multi-competition current/previous-season coverage is not established, the 11footy snapshot is stale, and all 480 historical candidates remain review-required rather than model-feature-eligible.
- P10 engine-to-app bundle transport and consumption are complete. P11 corrected the source-native/canonical fixture identity bridge for SoS. P12 remains blocked by the absence of an approved app-to-engine competition/season crosswalk, zero approved exact-scoped SoS source links in the latest retained build, and no fixture-scoped optional contract payload wrappers.
- Layer 6 technical reconstruction/comparison/ranking is complete for the supported rule scopes, but official points-deduction, table-snapshot and postponement source adjudication remains partial; unsupported or incomplete scopes stay blocked.
- Layer 7 metric definitions and upstream lineage remain incomplete.
- Layer 8 player availability remains partial and cannot yet supply a validated impact score.
- App live credential smoke and end-to-end production acceptance remain pending.

## Reporting rules

Report candidate, observed, valid, verified, canonical, prediction-ready and model-feature-eligible counts separately. Never infer completion from source count, fixture count, test count or a passing adapter alone. State exact blockers and evidence dates. Do not call an unverified fixture invalid solely because optional fields are missing; preserve it with explicit readiness reasons.


### 2 December 2026 — owner-authorized single-human approval policy

The project owner explicitly authorized one authenticated project-owner approval to replace the two-distinct-human requirements for Phase A and Phase C. The authenticated GitHub login is `jacksonader003-ship-it`. The validator alignment was merged in engine PR [#1123](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/1123), merge commit `9fb6746022082b44da956b9fbbb64db64d62630a`, and app PR [#715](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/715), merge commit `bfed0396ff9674b7d0ebfe2681b3edbedf1efa05`.

- Engine validator CI: [Tests run #46828343394](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46828343394) passed. The offline adapter qualification [run #46848471544](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46848471544) also passed; its steps were offline adapter tests and provider-client/qualification-runner compilation, not natural collection.
- App validator CI: [Python tests run #46828735388](https://github.com/OpenFooty-Data-Engine/football-prediction-app/actions/runs/46828735388) passed.
- Documentation follow-ups: engine PR [#1124](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/1124) and app PRs [#716](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/716) and [#717](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/717) are merged. Engine documentation CI [run #46848471536](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46848471536) passed; app documentation CI [run #46848477661](https://github.com/OpenFooty-Data-Engine/football-prediction-app/actions/runs/46848477661) and [run #46849702272](https://github.com/OpenFooty-Data-Engine/football-prediction-app/actions/runs/46849702272) passed.

These changes supersede the older two-person checkpoints while preserving them as historical evidence. This policy change does not approve any individual mapping or resolve any candidate; all source evidence, scope, kickoff and conflict gates remain in force. No natural collection, database writes, predictions or model changes are authorized by this amendment.