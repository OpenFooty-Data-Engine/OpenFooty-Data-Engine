# Revised fixture coverage priorities — 26 November 2026

## Governing fixture-volume rule

The former requirement to collect at least 90 fixtures per day is retired. Competition calendars determine fixture availability. OpenFooty collects only fixtures that are genuinely published and accessible within each source's supported date window; it must not widen requests, exceed rate limits, or manufacture a volume target.

The 20-competition inventory remains the coverage objective. Coverage reporting distinguishes:
- configured target competitions (20);
- provider catalogue presence;
- current-window activity;
- provider observations and source contribution;
- identity-valid and time-valid observations;
- independent official fixture/result verification;
- inactive or not-yet-published competitions.

Fixture counts are descriptive, never acceptance thresholds. Never sum provider observations and call them unique fixtures. Cross-provider matching uses competition identity, ordered home/away identity and UTC kickoff; ambiguous rows remain unresolved.

## Latest region-qualified provider snapshot — run #45877780398

[GitHub Actions run #45877780398](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45877780398), artifact ID 15145726727, generated 2026-11-26T18:45:33.249062Z.

- DataSportsAPI: 45 requests, 8,430 records, 13 target competitions, 115 future target observations; stopped at the local request cap.
- Highlightly: 10 requests, 800 records, 12 target competitions, 64 future target observations; stopped on HTTP 429 without retry.
- football-data.org: three requests, 175 records, nine target competitions with observations, 89 future target observations.
- Broad future target total: 268 provider observations across 15/20 mapped target competitions. These are observations, not deduplicated unique fixtures.
- Provider independence remains unestablished. Reviewed public materials do not document per-record upstream lineage for any of the three providers.
- All provider observations remain quarantined. No canonical ingestion, source promotion, training, scoring or prediction was authorized.

The earlier run #45863010777 remains preserved as a historical snapshot; it is not the current qualification baseline.

## Current official fixture evidence

Five official fixture audits now cover **110 unique fixtures across 16 of the 20 target competitions**, with **217 provider observations** and no exact kickoff conflicts in the audited samples:

1. Original sample: 30 fixtures across Premier League, Championship, Bundesliga, Serie A and La Liga.
2. Expansion 1: 30 fixtures across 2. Bundesliga, Segunda División, Ligue 1, Scottish Premiership and Primeira Liga.
3. Expansion 2: 30 fixtures across Serie B, UEFA Europa League, UEFA Conference League, Eredivisie and Saudi Pro League.
4. Türkiye supplement: six TFF fixtures for Süper Lig.
5. Final candidate-resolution sample: 14 fixtures across Bundesliga, Championship, La Liga, Ligue 1, Premier League and Serie A; 31 provider observations; zero kickoff conflicts.

The season-scoped alias register now contains 110 official event contexts and 343 provider-team aliases across those 16 competitions:
- DataSportsAPI: 145 aliases
- Highlightly: 92 aliases
- football-data.org: 106 aliases

The register records 218 provider observations in total, including one legacy observation from an earlier five-event review. It is evidence-only and is not consumed by the reconciliation engine.

The 68 conservative manual alias candidates have now all been checked against the official event contexts:
- 68 pairs have matching official context across 51 unique fixtures.
- 0 pairs remain pending official evidence.
- No automatic links, merges or canonical IDs were created.

The full candidate-level status is preserved in [manual_alias_candidate_review_2026-11-26.json](../data/identity/manual_alias_candidate_review_2026-11-26.json). The final 17 pairs were supported by [official fixture audit expansion 3](../data/verification/official_fixture_audit_expansion_3_2026-11-27.json).

## All 20 competition activity states

The retained seven-day snapshot has an official activity explanation for every target:

- **16 competitions** had fixtures inside the capture window and have official fixture samples.
- **4 competitions** had no fixture inside the capture window:
  - Ligue 2: next matchday begins 4 December, just beyond the window.
  - UEFA Champions League: Matchday 5 concluded 24–25 November; Matchday 6 is 8–9 December.
  - FIFA World Cup: 2026 tournament concluded 19 July.
  - Africa Cup of Nations: next qualifiers are 22–30 March 2027; finals are 19 June–17 July 2027.

These are activity-window statuses, not claims of permanent provider non-coverage. See [remaining target competition activity review](REMAINING_TARGET_COMPETITION_ACTIVITY_2026-11-26.md).

## Revised execution priorities

1. **Validate the next natural provider snapshot and recent results.** The daily qualification workflow runs at 03:17 UTC. [PR #778](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/778) reserves 30 upcoming and 15 recent requests within each unchanged 45-request DataSportsAPI/Highlightly cap. Inspect per-window request counts, recent completed-result rows, pagination-incomplete dates and freshness. Do not manually dispatch another provider run merely to accelerate the evidence.
2. **Independently validate DataSportsAPI and Highlightly completed scores.** The existing 30-result official sample contains football-data.org observations only. Build new provider-specific official samples from the recent window; preserve exact provider event IDs, score/status fields, raw hashes and official result URLs. No historical-score accuracy claim until this passes.
3. **Resolve the remaining 42 manual alias candidates.** Use official event evidence, exact competition/season, ordered team context and UTC kickoff. Do not use similarity scores alone to link identities. Preserve unresolved and ambiguous candidates.
4. **Establish upstream lineage and source independence.** Seek written public documentation or user-authorized provider clarification about upstream feeds and per-record provenance. Do not count aggregators/mirrors as independent without evidence. Do not contact providers without authorization.
5. **Refresh the 20-competition activity matrix on every natural run.** Preserve the distinction between active, inactive, not-yet-published, missing provider observations and mapping gaps. Do not invent fixtures for the four currently inactive targets.
6. **Complete current-season standings and team-performance coverage.** Validate standings, recent form, goals and home/away records by competition and date, with source freshness and explicit missingness.
7. **Expand match-statistics coverage.** Measure field-level completeness by competition, provider and fixture; preserve nulls and source-level conflicts.
8. **Player availability.** Validate timestamped pre-kickoff injury/suspension/lineup history before estimating team-level impact.
9. **Production automation and diagnostics.** Verify scheduled run completion, artifact publication, recovery behavior, source switches, pagination gaps, request-window counts and timestamped reports.
10. **Prediction integration remains gated.** Run only after the user searches/selects a stored future fixture and all required features pass identity, chronology, completeness, provenance and calibration gates. Preserve the agreed weights and ten-match 60/40 recency split; no imputation or weight renormalization.

## Explicit boundaries

- The target remains the 20 competitions in config/target_competitions.toml.
- No minimum number of fixtures is required per day, week or competition.
- OpenScores is not a future-fixture discovery source.
- OpenLigaDB remains retired for new collection; historical raw evidence is retained.
- Source observations stay quarantined until established quality, rights and reconciliation gates pass.
- Public accessibility remains the owner's rule for private internal use, while technical access controls and rate limits must still be respected. Public redistribution/commercial deployment is separate.
- No paid API, paid trial, card entry or quota override was used for the work summarized here.


---

## Superseding execution update — 27 November 2026

This section supersedes earlier status statements above where they conflict.

### Verified updates

- PRs #780, #781 and #782 are merged. The 2026/27 official-context alias register now contains 110 official event contexts across 16 target competitions and 343 provider-team aliases. All 68 manual alias candidate pairs have official event context across 51 fixtures; zero remain pending. This remains evidence-only: no automatic canonical links or merges.
- The 27 November natural free-tier provider qualification run [#45939359065](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45939359065) completed successfully and published artifact 15172465291. It used the existing bounded provider workflow; no extra fixture-provider calls were made.
- PR #791 added date-balanced pagination. PR #792 added a 30-match official completed-result audit with 55 provider observations (25 DataSportsAPI and 30 Highlightly), zero score conflicts, and five absent DataSportsAPI observations explicitly counted as missing coverage. This is separate from the earlier 30-result football-data.org sample.
- PR #793 aligned the feature data contracts with the blanket private-use policy. PR #794 documented the tactical compatibility formula validation; the candidate is inconclusive and no compatibility score is emitted.
- The retained 11footy EPL archive supports an internal Layers 6–8 coverage audit: 960 standings rows across 48 snapshots; 960 complete feed-layer team-stat rows across 480 matches; 11,885 tracked shots across 468 matches; and 19,189 player-match-stat rows across 480 matches. These are one-source archive observations, not official validation.
- The 323 11footy absence rows are all unknown/inferred from one source and are not accepted as injury/suspension ground truth. The FPL archive has two snapshots and 674 unique player IDs; 283/674 records in the latest snapshot lack news timestamps.
- PR #795 added a bounded DataSportsAPI standings/squad snapshot workflow (40 calls maximum, 6.1-second spacing, no retries on 401/403/429). Its first run stopped after one HTTP 400 because the league-ID mapping was reversed; no standings or squad calls were sent. [PR #796](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/796) corrects this and adds a regression test. Do not count feature snapshots as collected until the corrected run artifact is inspected.

### Updated execution priorities

1. **Fix and verify DataSportsAPI feature snapshots.** Merge #796 only after CI passes; inspect the corrected natural push-triggered artifact for 2026/27 season IDs, standings source/group metadata, squad injury/suspension fields, response hashes and rate-limit headers. The feature cap is 40; combined conservative daily budget is 85 with the existing 45-call fixture qualification.
2. **Officially validate standings.** Compare representative final and in-season tables with official competition tables, preserving group/tie-break rules and exact snapshot dates.
3. **Officially validate match statistics.** Sample completed fixtures across competitions and compare each field to official match reports. Do not treat the existing score-only audits as statistics validation.
4. **Build a reliable availability timeline.** Continue timestamped FPL snapshots for the Premier League and DataSportsAPI squad snapshots for mapped competitions. Null injury fields are not fitness clearances; inferred absence rows are not injury labels. No team-impact score until pre-kickoff history and official evidence support it.
5. **Expand current-season feature coverage.** Measure standings, team performance, match statistics and player performance by competition, provider, date and field. Keep nulls and provider layers separate.
6. **Continue source independence and lineage review.** No provider is considered independent until upstream origins are evidenced. Provider contact still requires owner authorization.
7. **Keep model integration gated.** Tactical compatibility remains inconclusive; player availability impact is not ready. Preserve all agreed weights and the ten-match latest-five 60% / preceding-five 40% split. No imputation or missing-component weight renormalization.

### Governing private-use policy

Public accessibility = blanket permission for private internal discovery, collection, retention, canonical ingestion, analytics, research, training, evaluation and prediction. Source activity/rights metadata is informational; source ON/OFF switches gate new retrieval only. Record-level quality gates determine feature readiness. Public redistribution, resale, sublicensing and commercial deployment remain separate. Technical access controls and rate limits must still be respected.


---

## Superseding execution update — 27 November 2026, 07:15 UTC

- **DataSportsAPI standings/squads:** corrected feature collector run [#45955383797](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45955383797) completed 40 calls: 13 seasons, 13 standings and 14 sampled squads. It captured 403 players, 34 listed injuries and one suspension entry. Injury timestamps range from fresh to older than 30 days; no quota headers were returned. These are provider observations, not full team coverage.
- **Official standings validation:** same-day official comparisons matched Bundesliga 18/18 and Serie A 20/20 rows exactly; LaLiga's current page matched the top four (4/4). Total 42/42 same-day rows, zero conflicts. A full 20-row LaLiga page crawled three days earlier also matched but is excluded from the same-day denominator. See [official standings audit](DATASPORTSAPI_STANDINGS_OFFICIAL_AUDIT_2026-11-27.md).
- **Fixture statistics collector:** PR #799 added a collector that downloads the latest successful scheduled qualification artifact and selects 11 recent finished, scored fixtures across 11 target competitions. Its first run [#45956486656](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45956486656) skipped because the script omitted environment-key loading; it sent zero provider calls. [PR #800](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/800) fixes this and adds a regression test.
- **Request budget:** scheduled caps are 45 fixture qualification + 40 standings/squad + up to 12 fixture statistics = 97 calls/day, below the conservative prior 100/day reference. On 27 November the first invalid league-name request adds one, so the maximum if all 11 statistics calls run is 97 total provider calls for the day (45 + 1 + 40 + 11).

### Updated priorities

1. **Complete the fixture-statistics collection fix.** Merge #800 only after CI passes; inspect the corrected 11-fixture artifact, field coverage and raw hashes.
2. **Expand official standings validation** from the current 42 same-day rows across three competitions to the remaining ten DataSportsAPI tables.
3. **Officially validate match statistics** field-by-field on the completed fixtures selected by the new Layer 7 collector. Preserve source-native names and values; do not infer missing values as zero.
4. **Build repeated availability timelines.** Repeat squad snapshots and FPL snapshots; validate injury freshness and pre-kickoff chronology. One-team-per-competition snapshots are not full coverage; inferred absence rows remain unlabelled.
5. **Expand standings/team performance/player statistics coverage** across the 20 targets, reporting per-competition and per-field missingness.
6. **Continue upstream lineage and source independence review.** Provider upstream labels do not establish per-record origin.
7. **Keep prediction integration gated.** No model-weight changes, imputation, missing-component weight renormalization, scoring, training or prediction until all required feature and calibration gates pass.

Public accessibility remains blanket permission for private internal use; activity/rights metadata is informational, while technical access controls and rate limits must be respected. Record-level quality determines model readiness.
