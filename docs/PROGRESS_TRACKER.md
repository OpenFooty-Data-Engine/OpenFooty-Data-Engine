# OpenFooty Data Engine — Progress Tracker

Last reconciled: 2026-11-17 (UTC; PRs #37–#39 merged; PR #39 tracker correction and post-merge CI run #216 verified)  
Repository: [Cyber-Ghorst/OpenFooty-Data-Engine](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine)

This tracker records implementation separately from verification. Statuses are evidence-based and must not be upgraded merely because code has been committed.

## Layer status

| Layer | Scope | Status | Current evidence / remaining acceptance work |
|---:|---|---|---|
| 1 | Project foundation | IMPLEMENTED | Python package, CLI, versioned CSV schemas, configuration, tests, and documentation exist. Confirm a clean install and manual CLI operation as part of production acceptance. |
| 2 | Public-source extraction and adapters | IN PROGRESS | OpenFootball public Git dataset adapter is parser-tested. OpenLigaDB documented no-key API adapter writes quarantined provider observations. Need independent-source qualification and repeated source validation; do not treat the two adapters as independent corroboration without evidence. |
| 3 | Competition discovery and coverage | IN PROGRESS | Eight OpenFootball 2026/27 domestic competitions are configured and parser-tested. OpenLigaDB's corrected 2026 catalogue showed target Premier League, La Liga, and Bundesliga coverage only; Serie A, Ligue 1, Eredivisie, and Primeira Liga shortcuts were absent in that probe. The 20-competition target is not met. |
| 4 | Fixture collection | IN PROGRESS | OpenFootball returned 2,916 fixture rows across eight competitions. OpenLigaDB probe observed 280 Premier League, 261 La Liga, and 225 Bundesliga future rows with explicit UTC kickoffs, but those remain provider observations, not canonical verified fixtures. Verify freshness and fixture changes. |
| 5 | Historical results | IN PROGRESS | OpenFootball returned 441 completed results, but all eight competitions' latest completed result was 2026-09-20 in the inspected 2026-11-17 snapshot; 447 past-dated fixtures lacked result rows. OpenLigaDB reported 100/109/81 finished-result rows for PL/La Liga/Bundesliga. Its 2026-08-10 announcement makes per-match `resultTypeKind` authoritative (`After90Minutes` for regulation-time scores); numeric `resultTypeID` alone is not reliable. Raw result JSON is preserved, but score accuracy and independent reconciliation remain unverified. |
| 6 | Standings and team performance | IMPLEMENTED | Provisional standings and team-performance CSVs are derived from completed results and audited. They are explicitly non-official and are only as current/reliable as their result inputs; do not use stale inputs as current prediction data. |
| 7 | Match statistics | BLOCKED | No eligible, provider-cleared broad current-season match-statistics source has passed rights and access review. Keep match-statistics datasets empty rather than importing restricted, estimated, or unclear-lineage data. |
| 8 | Player information | NOT STARTED | No player, squad, injury, suspension, or availability adapter has passed source qualification. |
| 9 | Identity and data verification | IN PROGRESS | Source-native IDs, provenance, hashes, structural integrity checks, and held/unverified observations are present. The first combined artifact was inspected. A full OpenLigaDB La Liga roster audit found four Dutch clubs, four missing official clubs, and 140/380 fixtures involving at least one foreign club. Broader team/fixture/kickoff/score reconciliation and an unresolved-identity workflow remain outstanding. |
| 10 | Automated collection | IN PROGRESS | Manual collection and repeatability are verified: M1 runs #44060793385 and #44079406971 succeeded; the repeat restored cache, skipped unchanged PL/La Liga/Bundesliga markers, retained all 1,066 observations byte-for-byte, wrote/updated zero observations, and uploaded artifact #14327160033. PR #33 merged as a five-minute schedule probe, but no `schedule`-event run appeared in the checked Actions history (204 runs checked). Its push-triggered smoke run #44104893970 passed and uploaded artifact #14338955174; that is not scheduled acceptance. The temporary probe has been removed in commit `d6dfbbe7`; normal daily 06:15 UTC and manual triggers remain. The repository was created at 07:31 UTC on 2026-11-17, after that day's 06:15 UTC schedule slot. The five-minute probe was active only briefly and GitHub did not emit a schedule event before it was removed. The next natural scheduled opportunity is 2026-11-18 at 06:15 UTC (09:15 East Africa Time); scheduled-trigger acceptance is still unverified. |
| 11 | Diagnostics and reporting | IN PROGRESS | Workflow artifacts preserve CSVs and audit output. Audit v4 now reports fixture-catalogue coverage separately from overall and past-result coverage, plus past/future fixture counts. Run-level source/competition outcome reporting and repeat-run reliability remain open. |
| 12 | Production readiness | IN PROGRESS | Unit tests, lint, live OpenFootball smoke checks, combined collection, and M1 repeatability have passed. OpenFootball freshness is unacceptable for current predictions; OpenLigaDB has confirmed La Liga roster contamination; independent reconciliation, coverage acceptance, scheduled-trigger acceptance (probe not observed), and end-to-end verification remain open. |

## Current source status

| Source | Data observed | Status | Permitted use now |
|---|---|---|---|
| OpenFootball (CC0/public-domain dataset family) | 2026/27 fixtures and completed results for 8 domestic competitions | `parser_tested`; freshness warning | Parser/structure testing and historical/fixture observations with explicit freshness caveats. Not validated/active for current predictions. |
| OpenLigaDB (ODbL 1.0 documented public API) | 2026 season catalogue and PL/La Liga/Bundesliga match payloads; provider-native IDs, result metadata, future kickoffs | `probe_only` / observations quarantined | Store provider-native observations separately. No canonical promotion, derived standings, training, or prediction use until independent reconciliation and repeated freshness checks pass. |
| Other candidate sources | Candidate screening only | `discovered`, `held`, or `excluded` as recorded in [docs/SOURCE_REGISTER.md](SOURCE_REGISTER.md) | No ingestion unless source-specific rights, lineage, access, and coverage gates pass. |

### First combined collection evidence

Actions run `44060793385` completed on `main` via manual dispatch and uploaded artifact `openfooty-csv-44060793385` (ID `14316714630`). It contained 2,916 OpenFootball fixtures, 441 results, 156 teams, and 1,066 quarantined OpenLigaDB observations. Repeat run `44079406971` completed successfully on `main`, restored cache `openligadb-state-44060793385`, skipped unchanged PL/La Liga/Bundesliga markers, retained all 1,066 provider observations byte-for-byte (SHA-256 `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`), wrote/updated zero observations, and uploaded artifact `14327160033`. M1 first-run and repeatability acceptance is PASSED. See [the full audit](COLLECTION_REPEATABILITY_AUDIT_2026-11-17.md).

### OpenFootball freshness finding

The 2026-11-17 combined artifact contained 2,916 fixtures and 441 completed results across eight competitions. The latest completed result in every competition was 2026-09-20 (58 days old), and 447 past-dated fixtures had no result row. Result rows cover 15.12% of all fixture rows and 49.66% of past-dated fixtures. The old audit `coverage_percent=100` represented fixture-catalogue coverage, not result completeness; audit v4 adds explicit result-coverage fields. Keep the source at `parser_tested`, not `validated` or `active`.

### OpenLigaDB La Liga roster failure

The first combined artifact contains 1,066 OpenLigaDB observations (PL 380, La Liga 380, Bundesliga 306). All 290 result-bearing observations preserve `HalfTime` and `After90Minutes` kinds, but every observation remains unverified. A full 20-team roster audit of `la1` against the official LALIGA EA SPORTS 2026/27 club register found four foreign clubs (AFC Ajax, AZ Alkmaar, Excelsior Rotterdam, SC Cambuur) and four missing official clubs (Athletic Club, Atlético de Madrid, CA Osasuna, FC Barcelona). After alias normalization, only 16/20 roster entries align; 140/380 `la1` fixtures involve at least one foreign club. Official roster: https://www.laliga.com/en-US/laliga-easports/clubs. The earlier ten-row sample is superseded and is not broad qualification evidence. No OpenLigaDB records are promoted.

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

9. **PR #39 — tracker reconciliation (MERGED):** corrected the escaped line break in the scheduled-trigger priority list and reconciled PR #38 merge evidence. Merged to `main` as `7201942a7505227105e508c78674bf7863fb8f33`; PR CI run #215 (`44111517343`) passed unit tests, lint, and live OpenFootball smoke test. Post-merge `main` run #216 (`44111661241`) also passed both jobs and uploaded live-source smoke artifact `openfooty-live-source-smoke-44111661241` (artifact ID `14340847178`). This was a push-triggered CI/smoke run, **not** the scheduled collection workflow and does not satisfy Layer 10 schedule acceptance.
8. **Scheduled-trigger acceptance:** the one-time probe and temporary five-minute probe produced no `schedule`-event run in the checked Actions history. The temporary probe was removed (commit `d6dfbbe7`) to avoid excess scheduled invocations; the normal daily 06:15 UTC schedule remains configured. Verify its next natural run before marking scheduled execution accepted.

## Milestone issues

- [Issue #3 — M1: Validate first live OpenFootball collection and CSV artifacts](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/3)
- [Issue #11 — M2: Qualify a genuinely independent, permitted no-key football data source](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/11)



### Additional M2 candidate — SportScore (held)

The 2026-11-17 screen found a documented no-key API and API-specific terms that permit caching and derived analytics, with a visible dofollow attribution link required for the free tier. However, the terms prohibit raw-response mirroring and bulk-dataset redistribution; the project-specific permission for private long-term CSV archival/model training is unclear. The free-tier terms expressly describe `/api/widget/`, while the API reference also lists `/api/v1/` routes. No coverage/freshness probe or result reconciliation has been performed. Keep SportScore at `discovered` / `held`; seek written clarification before any adapter or ingestion. See [SOURCE_REGISTER.md](SOURCE_REGISTER.md#sportscore-public-api--discovered-held-pending-scope-clarification-reviewed-2026-11-17).

## Status-change rule

For every layer status change, record the evidence: commit/PR, test or workflow run, artifact/report, source review, and remaining caveats. A layer becomes `COMPLETE` only after all acceptance criteria in [PROJECT_GUIDELINES.md](../PROJECT_GUIDELINES.md) and the original project specification are satisfied.
