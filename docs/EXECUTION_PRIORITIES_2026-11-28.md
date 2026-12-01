# OpenFooty execution priorities — 28 November 2026

> **Superseded:** this 28 November checkpoint is retained as historical evidence. The authoritative current execution sequence is [docs/EXECUTION_PRIORITIES_2026-12-01.md](EXECUTION_PRIORITIES_2026-12-01.md), updated after the shared contract, unlimited fixture acceptance, v2 adapter and as-of deduction work were merged. Apply ADP-08 for the current project-owner public-access rule.

**Purpose:** superseding execution checkpoint for the two-repository project. This is an engineering sequence, not a source promotion or model-activation decision.

## Governing boundary

- **OpenFooty-Data-Engine** owns source discovery, collection, raw evidence, normalization, identity resolution, validation, canonical data, provenance, lifecycle, diagnostics and source eligibility.
- **football-prediction-app** owns fixture search/selection, feature construction, tactical analysis, TVD, prediction readiness, predictions, ledger, result reconciliation and model evaluation.
- The repositories remain independent. The app consumes versioned OpenFooty responses read-only; it does not collect or mutate engine data.
- Preserve the agreed model weights and tactical split. The latest five matches remain weighted 60%, the preceding five 40%. Missing values remain unknown; do not impute, redistribute or renormalize missing component weights.
- Standard predictions remain blocked unless every required top-level component and tactical subcomponent is ready for both teams.
- Provider capture, exact cross-provider agreement, a passing adapter test, or a future source-calendar date is not by itself canonical or prediction-ready evidence.

## Priority 1 — Verify lifecycle-aware fixture collection on the next natural run

**Status:** implementation merged; next natural run is scheduled for 29 November 2026 at 01:40 EAT (22:40 UTC on 28 November). Post-merge natural-run verification is still pending.

