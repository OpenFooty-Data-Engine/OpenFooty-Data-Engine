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

### P10 — Cross-repository evidence bundle and release acceptance

1. Publish a separate versioned engine feature-evidence bundle (do not mutate the existing v1/v2 response contracts) that joins the already implemented schedule/fixture evidence, history, strength-of-schedule, standings reconstruction, official comparison, table ranking, statistics and availability contracts.
2. Bind every bundle to one exact fixture, competition, season, canonical home/away identities and timezone-aware UTC kickoff; retain source lineage, as-of times, freshness, raw status, missingness and content hashes.
3. Reuse existing engine producers and app read-only validators; do not duplicate calculations or introduce direct provider fallbacks.
4. Deliver the bundle through the OpenFooty selected-fixture workflow and have the app validate the complete bundle before building the final evidence snapshot.
5. Missing, stale, invalid, mismatched or unsupported contract sections must remain explicit blockers; no imputation, substitution, score redistribution or partial standard prediction.
6. Complete cross-repository schema compatibility tests, workflow artifact retention, app deployment verification and live credential smoke without changing model weights.
7. Keep fixture volume unrestricted. Do not impose a daily minimum or maximum and do not initiate natural collection solely to make a technical gate pass.

**Acceptance:** a single selected fixture can be traced from source evidence through the engine bundle, app feature snapshot, readiness decision, immutable prediction ledger and verified-result evaluation, with every step reproducible and fail-closed.

## Current project-wide blockers

- No reviewed schedule-evidence v2 snapshot or complete approved canonical fixture/team/scope registry; app fixture selection remains fail-closed.
- P4 technical history/form contract and retained-scope audit are complete; wider multi-competition current/previous-season coverage is not established, the 11footy snapshot is stale, and all 480 historical candidates remain review-required rather than model-feature-eligible.
- Layer 6 technical reconstruction/comparison/ranking is complete for the supported rule scopes, but official points-deduction, table-snapshot and postponement source adjudication remains partial; unsupported or incomplete scopes stay blocked.
- Layer 7 metric definitions and upstream lineage remain incomplete.
- Layer 8 player availability remains partial and cannot yet supply a validated impact score.
- App live credential smoke and end-to-end production acceptance remain pending.

## Reporting rules

Report candidate, observed, valid, verified, canonical, prediction-ready and model-feature-eligible counts separately. Never infer completion from source count, fixture count, test count or a passing adapter alone. State exact blockers and evidence dates. Do not call an unverified fixture invalid solely because optional fields are missing; preserve it with explicit readiness reasons.
