# OpenFooty-Data-Engine — revised priorities, 27 November 2026

> **Owner authorization update — 30 November 2026:** The project owner explicitly authorized redistribution and commercial use for publicly accessible source data. Earlier project-side statements that public redistribution/commercial use required a later separate owner decision are superseded. Provider-published terms remain provenance metadata; technical access controls, credentials, account plans, quotas, rate limits and data-quality gates remain enforced.

## ESPN source replacement and collection reliability

- The seven-competition ESPN quarantine adapter already includes Bundesliga `ger.1` and UEFA Champions League `uefa.champions`. Official published-sample checks total 57/57 ordered pairings and 57/57 kickoff instants; Bundesliga 8/8 and UCL 9/9. These are bounded samples, not full-season or lifecycle qualification.
- Natural ESPN run [#45704665610](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45704665610) succeeded on Blacksmith with 49 requests, 72 fixtures and 72 unique event IDs. Its previous snapshot was five competitions, so the reported diff is cross-scope and is not accepted as a seven-competition baseline. The next natural run after the scope-aware fix must compare like-for-like seven-competition snapshots.
- The workflow artifact is retained for 90 days. Append-only publication to `diagnostics-reports` and robust lookup of the previous attempt-suffixed artifact are pending PR review/merge and later natural-run verification.
- Open-matchday is owner-directed `HELD` / switch `OFF`; no fixture CSV calls. Preserve retained snapshots and overlays; do not revisit Issue #115.
- Blacksmith has been observed on the natural ESPN runner, but the remaining Free quota is not visible from GitHub and requires dashboard confirmation. No paid CI plan, overage, upgrade or GitHub billing-zero claim is made.

## Latest verified snapshot

Scheduled qualification run: [#45939359065](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45939359065), artifact `15172465291`, retrieved 27 November 2026.

- DataSportsAPI: 45 requests, 8,274 provider records, 64 future target observations.
- Highlightly: 40 requests, 3,650 provider records, 150 future target observations; the run stopped at HTTP 429 without retry.
- football-data.org: 3 requests, 189 provider records, 90 future target observations.
- Total future target observations: **304**. These are provider observations, not unique fixtures.
- Strict reconciliation: 277 identity/time groups; 25 cross-provider groups; 252 source-only groups; zero kickoff conflicts.
- Competition activity: 14/20 target competitions had target observations; four had no target observations in this run window (UEFA Champions League, Europa League, Conference League and Türkiye Süper Lig); FIFA World Cup had no upcoming fixtures in the window; AFCON awaited the final draw/match schedule.

## Collection reliability and result-validation updates

### 1. Date-balanced provider pagination — merged PR #791

- DataSportsAPI and Highlightly now allocate each reserved upcoming/recent request window round-robin across dates before taking additional pages for high-volume dates.
- Reports now expose per-date request counts, record counts, completion state, pagination-incomplete dates and unqueried dates.
- Request caps, upcoming-first order, rate-limit spacing and no-retry behavior are unchanged.
- The next natural scheduled run must verify the new date distribution; no extra provider calls were made to force an early test.

### 2. Official completed-result audit — merged PR #792

- 30 unique official results across five competitions (six each: Premier League, Bundesliga, Serie A, La Liga and Scottish Premiership).
- 55 provider observations: 25 DataSportsAPI and 30 Highlightly.
- All selected provider observations matched ordered teams, exact UTC kickoff and official final score; zero score conflicts.
- DataSportsAPI was absent for five selected fixtures; these are missing observations, not score disagreements. Highlightly supplied all 30.
- Raw response filenames, request URLs, retrieval timestamps and SHA-256 values are preserved in `data/verification/official_provider_result_audit_2026-11-27.json.gz`; official source URLs are in `docs/verification/OFFICIAL_PROVIDER_RESULT_AUDIT_2026-11-27.md`.
- This is bounded sample evidence only; it does not establish upstream independence or promote either provider.

## Completed evidence milestones

### 1. Official fixture identity review — merged PR #784

- Official fixture register: **122** season-scoped event contexts, **255** provider observations and **363** provider-team aliases.
- Candidate review: **93** unique pairs across **68** official event contexts.
- The latest run contained 81 pair rows: 56 overlapped the previous review; 25 were new. All 25 new pairs received official context checks.
- Zero pending candidate pairs; zero automatic links; zero canonical team IDs assigned.
- This is evidence-only identity work, not automatic entity linking.

### 2. Official completed-result validation — merged PR #786

- Stratified sample: **30 completed fixtures for DataSportsAPI** and **30 for Highlightly**, across nine competitions.
- Official score agreement: 30/30 for each provider; 60 provider observations; zero score conflicts.
- The original 24-fixture audit is retained in run artifact 15172465291; the six-fixture expansion is stored in `data/verification/official_result_audit_expansion_datasports_highlightly_2026-11-27.json`.
- This is a sample, not a full provider accuracy audit and not evidence of upstream independence or data-use rights.

### 3. Source terms, upstream lineage and operational metadata — merged PR #788

- Merged PR #788 adds the source activity matrix separating discovery, technical testing, existing quarantined observations, new collection/retention, canonical ingestion, analytics, redistribution and model use.
- DataSportsAPI: reviewed public terms remain incomplete; record this as source context, not a private-use veto.
- Highlightly: reviewed terms describe API-access resale/proxying and competing-service restrictions; retain these as source context. Public accessibility remains the project's blanket private-use rule.
- football-data.org: published terms describe API-key use and attribution conditions; retain attribution/source terms as provenance context. They do not create a separate private-use permission gate under the project rule.
- Per-record/per-field upstream lineage remains NOT_ESTABLISHED for all three.
- Public accessibility supplies blanket permission for private internal use; source activity and model-readiness metadata are informational. Source switches gate new retrieval only. Record-level quality controls still determine which observations/features are usable. The scheduled workflow remains unchanged.

## Next priorities

1. **Broaden independent completed-result validation.** Expand provider-specific official score samples beyond the current 30-fixture/5-competition audit, measure missingness separately from score conflicts, and preserve raw response provenance.
2. **Implement Layers 6–8 data contracts.** The feature data quality specification defines standings/team performance, match statistics, player availability, freshness, provenance and missingness rules. Public accessibility remains blanket private-use permission; implementation must preserve record-level quality gates.
3. **Assess official sources and upstream lineage.** Verify public route availability, update cadence, exact metric definitions, source timestamps, coverage and upstream lineage. Source terms/activity labels are provenance context, not private-use permission vetoes.
4. **Measure 20-competition coverage using unique reconciled fixtures and field-level completeness.** Do not use provider row counts or an arbitrary minimum fixtures-per-day target as coverage evidence.
5. **Keep prediction gated.** No prediction-ready feature record is established by this work. Preserve all agreed weights; no missing-value imputation, silent window extension or weight renormalization.

## Layer status relevant to this update

| Layer | Current status |
|---|---|
| 6 — Standings and team performance | Not complete; data contract specified, implementation and record-level quality validation pending |
| 7 — Match statistics | Not complete; field-level definitions and coverage controls specified, collection/field-level validation pending |
| 8 — Player information | Not complete; official status and identity requirements specified, collection/field-level validation pending |
| 9 — Identity and verification | Partial; 122 official event contexts, no automatic canonical links |
| 10 — Automated collection | Daily scheduled qualification exists; source switches gate retrieval and record-level quality governs use |
| 11 — Diagnostics and reporting | Active; scheduled reports and provenance artifacts are generated |
| 12 — Production readiness | Not complete; lineage confidence, coverage and record-level feature-readiness gates remain |

No source promotion, canonical ingestion, model training, prediction activation or model-weight changes are authorized by these milestones.


---

## Superseding execution update — 27 November 2026, 08:10 UTC

This update supersedes the earlier Layer 6–8 status and priority ordering above.

### Newly merged evidence and reliability work

- **Official completed scores:** PRs [#786](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/786) and [#792](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/792) are merged. The provider-specific audit contains 30/30 official score matches for DataSportsAPI and 30/30 for Highlightly across nine competitions. A separate 30-fixture sample across five competitions has 55 provider observations (25 DataSportsAPI, 30 Highlightly); five missing DataSportsAPI observations are recorded as missingness, not score disagreements. These remain bounded samples and do not establish upstream independence.
- **Date-balanced pagination:** PR [#791](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/791) is merged. It round-robins each reserved upcoming/recent request window across dates before taking additional pages for high-volume dates. The 27 November qualification run [#45939359065](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45939359065) predates that correction, so the 28 November natural run is the first acceptance check for date distribution. Do not manually dispatch a provider run just to accelerate evidence.
- **Standings:** PR [#801](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/801) is merged. The 27 November DataSportsAPI snapshot contains 13 standings tables and 282 rows. Same-day official comparisons are 42/42 exact across Bundesliga (18/18), Serie A (20/20) and the current LaLiga top four (4/4). An older LaLiga full-table comparison is 20/20 but excluded from the same-day denominator. Two four-point arithmetic differences have explicit provider deduction notes. No other unexplained played/WDL/GD/points arithmetic conflict was found.
- **Match-statistics parser:** PR [#804](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/804) is merged. It handles the actual nested `periods[].groups[].items[]` schema and preserves source-native metric keys, names, kinds, periods, direction labels and home/away display/value/total objects. The retained raw artifact contains 1,433 metric items and 50 distinct keys across 11 fixtures; the original report incorrectly counted zero before this parser correction.
- **Official match-statistics check:** PR [#805](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/805) is merged. One Premier League match (Newcastle United 2–2 Arsenal) has 12/12 exact home/away scalar matches for `totalShots` and `shotsOnGoal` across first half, second half and derived full-match totals. This is one match and two metrics only.
- **Request-budget protection:** PR [#806](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/806) is merged. The standings/squad snapshot workflow now runs on its daily schedule or explicit manual dispatch, not every code/config push. The statistics workflow was similarly changed in PR #804. No additional provider calls were triggered by these code-only merges.

### Updated Layer 6–8 status

| Layer | Evidence now available | Status |
|---|---|---|
| 6 — Standings/team performance | 13 current-season tables, 282 rows, internal arithmetic/identity checks, 42 same-day official row comparisons | **Partial** — ten additional tables still need official comparison; currentness/as-of freshness and wider competition coverage remain open |
| 7 — Match statistics | 11 fixture responses; 1,433 metric items, 50 provider keys; one official fixture with two metric families checked 12/12 | **Partial** — broader official field validation and per-competition completeness remain open |
| 8 — Player information/availability | 14 sampled squads, 403 players, 34 listed injury objects (29 out, 5 dayToDay), one suspension | **Partial** — repeated timestamped snapshots, official pre-kickoff corroboration and player-to-team impact remain unvalidated; 369 players without a listed injury are NOT_REPORTED/UNKNOWN, not AVAILABLE |

### Revised next priorities

1. **Expand official match-statistics validation.** Build a stratified, provenance-backed sample across more fixtures and competitions. Validate source-native definitions and values for shots, shots on target, possession, passes, corners, xG and selected defensive fields. Preserve missing fields as missing; do not equate provider labels without evidence.
2. **Expand official standings validation.** Compare the remaining DataSportsAPI standings tables with same-day official tables, keeping older/stale official pages outside same-day denominators. Verify deductions and competition-specific ranking rules explicitly.
3. **Build player-availability timelines.** Repeat squad/FPL snapshots, preserve injury `updatedAt`, `since`, `expectedReturn` and suspension windows, and compare only with official pre-kickoff evidence. No player-importance/team-impact score until the history is validated.
4. **Accept date-balanced collection on the next natural run.** Inspect per-date requests, rows, pagination completion, unqueried dates, recent/upcoming allocation, raw hashes and lifecycle values. Keep the existing caps and no-retry rule.
5. **Measure the 20-competition feature matrix.** Report configured, observed, identity-valid, time-valid, officially checked and field-complete coverage separately. Do not use provider row totals or an arbitrary minimum fixture count as coverage evidence.
6. **Continue upstream lineage/source independence review.** Provider IDs, official score agreement and API labels do not prove independent upstream origin; keep that question separate from the project's private-use rule.
7. **Keep prediction gated.** No prediction-ready feature record is established. Preserve the agreed model weights and ten-match 60/40 recency split; no imputation, silent history-window extension, missing-component weight renormalization, training or prediction.

No source promotion, canonical ingestion, training or prediction activation follows from these samples.


## Superseding standings validation update — 27 November 2026, 08:15 UTC

Merged PR [#808](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/808) adds a 52-row DataSportsAPI standings comparison across three more competitions:

- 2. Bundesliga: **18/18 exact**.
- LaLiga Hypermotion: **19/22 exact**; three rows remain conflicts (Albacete BP, R. Sociedad B rank only, and AD Ceuta FC).
- UEFA Conference League: **12/12 exact** for the 12 positions visible in the official table snapshot; the other 24 rows were not compared.

The official table pages did not expose exact as-of timestamps. The direct Bundesliga 2 page rendering was stale, so the current official search-indexed table snapshot was used. The three LaLiga Hypermotion conflicts are preserved without correction pending timestamped adjudication. The machine-readable evidence is in `data/verification/datasportsapi_standings_official_expansion_2026-11-27.json`.

This expands Layer 6 evidence beyond the 42 same-day official comparisons recorded in PR #801. Keep the two evidence sets separate because the newer 52-row comparison does not have publisher-exposed as-of timestamps. The 27 November feature snapshot still has no source-published standings as-of timestamp.

### Revised Layer 6 follow-up

1. Obtain timestamped official table evidence for the three LaLiga Hypermotion conflicts; do not resolve them by provider preference or by silently overwriting raw rows.
2. Extend official comparisons to the remaining current-season tables, especially Championship, Ligue 1, Serie B, Scottish Premiership and Saudi Pro League.
3. Expand UEFA competition table validation beyond the 12 Conference League positions currently visible in the official snapshot.
4. Preserve the distinction between table-row arithmetic consistency, official row agreement, source freshness and provider upstream independence.


## Additional standings validation update — 27 November 2026, 10:45 UTC

Merged evidence PR [#812](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/812) adds 18/18 exact sampled rows across two more competitions: Scottish Premiership 12/12 for position/played/GD/points and Saudi Pro League top six 6/6 for position/points/played/W-D-L/GD. The SPFL table was explicitly updated 25 November 21:51 UTC, so it is a recent pre-snapshot comparison, not same-day timestamp-locked. The Saudi page's as-of time is unknown and only six of 18 teams were exposed. Keep these denominators separate from timestamp-locked audits.


## Superseding Layer 6–7 execution update — 27 November 2026, 10:25 UTC

### Layer 6 — standings

- PR [#812](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/812) is merged: 18/18 sampled rows exact across Scottish Premiership (12/12 for position/played/GD/points) and Saudi Pro League (6/6 for position/points/played/W-D-L/GD).
- The SPFL official table was updated 25 November 21:51 UTC; this is recent but not same-day timestamp-locked. The Saudi official page exposes only six of 18 teams and no as-of timestamp.
- Keep this separate from the 42/42 same-day comparisons and the 49/52 additional comparisons with unexposed official as-of timestamps. The three LaLiga Hypermotion conflicts remain unresolved.

### Layer 7 — raw field coverage and official comparisons

- PR [#814](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/814) is merged. Re-parsing the 11 retained raw responses yields 1,433 metric items, 50 source-native keys, 21 groups per fixture across three periods, and 11/11 verified raw SHA-256 hashes. Each item has non-null home and away values in this bounded sample. The old report's zero-entry summary is retained as historical evidence; the new audit is a separate correction/accounting overlay.
- PR [#815](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/815) is merged. Two additional official match-statistics checks cover LALIGA Real Madrid–Celta (12/12 scalar values match across six metric families, with explicit rounding for possession) and Lega Serie A Napoli–Torino (8/14 match; six conflicts in possession, xG and total shots).
- Including the earlier Newcastle–Arsenal check, the current official sample is three fixtures across three competitions: 40 scalar comparisons, 34 matching and six conflicting. Conflicts remain visible; no provider values were overwritten.
- Raw field presence is not the same as metric accuracy or prediction readiness. Layer 7 remains partial.

### Immediate next priorities

1. Inspect the next natural 28 November date-balanced provider qualification run. Verify per-date allocation, pagination completeness, unqueried dates, recent/upcoming split, raw hashes and lifecycle values. Do not manually dispatch to accelerate evidence.
2. Expand official match-statistics validation across more competitions and metric families; adjudicate the six Serie A conflicts only with documented metric-definition/source evidence.
3. Obtain timestamped official evidence for the three LaLiga Hypermotion standings conflicts and expand the remaining current-season tables.
4. Build repeated player-availability timelines; retain unknowns as unknown and validate only with timestamped pre-kickoff official evidence.
5. Refresh the 20-competition feature matrix with separate denominators for configured, observed, identity-valid, time-valid, official-verified and field-complete records.
6. Keep upstream lineage and provider independence separate from score/metric agreement. Preserve all agreed model weights and the 10-match 60/40 form split; prediction remains gated.

No canonical source promotion, feature activation, training, prediction or model-weight change follows from these audits.


## Superseding evidence update — 27 November 2026, 10:30 UTC

### Layer 6 — UEFA Europa League standings

- PR [#817](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/817) is merged. UEFA's 26 November official league-phase table matches the DataSportsAPI 27 November snapshot for the top eight and bottom twelve rows: 20/20 rows and 180/180 values exact across position, played, W/D/L, goals for/against, goal difference and points.
- The middle 16 of 36 rows were not compared. The official table is one day older than the provider snapshot, so this is a recent partial-table check, not a same-instant full-table certification.

### Layer 7 — xG comparability

- PR [#819](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/819) is merged. Bundesliga's official xGoals for Schalke–Stuttgart are 1.45–1.42, while DataSportsAPI expectedGoals are 1.83–2.46. The model definitions are not established as equivalent. This is recorded as an unresolved model-method difference, not an adjudicated provider error.
- Do not combine or calibrate xG across providers until methodology, shot inputs and definitions are known. The earlier 34/40 field-level match count remains the exact-match tally for the three directly comparable fixtures; the xG comparison is outside that denominator.

### Layer 8 — player availability

- PR [#818](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/818) is merged. One snapshot covers 14 teams across 14 competitions and 403 unique provider player IDs. It contains 34 injury records (29 out, five dayToDay) and one suspension.
- All 34 injury records have since, expected-return and updatedAt values, but 17 updates are older than seven days and six older than fourteen days; oldest is 78.46 days. The 369 players without an injury object are unknown/not reported, not available.
- No repeated snapshots, official pre-kickoff validation or player-impact scoring are established. Layer 8 remains partial.

### Next execution order

1. Verify the 28 November natural date-balanced provider run and repaired statistics/feature-snapshot workflows; no manual provider dispatch or quota override.
2. Extend official standings validation to additional active competitions, ensuring the provider and official table refer to compatible as-of times and full/partial row scopes.
3. Expand official match-statistics comparisons and document metric-definition differences, especially xG.
4. Collect repeated player-availability snapshots, measure changes, and corroborate status with official pre-kickoff sources. Unknown and stale values stay explicit.
5. Continue provider upstream-lineage/independence evidence and chronological model evaluation; no prediction activation or weight changes.


## Superseding completed-result validation update — 27 November 2026, 10:35 UTC

[PR #822](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/822) is merged. The same 30 official fixtures across Premier League, Bundesliga, Serie B, La Liga and Scottish Premiership were checked against DataSportsAPI and Highlightly:
- DataSportsAPI: 30/30 exact official score pairs, zero conflicts.
- Highlightly: 30/30 exact official score pairs, zero conflicts.
- 60 provider observations across 30 official fixtures; both providers have explicit final lifecycle states in the sampled rows.
- Official UTC kickoff was not verified for every league source; this is a score-validation sample, not full schedule validation.

The source capability matrix now records this sample separately for each provider. Both remain quarantined; the per-record/per-match upstream lineage and provider independence gates remain unresolved. The earlier football-data.org 30/30 sample remains separate.


---

## Superseding execution checkpoint — 27 November 2026, 11:46 UTC

This checkpoint supersedes the earlier status statements above where they say the DataSportsAPI/Highlightly official result sample is still below 30, or omit the later Layer 6 and reliability merges.

### Completed since the 10:35 UTC checkpoint

- **Provider score validation — PRs #822 and #823 merged.** A 30-fixture official sample across Premier League, Bundesliga, Serie B, La Liga and Scottish Premiership produced 30/30 exact score matches for DataSportsAPI and 30/30 for Highlightly, with explicit final lifecycle states in the selected observations. This is a bounded sample, not full-season accuracy or upstream-independence proof. The earlier nine-competition sample remains a separate audit; do not add sample denominators without checking overlap.
- **Standings — PRs #824, #825 and #826 merged.** Serie B: 20/20 rows and 180/180 field values exact against Lega B. Serie A: 20/20 and 180/180 exact against the official Italian-language Lega Serie A table; differing English-language variants are recorded separately. LALIGA EA SPORTS: 20/20 and 180/180 exact against the official Spanish-language main table; differing locale/parameter variants remain visible. These official pages do not expose exact as-of timestamps, so these are full-table comparisons, not timestamp-locked currentness certification.
- **ESPN reliability — PR #798 merged** as `1078b3d3d80316b7880726d34299acf69cc779d5`. It adds scope-safe snapshot diffs, duplicate-ID/natural-key guards, attempt-suffixed previous-artifact discovery and append-only natural-run diagnostics publication. Its test/lint workflow passed. Open-Matchday remains retrieval-switch OFF; historical evidence is retained.

### 27 November provider qualification run — verified artifact

Natural scheduled run [#45939359065](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45939359065), artifact `15172465291`, generated 04:25:44 UTC:

| Provider | Requests | Records | Upcoming target observations | Pagination / stop |
|---|---:|---:|---:|---|
| DataSportsAPI | 45 | 8,274 | 64 | Local request cap; 28 Nov incomplete |
| Highlightly | 40 | 3,650 | 150 | HTTP 429 stop without retry; 22 Nov incomplete |
| football-data.org | 3 | 189 | 90 | No truncation reported |

- 304 upcoming target observations are provider observations, not unique fixtures.
- Strict upcoming reconciliation: 277 identity/time groups; 25 cross-provider groups; 252 source-only groups; zero exact kickoff-conflict groups.
- Target recent rows: DataSportsAPI 75 (66 explicitly finished with scores; nine postponed), Highlightly 105 explicitly finished with scores, football-data.org 99 `FINISHED`.
- These observations remain quarantined. No source promotion, canonical ingestion or model activation follows from the run.
- The 27 November run predates the date-balanced pagination correction in PR #791. The first acceptance test is the **28 November natural scheduled run**; do not manually dispatch or exceed request budgets.

### Revised immediate execution order

1. **28 November natural-run acceptance:** verify date-balanced allocation, recent/upcoming request split, unqueried dates, pagination completion, raw hashes, lifecycle evidence and diagnostics publication. No manual provider dispatch.
2. **Layer 7 official statistics validation:** expand beyond three fixtures/three competitions and 40 scalar comparisons (34 matches, six conflicts). Preserve metric-definition differences; do not treat xG values as equivalent without methodology evidence. Adjudicate the six Napoli–Torino conflicts only where official/provider definitions and time scope are demonstrably comparable.
3. **Layer 6 remaining standings:** expand official comparisons beyond the current samples; obtain timestamped evidence for the three LaLiga Hypermotion conflicts. Keep full-table, partial-table, same-day and undated comparisons in separate denominators.
4. **Layer 8 repeated availability:** collect repeated timestamped squad/availability snapshots through the existing scheduled workflow; corroborate only with official pre-kickoff evidence. Missing injury objects remain unknown, and stale records remain stale. No player-impact score yet.
5. **20-competition feature matrix:** distinguish configured, observed, identity-valid, time-valid, officially checked and field-complete coverage. Never substitute provider row counts for reconciled fixtures.
6. **Lineage and independence:** per-record/per-field upstream lineage remains unestablished for the three providers. Do not count cross-provider agreement as independent upstream corroboration.
7. **Prediction gate:** preserve the agreed weights and 10-match latest-five 60% / preceding-five 40% split. No imputation, silent history extension, missing-component renormalization, training or prediction until the selected stored future fixture has a fully qualified feature record and chronological evaluation evidence.

No source promotion, canonical ingestion, feature activation, training, prediction or model-weight change is authorized by this checkpoint.


## Additional Layer 6 evidence — Premier League partial table, 27 November 2026

A bounded official Premier League Matchweek 11 table excerpt exposes positions 1–11 and position/played/goal-difference/points. DataSportsAPI matches all 11 positions and 44 scalar values. Positions 12–20 and wins/draws/losses/goals-for/goals-against were not compared; the official page has no exact as-of timestamp. This is a partial, undated official comparison only, not full-table or timestamp-locked certification. See [audit](verification/DATASPORTSAPI_PREMIER_LEAGUE_STANDINGS_PARTIAL_2026-11-27.md).


## Superseding Layer 6 Premier League evidence — 27 November 2026

The initial top-11 Premier League standings check has been expanded using the same official Matchweek 11 reporting page, which exposes all 20 rows. The DataSportsAPI table matches 20/20 positions and 80/80 values across position, played, goal difference and points. The official page does not expose an exact as-of timestamp, and W/D/L and GF/GA were not visible in the excerpt. This is a full-table field-limited comparison, not a timestamp-locked certification. See [full audit](verification/DATASPORTSAPI_PREMIER_LEAGUE_STANDINGS_FULL_2026-11-27.md).


## Layer 7 addendum — official FPL match totals, 27 November 2026

The official Fantasy Premier League match-detail page independently cross-checks two additional Newcastle United–Arsenal match totals against DataSportsAPI: six yellow cards and three goalkeeper saves. These are total-only comparisons; home/away allocation is not inferred from the player list. The addendum remains separate from the prior scalar denominator until a consolidated de-duplicated audit is prepared. See [audit](verification/DATASPORTSAPI_NEWCASTLE_ARSENAL_FPL_STATISTICS_ADDENDUM_2026-11-27.md).


## Layer 7 — St. Pauli/Bochum official card audit, 27 November 2026

The official Bundesliga timeline lists five yellow cards for St. Pauli–Bochum. The DataSportsAPI match total is five, but team split differs: provider 3–2 vs official 4–1. Record one exact match-total value and two team-split conflicts; do not overwrite the raw values. Official Bundesliga xGoals and provider expectedGoals are not treated as comparable without methodology evidence. See [audit](verification/DATASPORTSAPI_ST_PAULI_BOCHUM_YELLOW_CARD_AUDIT_2026-11-27.md).