The 28 November Layer 4 capture (run [46106135919](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46106135919), artifact `15247049886`) predates the lifecycle-aware reconciliation merge (PR #857). It recorded 480 identity/time-valid future observations, of which 470 were classified active scheduled and 10 postponed; after excluding postponed rows, 393 active identity groups remained. The report also records 72 exact cross-provider groups, two kickoff conflicts subsequently adjudicated against the official Lega B calendar, 319 source-only groups and zero ambiguous duplicate groups.

**Next action:** inspect the next naturally scheduled Layer 4 artifact on the updated main branch. Do not manually dispatch the daily collector to manufacture evidence.

Acceptance checks:
1. Confirm the run checked out a commit containing PR #857.
2. Confirm provider-native lifecycle values are preserved and mapped conservatively; unknown states fail closed.
3. Confirm postponed, cancelled and abandoned rows are retained as evidence/history but excluded from the active future-fixture catalogue.
4. Recompute unique fixture groups after lifecycle filtering; do not reuse the pre-merge 480/403 totals as post-merge active counts.
5. Verify exact date-balanced request allocation, pagination gaps, unqueried dates, raw hashes, response timestamps and artifact publication.
6. Keep official schedule checks, provider agreement and per-record upstream lineage as separate evidence dimensions.

The 28 November report found 137 manual-review team-name candidate pairs across 11 competitions. They are not approved aliases. Review them in bounded competition-scoped batches against official fixture/club evidence; approve only explicit, season-scoped aliases and preserve unresolved cases. Never auto-merge fixtures or create canonical IDs from similarity alone.

## Priority 2 — Complete the live fixture catalogue acceptance path

**Status:** versioned catalogue and selected-fixture response workflows exist; app-side selected-fixture panel now displays the strict component readiness report (app PRs #616, #617 and #619 merged). Live credential-gated smoke test and data-quality activation remain open.

The engine exposes:
- `openfooty-fixture-catalogue-v1` for stored current-season fixture candidates.
- `openfooty-prediction-data-v1` for a selected fixture's stored data context.

Both workflows read the latest successful canonical CSV artifact, enforce a maximum 36-hour snapshot age, make no provider calls and do not execute the model. Catalogue rows currently expose lifecycle as unknown and `prediction_ready=false`; this is deliberate until verified lifecycle and kickoff data are available.

**Next action:** after `OPENFOOTY_GITHUB_TOKEN` is configured in Streamlit Secrets (never pasted into chat), run the app's catalogue search and selected-fixture inspection. Verify request correlation, exact artifact/run identity, snapshot age, row-level provenance, lifecycle, kickoff UTC and response validation. A candidate returning `DATA_AVAILABLE` is not automatically prediction-ready.

The app's readiness adapter is fail-closed and does not calculate scores, populate model inputs, call the model or write the ledger. Separate caller-supplied freshness limits are required for fixture, availability and recent-match history evidence; the UI currently lacks an agreed history limit and therefore remains fail-closed. Availability impact score, approved home/away score and tactical evidence also remain blockers. Next, after natural collection publishes a usable artifact, inspect a real stored fixture end-to-end and verify request correlation, artifact identity, row provenance and the readiness report. Add cross-repository acceptance for stale artifacts, duplicate/ambiguous identities, unknown lifecycle, invalid UTC, missing features and conflicts. Do not enable model execution until every agreed component is validated.

## Priority 3 — Deepen player-availability evidence (Layer 8)

**Status:** adjacent snapshots now show changes, but this is not yet a reliable player-availability feature.

The 27–28 November DataSportsAPI snapshots covered the same 14 sampled teams and all 28 raw squad hashes verified. Across 403 matched player records, 18 injury objects changed (two added, three cleared, 13 updated); one suspension record changed. The player count rose from 403 to 404, with one addition and no removals. The newer snapshot had 33 injury objects and 371 players with no injury object (unknown/not reported). Six of 14 linked squad rows were captured before kickoff; eight were at/after kickoff. [PR #896](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/896) adds the reproducible aggregate-only comparison. FPL's adjacent snapshot audit separately matched 674/674 player records and recorded 77 records with tracked-field changes.

**Next action:** continue natural snapshots, expand team/competition sampling, measure timestamp freshness and compare selected pre-kickoff records with official club/league announcements. Keep injury, suspension, predicted lineup, confirmed XI, bench and squad registration as separate evidence types. A missing injury object means no injury is listed, not verified availability. DataSportsAPI's current schema also states that an empty suspension list can mean either no suspensions or that the source does not list them. Its separate match-statistics `injuries` key is documented as coming from a different provider's live box score, but its exact semantics are undefined; it is not player-level availability evidence. These provider-contract semantics are recorded in issue [#673](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/673) and Layer 7 issue [#834](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/834). No player-impact score is authorized by these snapshots alone.

## Priority 4 — Broaden statistics and standings validation (Layers 7 and 6)

**Layer 7:** the official-comparison sample-size gate is met at 11 completed fixtures across eight competitions: 75 metric comparison records (63 exact, four rounded, eight conflicts) and 145 scalar values (124 exact, eight rounded, 13 conflicts). [PR #894](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/894) adds a reproducible offline inventory of the earlier retained 11-fixture DataSportsAPI artifact: 11/11 raw hashes verified, 1,433 observations, 50 provider-native keys (43 `value`, seven `ratio`). PR #901 separately compared a later 12-fixture artifact: 12/12 raw hashes verified, 1,565 observations and 51 keys (44 `value`, seven `ratio`). Ratio totals are present. The provider's published contract documents the generic `value` numerator / `total` denominator structure, but the metric-specific denominator population remains unverified; units, period boundaries and official equivalence remain open. Preserve conflicts and keep xG excluded where methodology is not proven equivalent. Do not promote the provider or activate model features solely because sample-size gates are met.

**Layer 6:** PR #892 has consolidated the retained 2026/27 standings evidence into a machine-readable index and Markdown report. Same-date evidence remains 42/42 exact (date-level, not same-instant); a separate undated expansion is 49/52 exact with three unresolved LaLiga Hypermotion conflicts. The other comparisons remain separately denominated because their temporal and field scopes differ. Layer 6 remains partial. The exact official 2026/27 RFEF Circular 84 PDF has now been retrieved and inspected: Articles 14, 16, 17, 18 and 31 plus the force-majeure provision establish Segunda División points, filial eligibility, two-/multi-club tie-breaks, exclusion consequences and postponement handling. See [RFEF Circular 84 rules audit](verification/RFEF_CIRCULAR_84_STANDINGS_RULES_2026-27.md). The three LaLiga Hypermotion snapshot conflicts remain open because the official page has no publisher as-of timestamp; official LALIGA confirms Albacete 1–2 Real Sociedad B on 22 August 2026. Provider shows both on 13 points and ranks Real Sociedad B above Albacete, consistent with Article 17 head-to-head; the official table shows Albacete 14 / Real Sociedad B 13, so that official ordering is points-driven. The Albacete W/D/L and points discrepancy still requires as-of reconciliation. AD Ceuta's played-count difference is not a tie-break issue.

## Priority 5 — Maintain source coverage and provenance without duplicating collection

- Continue using football-data.org, Football Charts API and other suitable sources under the agreed source-selection rules, but keep source-native IDs, raw evidence, retrieval timestamps, hashes, lifecycle and source status distinct.
- football-data.org's 28 November capture contributed 89 future observations across nine target competitions; this is useful coverage, not proof of complete schedules or independent upstream origin.
- Football Charts remains quarantine-only pending broader cross-competition/date-boundary, lifecycle, duplicate and identity qualification. Its documented UTC contract does not make every row verified.
- Do not count API observations as unique fixtures. Do not count provider mirrors as independent origins. A missing row from one provider is not evidence of cancellation.
- Preserve the existing 20-competition activity matrix with separate configured, observed, identity-valid, time-valid, official-checked and field-complete denominators. The 28 November report explicitly records no minimum daily or per-competition fixture-volume acceptance threshold.

## Priority 6 — Prediction and learning only after readiness

Once the app's selected stored fixture path is live and the feature contract is complete:
1. Build immutable, provenance-backed feature snapshots strictly before kickoff.
2. Enforce the full standard readiness gate; block predictions when any required component is missing or invalid.
3. Store prediction, model version, feature snapshot and readiness decision separately in the ledger.
4. Reconcile verified final results without rewriting prior predictions.
5. Evaluate chronologically using sufficient samples, calibration and Brier score; compare candidates against the unchanged baseline before proposing any weight change.

No model-weight change, partial standard prediction, silent imputation or automatic learning from a small sample is authorized.

## Evidence references

- [28 Nov Layer 4 fixture coverage](verification/LAYER4_FREE_TIER_PROVIDER_COVERAGE_2026-11-28.md)
- [28 Nov Layer 4 alias candidate queue](verification/LAYER4_ALIAS_CANDIDATE_QUEUE_2026-11-28.md)
- [28 Nov Layer 7/8 snapshot review](verification/LAYER7_8_SNAPSHOT_REVIEW_2026-11-28.md)
- [28 Nov DataSportsAPI squad change audit](verification/DATASPORTSAPI_SQUAD_CHANGE_AUDIT_2026-11-28.md)
- [28 Nov DataSportsAPI official statistics audit](verification/DATASPORTSAPI_OFFICIAL_STATISTICS_CONSOLIDATED_2026-11-28.md)
- [Fixture catalogue v1](PREDICTION_FIXTURE_CATALOGUE_V1.md)
- [Prediction model trigger integration](PREDICTION_MODEL_TRIGGER_INTEGRATION.md)


## Superseding execution update — 28 November 2026, 15:00 UTC

- App PR [#616](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/616) merged the read-only v1 readiness assessment. Its CI passed 1,149 tests and app smoke checks.
- App PR [#617](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/617) merged the selected-fixture panel wiring. It displays the readiness report from the exact engine response and preflight request ID; prediction execution and ledger writes remain disabled. Live fixture acceptance awaits the next natural engine artifact.
- Engine PR [#892](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/892) merged the Layer 6 evidence consolidation. Layer 6 remains partial; the report does not combine overlapping comparison denominators or resolve undated conflicts.
- Layer 7 sample-size gate is met at 10 fixtures/eight competitions, but metric-definition and upstream-lineage qualification remain open.
- Layer 8 has adjacent FPL and DataSportsAPI snapshots, but no validated player-impact score or full-team availability coverage.
- No manual natural collector dispatch, provider calls for these documentation/adapter changes, canonical promotion, model activation, prediction, training or weight change occurred.


## Superseding independent-work update — 28 November 2026, 15:20 UTC

- Engine PR [#894](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/894) merged the Layer 7 provider-native metric semantics inventory and offline replay tooling. Its final successful Tests and API provider technical trial runs completed; the test job passed.
- Engine PR [#895](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/895) merged the Layer 8 adjacent DataSportsAPI squad comparison. CI passed 1,125 tests, Ruff and the offline API qualification job after a test-discovered missing timezone import was fixed.
- The 27–28 November squad comparison remains evidence-only: 18 injury object changes, one suspension change, and eight of the newer snapshot's 14 linked squad rows captured at/after kickoff.
- Neither PR uses the natural Layer 4 fixture collection, issues provider requests, writes canonical data or activates a prediction feature.
- Priority 1 remains the next natural Layer 4 acceptance. Priority 2 remains the app's live selected-fixture acceptance after that artifact exists. The app readiness panel still fails closed pending explicit freshness policy and complete feature evidence.


## Superseding independent-work update — 28 November 2026, 15:23 UTC

- Corrected the Layer 8 PR reference to [#896](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/896); the earlier #895 reference was incorrect.
- Layer 7 PR #894 merge commit: `984f0216a9b1efde9230e39b8a615a94d009761a`. Final successful Tests run: [#46158470012](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46158470012); API provider technical trial: [#46158470039](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46158470039).
- Layer 8 PR #896 merge commit: `667836eb114c6557dacb8425adbb657a17920afb`. Final successful Tests run: [#46158979458](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46158979458); API provider technical trial: [#46158979466](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46158979466).
- The retained Layer 8 artifacts were re-opened and raw squad manifest hashes independently rechecked: 14/14 in each snapshot. The comparator totals reproduce: 403 matched player records, one added, none removed, 18 injury-object transitions and one suspension-record change.
- The Layer 8 comparison output remains aggregate-only and does not expose player names, IDs or injury descriptions.
- Both PRs are engine-only evidence tooling; no provider calls, canonical promotion, model activation, prediction, training or model-weight change occurred.


## Superseding execution update — 28 November 2026, 15:30 UTC

- Engine PR [#899](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/899) merged as `a442d9678f8c11b089e4a70aca7a8d49428f929b`. It records the published DataSportsAPI ratio structure (`value` numerator / `total` denominator) while retaining metric-specific denominator-population uncertainty for all seven ratio keys.
- PR #899 Tests run [#46160134695](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46160134695) passed, including tests and lint. The offline API qualification run [#46160134702](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46160134702) passed.
- Layer 7 remains INCOMPLETE: the generic ratio shape is documented, but units, period boundaries, metric-specific denominator definitions, upstream lineage and official equivalence remain open. Existing comparison conflicts are unchanged.
- App issue [#615](https://github.com/OpenFooty-Data-Engine/football-prediction-app/issues/615) remains open for live selected-fixture acceptance after the next natural engine catalogue publication. PRs #616 and #617 are merged; the readiness panel remains read-only and fail-closed.
- Priority 1 remains the next natural Layer 4 run scheduled for 29 November 2026 at 01:40 EAT. Do not manually dispatch it to manufacture evidence.
- No provider calls, canonical writes, source promotion, feature activation, prediction, training or model-weight changes occurred in this update.


## Superseding independent-work update — 28 November 2026, 15:42 UTC

- App PR [#618](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/618) merged as `af984712d545478c5ac81d93520c8b4f1157d082`. It adds six offline fail-closed readiness tests covering stale/future evidence, unknown lifecycle, missing opponent-strength observations, invalid non-UTC kickoff, and verified availability evidence versus an unapproved availability impact score. App CI passed in run [#46160751119](https://github.com/OpenFooty-Data-Engine/football-prediction-app/actions/runs/46160751119).
- Engine PR [#901](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/901) merged as `65a7f509e58a71390c3054b99af80c069409db2c`. It adds a reproducible offline structural comparator for retained DataSportsAPI statistics artifacts.
- Layer 7 retained-artifact comparison: 27 Nov sample = 11 fixtures, 1,433 nested observations, 50 keys; 28 Nov sample = 12 fixtures, 1,565 observations, 51 keys. All 23 raw response hashes verified. The later sample contains one additional observed key, `injuries`, in 4/12 fixtures, under `matchOverview` / `all`. The samples contain distinct fixtures; this does not prove a provider schema change.
- The `injuries` key remains an unqualified provider-native match-statistics field. Its meaning and relationship to player availability are unknown. It is explicitly excluded from Layer 8 availability mapping, scoring, training and prediction. Layer 7 remains INCOMPLETE.
- PR #901 initially exposed a test-fixture issue (the tampered ZIP member was duplicated) and Ruff formatting failures. Both were corrected; the final Tests workflow [#46160823878](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46160823878) passed and the offline API qualification workflow [#46160823908](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46160823908) passed before merge.
- Layer 6: the official RFEF circular index lists Circular 84 for 2026/27 as the NRBC for Primera and Segunda División, notified 30 June 2026: https://rfef.es/es/federacion/normativas-y-circulares/circulares?page=4 . The exact PDF clauses have not yet been retrieved and inspected. Therefore the tie-break evidence remains unqualified for adjudicating the retained LaLiga Hypermotion conflicts; no standings were altered.
- App issue [#615](https://github.com/OpenFooty-Data-Engine/football-prediction-app/issues/615) remains open for live selected-fixture acceptance after the next natural engine catalogue publication. The app adapter and adversarial tests are merged; no predictions or ledger writes are enabled.
- No natural Layer 4 collector dispatch, provider calls, canonical writes, source promotion, feature activation, training, prediction or model-weight changes occurred in this independent-work update.


## Superseding independent evidence update — 28 November 2026, 15:45 UTC

- Engine PR [#902](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/902) merged as `00c9a77501d557000d67ae9ddb407bc522e4f260` after exact-head CI verification: Tests [#46160886851](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46160886851) and API provider technical trial [#46160886865](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46160886865) both passed.
- Layer 7 was extended using only the retained DataSportsAPI artifact, with no provider request. Southampton 2–0 Middlesbrough (Championship, fixture `1221666`) was compared with Southampton FC's official match report/statistics. Six home/away metrics matched exactly (shots on target, shot attempts, corners, saves, fouls, yellow cards); possession differed only by displayed precision (45/55 versus 45.2/54.8).
- The consolidated Layer 7 official-comparison ledger now contains 11 completed fixtures across eight competitions, 75 metric comparison records (63 exact, four rounded, eight conflicts), and 145 scalar values (124 exact, eight rounded, 13 conflicts). The two Empoli–Pisa pass-count conflicts remain unchanged. This adds one fixture but does not qualify untested metric families or establish upstream independence.
- Evidence files updated: [consolidated Layer 7 report](verification/DATASPORTSAPI_OFFICIAL_STATISTICS_CONSOLIDATED_2026-11-28.md) and [machine-readable ledger](../data/verification/datasportsapi_official_statistics_consolidated_2026-11-28.json). Raw archive and raw fixture response were not modified.
- Layer 6 remains blocked on retrieval and inspection of the exact 2026/27 RFEF Circular 84 PDF clauses; the official index listing alone does not establish the tie-break text. No standings were altered.
- No natural Layer 4 collector dispatch, additional provider requests, canonical writes, source promotion, feature activation, training, prediction or model-weight changes occurred.


## Independent-work checkpoint — 28 November 2026, 16:10 UTC

- Engine PR [#903](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/903) merged as `728cbfc196e6caa3b998e5b1bb14a5aba2e15d4e`. The first CI attempt correctly failed: the added-sample scalar exact count was understated by one (the fixture-level invariant is two scalar values per exact home/away comparison), and the acceptance test still expected the previous 10-fixture/four-added-fixture state. Both the ledger and assertions were corrected; exact updated PR head `83f4a7846d8ae0cb0c2247febc3c476a971ebd1f` passed Tests [#46161861744](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46161861744) and API provider technical trial [#46161861781](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46161861781) before merge.
- Layer 7 remains in progress. Its official comparison ledger contains 11 fixtures across eight competitions, 75 comparison records (63 exact, four rounded, eight conflicts), and 145 scalar values (124 exact, eight rounded, 13 conflicts). Added-fixture exact scalar count is 74; all baseline conflicts remain preserved.
- Layer 6: exact official Circular 84 PDF inspected. It was notified 30 June 2026, approved 18 June 2026 and effective 1 July 2026 through the end of season. Article 17 supplies the Segunda Division tie-break sequence; Articles 14, 16, 18 and 31 and the force-majeure provision cover points, filial restrictions, exclusions, postponed matches and exceptional modification. The three existing LaLiga Hypermotion snapshot conflicts remain unadjudicated because exact official table as-of time is unknown; head-to-head results and temporal reconciliation are still required.
- No natural Layer 4 collection was dispatched. No new provider calls, canonical writes, source promotion, feature activation, training, prediction or model-weight changes occurred.


## Independent-work checkpoint — 28 November 2026, 15:53 UTC

- Engine PR [#903](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/903) merged as `728cbfc196e6caa3b998e5b1bb14a5aba2e15d4e` after its corrected exact head passed Tests [#46161861744](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46161861744) and API provider technical trial [#46161861781](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46161861781). The consolidated Layer 7 report is now 11 fixtures / eight competitions, 75 comparison records (63 exact, four rounded, eight conflicts), and 145 scalar values (124 exact, eight rounded, 13 conflicts). Added-fixture scalar totals reconcile at 74 exact, six rounded, four conflicting.
- Engine PR [#904](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/904) merged as `4aa8c089fbd293f714a65970b44ffa11da636280` after Tests [#46162017831](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46162017831) and API provider technical trial [#46162017762](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46162017762) both passed. It adds the exact current-season RFEF Circular 84 rules audit; the three LaLiga Hypermotion snapshot conflicts remain unresolved pending as-of reconciliation and head-to-head evidence.
- Layer 8 provider-schema semantics were checked from the current DataSportsAPI documentation without provider calls: `injury=null` means no injury is listed, not confirmed fit; an empty `suspensions` list can mean none or not listed; the separate match-statistics `injuries` key comes from a different provider's live box score and has no documented player-level semantics. These observations do not qualify player availability or a model impact score.
- App PR [#619](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/619) adds explicit caller-supplied freshness limits for recent-match history, alongside fixture and availability evidence, plus stale/future history tests. CI was still running at this checkpoint; do not merge until exact-head checks pass.
- No natural Layer 4 collector dispatch, new provider calls, canonical writes, source promotion, feature activation, training, prediction or model-weight changes occurred.


## Layer 6 follow-up — official head-to-head result checked

- The official LALIGA match page confirms Albacete BP 1–2 Real Sociedad B on 22 August 2026 (Matchday 2): https://www.laliga.com/en-US/match/temporada-2026-2027-laliga-hypermotion-albacete-bp-r-sociedad-b-2.
- The retained provider table has both clubs on 13 points and ranks Real Sociedad B above Albacete, consistent with the Article 17 head-to-head result. The official LALIGA table has Albacete on 14 and Real Sociedad B on 13, so the official ordering is not a points tie-break case.
- The conflict is narrowed to the Albacete W/D/L and points row (provider 4-1-10 / 13; official 4-2-9 / 14). The official standings page still lacks an exact publisher as-of timestamp, so the row remains a temporal/source conflict; no correction or promotion is made.


## Independent-work checkpoint — 28 November 2026, 15:56 UTC

- App PR [#619](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/619) merged as `c06b3032cb045c1321ea3e96a3919354b4557cb1`. Exact head `335d39e2e964b130d52edab946998e964b91ce7e` passed app Python 3.11 checks [#46162217716](https://github.com/OpenFooty-Data-Engine/football-prediction-app/actions/runs/46162217716). Strict readiness now requires caller-supplied age limits for fixture, availability and every recent-match history observation; stale/future history is blocked. No age threshold is hardcoded.
- Engine PR [#905](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/905) merged as `40a894e61dec4ed9254deddb226b36d129bfaa19` after Tests and offline API technical trial passed. It records current DataSportsAPI schema semantics: null injury means no injury is listed; empty suspensions may mean none or not listed; the match-statistics `injuries` key is a different-provider live statistic with undefined player-level meaning.
- Engine PR [#906](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/906) merged as `7cb3f81e0a98f5ec1af5189f329bfe79c84fbfb1` after exact-head Tests [#46162291214](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46162291214) and API provider technical trial [#46162291272](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46162291272) passed. Official LALIGA confirms Albacete 1–2 Real Sociedad B on 22 August 2026. Provider's equal 13-point ordering is consistent with the head-to-head result; official table has Albacete 14 and Real Sociedad B 13, so the conflict is a points/WDL mismatch, not an Article 17 tie-break dispute. As-of reconciliation remains open.
- Engine PR [#904](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/904) and PR [#905](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/905) are merged. The exact Circular 84 rule audit and updated Layer 8 provider-schema boundaries are on main.
- No natural Layer 4 collection was dispatched. No new provider API requests, canonical writes, source promotion, feature activation, training, prediction or model-weight changes occurred.


## Independent Layer 6 evidence update — 28 November 2026, current official page re-check

- Official LALIGA's current 2026/27 standings page now reports AD Ceuta at 15 played / 5 points and Albacete at 15 played, 4 wins, 1 draw, 10 losses / 13 points.
- The official Granada–AD Ceuta Matchday 16 page independently reports Ceuta at 15 played / 5 points. This matches the retained DataSportsAPI Ceuta played/points values; the previously recorded 14-played official row is stale relative to the current official page.
- The official Burgos–Albacete Matchday 15 page reported Albacete at 14 played, 4-1-9 / 13 points before Matchday 16. The current official standings report 15 played, 4-1-10 / 13 points, matching the provider's W/D/L/points but not proving the provider's 27 November snapshot time-scope.
- This is current-page corroboration, not a historical as-of reconstruction. The official standings page does not expose an exact publisher timestamp, so the historical 27 November comparison remains unresolved pending timestamp-compatible evidence.
- Evidence: https://www.laliga.com/en-US/laliga-hypermotion/standing ; https://www.laliga.com/en-US/match/temporada-2026-2027-laliga-hypermotion-granada-cf-ad-ceuta-fc-16 ; https://www.laliga.com/en-IN/match/temporada-2026-2027-laliga-hypermotion-burgos-cf-albacete-bp-15 .
- No provider values, standings rows, canonical records or model features were changed. Layer 6 remains partial pending timestamp-compatible reconciliation.


## Independent execution checkpoint — 28 November 2026 (after PR #908)

### Completed
- Engine PR [#908](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/908) merged as `62874046818e69780f57b411ce21b06b59c77856` after exact-head Tests run `46164030021` and API provider technical trial `46164030078` both passed. It records the current official LALIGA standings cross-check while preserving the historical as-of limitation.
- App PR [#620](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/620) merged as `4ebd12eb3e482edbd99280ea3a60891f872b58c3` after Python 3.11 checks run `46164963869` passed. The app now accepts explicit operator-supplied freshness limits for fixture, availability and recent-history evidence. No defaults are selected; missing limits still block readiness.
- Layer 7 issue [#834](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/834) records a provider-contract clarification: DataSportsAPI documents ratio `value` as successes and `total` as attempts; keys ending in `Percentage` instead expose a 0–100 share. The metric-specific denominator population remains unverified, as do official metric equivalence and upstream independence.

### In progress
- Engine PR [#909](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/909) tightens FPL availability freshness threshold validation to a non-negative integer or `None`. It rejects booleans, fractional seconds, strings and negative values. CI is pending on exact head `cc1a433e54d4e3a8f623fbed6db823b000c0c093`.
- Layer 7 remains in progress: 11 completed fixtures across eight competitions, 75 metric comparisons (63 exact, four rounded, eight conflicts), 145 scalar values (124 exact, eight rounded, 13 conflicts). No unqualified metric family is promoted.
- Layer 8 remains descriptive evidence only. The latest DataSportsAPI sample contains post-kickoff snapshots for 8/14 linked fixtures; only six are pre-kickoff. No player-impact score is authorized.

### Natural-collection boundary and next actions
- No natural Layer 4 collector was manually dispatched. Wait for its scheduled run and validate the artifact as a separate acceptance gate.
- Continue independent Layer 7 work using retained raw artifacts and official pages; preserve all conflicts and source-native fields.
- Continue Layer 8 source-contract, identity, timestamp and pre-kickoff validation. Do not call providers solely to manufacture sample size.
- App readiness remains read-only and fail-closed. The three freshness settings are optional and have no defaults; do not populate them until an explicit age policy is approved. Missing tactical scores, home/away rating, availability impact score, and other model components still block standard prediction.
- No canonical writes, source promotion, feature activation, training, prediction, ledger writes or model-weight changes were made in this checkpoint.


### Layer 8 — retained Liverpool pre-kickoff official comparison (28 November)
- The existing DataSportsAPI squad artifact #15248712565 was re-opened offline. Liverpool's retained squad response was retrieved at `2026-11-28T04:58:32.934948Z` for Everton v Liverpool, kickoff `2026-11-29T12:00:00Z` (31h 1m 27s pre-kickoff).
- Four listed injury objects (Hugo Ekitiké, Cody Gakpo, Ryan Gravenberch, Víctor Muñoz) were compared with Liverpool FC's 27 November official pre-match team news. All four broad status descriptions are corroborated; Gravenberch and Muñoz remain uncertainty categories, not exact one-to-one labels.
- Official team news reports no current Liverpool suspensions, corroborating the zero-entry observation for this single team/date only.
- Raw squad response SHA-256 `739590d666e3c0d190c84b676accd2cd39909e8c397b2168949f02c227bf2d15`; archive SHA-256 `38e4c9434c7335416e74e986b0fad2eeb35435de8c8627f23fe9cd704e5b4790`. Detailed evidence is in [the Markdown audit](verification/DATASPORTSAPI_LIVERPOOL_PREMATCH_AVAILABILITY_AUDIT_2026-11-28.md) and [machine-readable audit](../data/verification/datasportsapi_liverpool_prematch_availability_2026-11-28.json).
- This is one pre-kickoff team sample, not full feed qualification. Players without injury objects remain unknown/not reported, and provider source independence is not established. No impact score or feature activation.


## Superseding independent-work update — 28 November 2026, 16:50 UTC

- Replayed retained DataSportsAPI statistics artifact [run #46112318603](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46112318603), artifact #15250780488, offline. Archive SHA-256: `0fa7c493e854216ab593587a67de3116f8f00a3e3ff6ecaab06bddf10c8f9dcf`; all 12 raw response manifest hashes independently verified.
- New Layer 7 ratio-integrity audit covers 228 ratio observations, seven provider-native keys and 456 home/away side values. No invalid numerator/denominator bounds were found; all 456 percentage displays were parseable, with maximum arithmetic/display difference 0.5 percentage points. One `accurateCrosses` observation is `0/0` and remains a no-attempt case, not a 0% performance observation.
- Across six ratio keys with full-match and both-half data, 144/144 side-level numerator and denominator sums reconcile exactly. `finalThirdPhaseStatistic` is present only for `all`, so half-period additivity is not testable for it.
- Added offline replay script, synthetic regression tests, Markdown report and machine-readable evidence ledger in the proposed PR. This is arithmetic/period integrity only: metric-specific denominator populations, official equivalence and upstream independence remain unqualified. Layer 7 remains INCOMPLETE.
- No provider requests, canonical writes, source promotion, feature activation, training, prediction, ledger writes or model-weight changes occurred.


## Layer 6 — current official LALIGA table re-check (28 November 2026, 16:13 UTC)

- The current official LALIGA table reports AD Ceuta at 15 played / 5 points, matching the retained DataSportsAPI row; the earlier official 14-played comparison is stale relative to the current official page.
- The current official table reports Albacete at 15 played, 4 wins, 1 draw, 10 losses and 13 points. This matches the retained provider row's W/D/L/points, but does not reconstruct the exact table state at the provider retrieval time (`2026-11-27T07:01:40.547612Z`).
- The official Burgos–Albacete Matchday 15 page provides a matchday-scoped intermediate state (14 played, 4-1-9, 13 points). The official current table includes a later matchday. The official page still has no exact publisher as-of timestamp.
- This narrows the earlier apparent AD Ceuta and Albacete row conflicts to a historical as-of/scope reconciliation problem; no standings row is changed or promoted. Layer 6 remains partial until the historical state can be matched at the same instant or by a timestamped matchday snapshot.
- Evidence was recorded in engine issue [#891](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/891); official pages: https://www.laliga.com/en-US/laliga-hypermotion/standing ; https://www.laliga.com/en-US/match/temporada-2026-2027-laliga-hypermotion-granada-cf-ad-ceuta-fc-16 ; https://www.laliga.com/en-IN/match/temporada-2026-2027-laliga-hypermotion-burgos-cf-albacete-bp-15 .


## Layer 8 — additional official Napoli pre-kickoff comparison (28 November 2026)

- Re-opened retained DataSportsAPI squad artifact #15248712565 offline. The Napoli squad response for Sassuolo v Napoli (event `236700`, kickoff `2026-11-29T14:00:00Z`) was retrieved `2026-11-28T04:58:57.230041Z`, 33h 1m 2.77s before kickoff. Archive SHA-256 `38e4c9434c7335416e74e986b0fad2eeb35435de8c8627f23fe9cd704e5b4790`; raw squad SHA-256 `c4f0d8d6b3644676334a2459010fa0337b407f2c7868c030ac861bb88baad882`.
- SSC Napoli's official 28 November matchday call-up list contains 19 players. All 19 matched the retained 31-player provider roster and none had a provider injury object. Five provider-listed injury records (all `out`) were absent from the official call-up; seven additional players with no injury object were also absent. Absence does not establish injury, and a null injury object remains unknown/not reported.
- This is a second pre-kickoff official corroboration sample, from Serie A, alongside the Liverpool / Premier League sample. It does not establish provider upstream independence, complete team coverage, suspension completeness or a player-impact score. Detailed aggregate-only evidence: [Napoli audit](verification/DATASPORTSAPI_NAPOLI_PREMATCH_AVAILABILITY_AUDIT_2026-11-28.md) and [machine-readable audit](../data/verification/datasportsapi_napoli_prematch_availability_2026-11-28.json).
- No new provider requests, canonical writes, feature activation, training, prediction or model-weight changes occurred.


## Layer 7 — official Premier League ratio cross-check (28 November 2026)

- Compared retained DataSportsAPI Nottingham Forest v Chelsea statistics (event 235430, kickoff 2026-11-27T20:00:00Z) against the official Premier League match-centre: https://www.premierleague.com/en/match/2645313/nottingham-forest-vs-chelsea/stats .
- The retained provider raw payload was retrieved 2026-11-28T05:30:02.284779Z; SHA-256 57788d172ef0f20ba1379e43b4cfc68e33ce6490f7d78ed80c1c8c64346d16f1; archive #15250780488 SHA-256 0fa7c493e854216ab593587a67de3116f8f00a3e3ff6ecaab06bddf10c8f9dcf.
- Official match-centre observations support: accurate crosses attempts/rounded completion rates; long-pass attempts/rounded completion rates; tackles-won counts/rounded rates; exact total and successful dribble counts; aerial-duel won counts. Ground-duel won counts match only by deriving total duels won minus aerial-duel wins, subject to an explicit exhaustive-partition assumption. Ground/aerial attempt denominators are not published; finalThirdPhaseStatistic has no direct official equivalent on this page.
- This is one match only. The Premier League says its performance data is collected and analysed by Opta / Stats Perform, but DataSportsAPI upstream lineage is not established; source independence is not proven.
- Under the later project-owner rule reaffirmed 24–25 November, public accessibility grants blanket permission for private internal use. The TECHNICAL_TEST_ONLY label is descriptive and does not block private use. This audit did not perform bulk collection or retain the official page payload as a scope choice; public redistribution and commercial deployment remain separate.
- Detailed audit: [report](verification/DATASPORTSAPI_PREMIER_LEAGUE_RATIO_CROSSCHECK_2026-11-28.md) and [machine-readable evidence](../data/verification/datasportsapi_premier_league_ratio_crosscheck_2026-11-28.json).
- No canonical writes, source promotion, feature activation, training, prediction or model-weight changes. Layer 7 remains INCOMPLETE.


## Layer 6 — LALIGA Hypermotion historical standings reconstruction (28 November 2026)

- Replayed the retained DataSportsAPI Segunda División standings snapshot from workflow #45955383797 / artifact #15179070900 offline. The Segunda response was retrieved at 2026-11-27T07:01:40.547612Z; raw SHA-256 f7be0d8a23caf7db4b0babb61b417476a3333f03193d784f066f3726b0680d47; archive SHA-256 b549c4b19057f14c448191afc6ebe2601925cc24ad463862e037b1efc335e80b.
- Official LALIGA club-results pages reconstruct the state before that cutoff. Albacete's 15 league matches through 22 November are 4 wins, 1 draw, 10 losses, 13 points; the 12 November Copa del Rey fixture is excluded and the 28 November 4-0 league win is after the provider cutoff. AD Ceuta's 15 league matches through 23 November are 1 win, 2 draws, 12 losses, 5 points; the 29 October Copa del Rey fixture is excluded.
- Both reconstructed rows exactly match DataSportsAPI. The earlier Albacete 14-played / 4-2-9 / 14-point table predated its 22 November 1-0 loss to Burgos; the earlier AD Ceuta 14-played table predated its 23 November 2-3 loss to Almería. The prior three-row discrepancy set is resolved.
- Real Sociedad B and Albacete are tied on 13 points in the 15-match state. The official 22 August Albacete 1-2 Real Sociedad B result is consistent with the provider ranking Real Sociedad B above Albacete under RFEF Circular 84 Article 17.
- Detailed evidence: [as-of reconstruction report](verification/DATASPORTSAPI_LALIGA_STANDINGS_ASOF_RECONSTRUCTION_2026-11-28.md) and [machine-readable evidence](../data/verification/datasportsapi_laliga_standings_asof_reconstruction_2026-11-28.json). This reconstructs only the three disputed rows, not the full 22-team table; Layer 6 remains PARTIAL for broader competition coverage, provider lineage, tie-break metadata, deductions and postponement semantics.
- No provider request, canonical write, correction overlay, source promotion, model feature change, training, prediction or model-weight change occurred.


## Layer 8 — additional official Aberdeen pre-kickoff comparison (28 November 2026)

- Re-opened retained DataSportsAPI squad artifact #15248712565 offline for Aberdeen v Dundee (Scottish Premiership, event 657939, kickoff 2026-11-28T15:00:00Z). Provider response retrieved 2026-11-28T04:58:38.886191Z, 10h 1m 21.11s before kickoff. Archive SHA-256 38e4c9434c7335416e74e986b0fad2eeb35435de8c8627f23fe9cd704e5b4790; raw squad SHA-256 c9e3ddd4361e9b02725ec07d8f40a02567809952016b867603caa6224f4617b9.
- Aberdeen FC's official 27 November team update corroborates three of seven provider injury objects: one illness-related absence and two longer-term defensive absences with an expected return window of approximately two to three weeks. The other four provider injury objects are not assessed by that update; they remain unverified, not contradicted. Twenty-one players without injury objects remain unknown/not reported. Empty suspension entries remain unverified.
- This adds a third team-level official sample after Liverpool (Premier League) and Napoli (Serie A), and adds Scottish Premiership coverage. It does not establish provider upstream independence, complete coverage or a player-impact score. Detailed aggregate-only evidence: [Aberdeen audit](verification/DATASPORTSAPI_ABERDEEN_PREMATCH_AVAILABILITY_AUDIT_2026-11-28.md) and [machine-readable audit](../data/verification/datasportsapi_aberdeen_prematch_availability_2026-11-28.json).
- No new provider request, canonical write, source promotion, feature activation, training, prediction or model-weight change occurred. Layer 8 remains INCOMPLETE.


## Layer 8 — Wolves null-injury coverage mismatch (28 November 2026)

- Re-opened retained DataSportsAPI squad artifact #15248712565 offline for Lincoln City v Wolverhampton Wanderers (Championship, event 1221667, kickoff 2026-11-28T12:30:00Z). Provider response retrieved 2026-11-28T04:58:14.626296Z, 7h 31m 45.37s before kickoff. Archive SHA-256 38e4c943e8542166e74e986b0fad2eeb35435de8c8627f23fe9cd704e5b4790; raw squad SHA-256 c50769a20bf4933b8eeb79549796ecf5c1e13a4e108d347937bfe0ea2f778b8f.
- Provider roster: 28 players, one positive injury object (out), 27 null injury objects, zero suspension entries. Official Wolves pre-match news on 24 November says two long-term absentees remained out; its 27 November preview repeats that status. One provider positive injury record is corroborated; one of the 27 null-injury records belongs to the other officially identified long-term absentee. This is a concrete availability-coverage mismatch. The other 26 null records are not assessed.
- Official 14 October injury update corroborates the positive knee-injury record and a broad January return window; the exact provider expected-return date is not independently confirmed. The 28 November match report also confirms the unavailable player was not in the matchday squad.
- This sample shows that null injury is not equivalent to fit/available. Detailed aggregate-only evidence: [Wolves audit](verification/DATASPORTSAPI_WOLVES_NULL_INJURY_COVERAGE_AUDIT_2026-11-28.md) and [machine-readable audit](../data/verification/datasportsapi_wolves_null_injury_coverage_2026-11-28.json).
- No new provider request, canonical write, source promotion, feature activation, training, prediction or model-weight change occurred. Layer 8 remains INCOMPLETE.


## Layer 4 — Football Charts natural probe run 6 (28 November 2026)

- Natural scheduled run [#46120703887](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46120703887) completed successfully; artifact #15253072821, archive SHA-256 96b1bb43e89f8f2bd7227d706440a1cd934cea442f87e8627c725169c60d657d. All 15 raw payload hashes verified offline; all 15/15 requests succeeded; no duplicates or missing required fields.
- The run contains 248 unique fixtures, 138 in the next seven source-calendar dates, and a peak day of 53. **No day reaches 90 fixtures**, so the 90-unique-fixtures/day acceptance target remains unmet.
- Five of 20 target competitions remain absent (three UEFA competitions, FIFA World Cup, AFCON). The feed contains 240 provider model_predictions values; all remain excluded.
- Provider OpenAPI documents UTC dates/times; 248 provisional UTC values were derived under that contract, but empirical timezone verification remains pending. The raw API has no provider-native kickoff_utc field.
- There are 21 slug-date vs match_date discrepancies across Saudi Pro League (8), Segunda División (5), Ligue 2 (4) and Serie B (4). They remain unresolved; neither field is silently selected as authoritative.
- The previous natural probe had 221 fixtures / 130 in seven days / peak 57 / 14 slug-date mismatches. The latest run has 248 / 138 / peak 53 / 21 mismatches. Volume increased, but the daily target and data-quality gates remain open.
- The source remains QUARANTINE_ONLY. The free tier is personal/research only and cannot supply a public app feed; the provider requires a commercial plan for public apps. Detailed report: [natural-run audit](verification/FOOTBALL_CHARTS_NATURAL_PROBE_AUDIT_2026-11-28.md) and [machine-readable evidence](../data/verification/football_charts_natural_probe_audit_2026-11-28.json).
- No manual dispatch, provider calls by the audit, canonical writes, identity promotion, feature activation, training, prediction or model-weight changes occurred.


## Layer 4 — football-data.org free-tier source discovery (28 November 2026)

- One documented unauthenticated catalogue request to GET /v4/competitions returned 192 competitions. No fixture endpoint or API key was used.
- The current free-tier catalogue contains 12 competitions; 10 overlap the 20 OpenFooty targets, and 9 of those currently have active future schedules. The other free-tier active competition is Brazilian Série A; World Cup and European Championship seasons have ended.
- The 12 free-tier competitions and codes are: CL, PPL, PL, DED, BL1, FL1, SA, PD, ELC, BSA, WC and EC. Missing OpenFooty targets include Segunda, 2. Bundesliga, Serie B, Ligue 2, UEL, UECL, Scottish Premiership, Süper Lig, Saudi Pro League and AFCON.
- The v4 Match resource documents UTCDate, lifecycle statuses, dateFrom/dateTo and competition filters, and active-season match subresources include upcoming fixtures. Free tier has fixtures/results/tables, delayed schedules/scores and 10 requests/minute; it does not include lineups, squads or match statistics.
- Terms require one application/domain per API key, confidential key handling, visible attribution (“Football data provided by the Football-Data.org API”), and prohibit referencing data on the customer's site after cancellation. Terms last updated 1 June 2018; user-retained snapshot treatment and current public-app use require provider clarification before production.
- This is a strong complementary candidate, especially for UEFA Champions League coverage and UTC-stamped fixtures, but actual seven-day volume and contribution to the 90/day target are untested. The source remains DISCOVERED; catalogue-only technical check passed.
- Detailed discovery report: [football-data.org free-tier assessment](FOOTBALL_DATA_ORG_FREE_TIER_DISCOVERY_2026-11-28.md) and [machine-readable evidence](../data/verification/football_data_org_free_tier_discovery_2026-11-28.json).
- Next technical gate: a user-owned API key stored as a GitHub Actions secret, followed by one bounded 7-day fixture query across free-tier competitions, raw hash/provenance capture and official schedule reconciliation. Never put the key in code or chat.
