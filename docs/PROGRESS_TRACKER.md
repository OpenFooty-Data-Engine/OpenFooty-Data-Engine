# OpenFooty Data Engine — Progress Tracker

Last reconciled: 2026-11-18 (UTC; PRs #112, #113, #114 and #116 merged; initial official score spot-checks completed; full reconciliation pending)  
Repository: [Cyber-Ghorst/OpenFooty-Data-Engine](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine)

This tracker records implementation separately from verification. Statuses are evidence-based and must not be upgraded merely because code has been committed.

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

## Layer status

| Layer | Scope | Status | Current evidence / remaining acceptance work |
|---:|---|---|---|
| 1 | Project foundation | IMPLEMENTED | Python package, CLI, versioned CSV schemas, configuration, tests, and documentation exist. Confirm a clean install and manual CLI operation as part of production acceptance. |
| 2 | Public-source extraction and adapters | IN PROGRESS | OpenFootball JSON and Football.TXT public Git adapters are parser-tested. The new Football.TXT collector is quarantine-only; five files parse 1,422 fixtures but fail the 14-day freshness gate. OpenLigaDB documented no-key API adapter writes quarantined provider observations. Need independent-source qualification and repeated source validation; do not treat the two adapters as independent corroboration without evidence. |
| 3 | Competition discovery and coverage | IN PROGRESS | Eight OpenFootball 2026/27 domestic JSON competitions are configured; Scotland and Türkiye add two current-season text candidates, giving 10/20 unique target files but not prediction readiness. OpenLigaDB's corrected 2026 catalogue showed target Premier League, La Liga, and Bundesliga coverage only; Serie A, Ligue 1, Eredivisie, and Primeira Liga shortcuts were absent in that probe. The 20-competition target is not met. |
| 4 | Fixture collection | IN PROGRESS | OpenFootball returned 2,916 fixture rows across eight competitions. OpenLigaDB probe observed 280 Premier League, 261 La Liga, and 225 Bundesliga future rows with explicit UTC kickoffs, but those remain provider observations, not canonical verified fixtures. Verify freshness and fixture changes. |
| 5 | Historical results | IN PROGRESS | OpenFootball returned 441 completed results, but all eight competitions' latest completed result was 2026-09-20 in the inspected 2026-11-17 snapshot; 447 past-dated fixtures lacked result rows. OpenLigaDB reported 100/109/81 finished-result rows for PL/La Liga/Bundesliga. Its 2026-08-10 announcement makes per-match `resultTypeKind` authoritative (`After90Minutes` for regulation-time scores); numeric `resultTypeID` alone is not reliable. Raw result JSON is preserved, but score accuracy and independent reconciliation remain unverified. |
| 6 | Standings and team performance | IMPLEMENTED | Provisional standings and team-performance CSVs are derived from completed results and audited. They are explicitly non-official and are only as current/reliable as their result inputs; do not use stale inputs as current prediction data. |
| 7 | Match statistics | BLOCKED | No eligible, provider-cleared broad current-season match-statistics source has passed rights and access review. Keep match-statistics datasets empty rather than importing restricted, estimated, or unclear-lineage data. |
| 8 | Player information | NOT STARTED | No player, squad, injury, suspension, or availability adapter has passed source qualification. |
| 9 | Identity and data verification | IN PROGRESS | Source-native IDs, provenance, hashes, structural integrity checks, and held/unverified observations are present. OpenLigaDB roster checks cover La Liga, PL and Bundesliga. Official LALIGA 2026/27 reconciliation confirms 240/380 ordered fixture pairings and identifies 140/380 contaminated rows involving four foreign clubs. All 69 completed, clean La Liga observations agree with official `After90Minutes` scores (69/69); 40 completed contaminated rows remain held. Cross-source audit records 844 date/team fixture overlaps and 120 final-score comparisons (119 agreements, one independently confirmed conflict). Kickoff evidence through 2026-11-17: matchdays 1–12 have 77/240 clean fixture observations with exact actual kickoff-instant matches against official Spanish LALIGA schedules and ENAIRE's applicable UTC+02:00/UTC+01:00 rules (matchdays 1–10: 63; matchday 11: 6; matchday 12: 8). Matchday 13 adds six exact comparisons against the currently published schedule only; those fixtures were still upcoming at retrieval, so actual kickoff verification must be repeated after 20–23 November. Across all 13 batches, 83/240 observations have some kickoff evidence, but only 77 are actual-kickoff verified. Remaining clean observations, provider correction latency, season completeness, and unresolved identities remain open. |
| 10 | Automated collection | IN PROGRESS | Manual collection and repeatability are verified: M1 runs #44060793385 and #44079406971 succeeded; the repeat restored cache, skipped unchanged PL/La Liga/Bundesliga markers, retained all 1,066 observations byte-for-byte, wrote/updated zero observations, and uploaded artifact #14327160033. PR #33 merged as a five-minute schedule probe, but no `schedule`-event run appeared in the checked Actions history (204 runs checked). Its push-triggered smoke run #44104893970 passed and uploaded artifact #14338955174; that is not scheduled acceptance. The temporary probe has been removed in commit `d6dfbbe7`; normal daily 06:15 UTC and manual triggers remain. The repository was created at 07:31 UTC on 2026-11-17, after that day's 06:15 UTC schedule slot. The five-minute probe was active only briefly and GitHub did not emit a schedule event before it was removed. The next natural scheduled opportunity is 2026-11-18 at 06:15 UTC (09:15 East Africa Time); scheduled-trigger acceptance is still unverified. |
| 11 | Diagnostics and reporting | IN PROGRESS | Workflow artifacts preserve normalized CSVs, quarantined OpenLigaDB observations, roster audits, and the new timestamped cross-source JSON/CSV reconciliation report. Audit v4 separates fixture-catalogue coverage from overall and past-result coverage. Run-level source/competition outcome reporting and repeat-run reliability remain open. |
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
- **Expanded read-only reconciliation:** inspected the original combined artifact (ID 14316714630) and reproduced 844 exact date + ordered-team fixture overlaps across OpenLigaDB PL/Bundesliga/LaLiga. Among 120 completed-score comparisons using explicit After90Minutes semantics, 119 agree and one conflicts (AFC Bournemouth–Brentford, OpenLigaDB 2–1 vs OpenFootball 2–2). Five additional Premier League result overlaps were matched by the expanded explicit alias set versus the earlier 115-row comparison. The independent references already recorded in SOURCE_REGISTER.md support 2–2. OpenFootball is not ground truth; its result data is stale/incomplete, and its timezone fields are blank. The 844 fixture overlaps are not a completeness measure.
- **La Liga identity hold remains:** 140 OpenLigaDB observations involve unmapped foreign-team participants; the separate roster audit continues to hold the competition. No fixture or score promotion is authorized.
- **Next implementation:** PR branch audit/openligadb-cross-source-reconciliation adds a deterministic read-only audit module, CLI command, regression tests, and a daily workflow report artifact. It preserves all source observations and canonical datasets; the output explicitly remains probe_only / prediction_ready=false.
- **Scheduled-trigger acceptance remains pending:** a push-triggered CI run or manual collection does not prove the daily schedule trigger. Verify the next natural scheduled run at 06:15 UTC on 2026-11-18 (09:15 EAT).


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
- **Still unresolved:** nine Bundesliga Matchday 24 fixtures all show OpenLigaDB 2027-03-02 versus OpenFootball 2027-03-03. The DFL's 2026-11-05 scheduling notice says exact scheduling for later matchdays will be announced no later than the week beginning 2026-12-21. Do not select either date as canonical before the official schedule is published.
- **Caveats:** the Chelsea–Aston Villa Premier League fixture on 2026-12-21 remains subject to the official EFL Cup contingency. This was a calendar-date check, not a kickoff-time/UTC comparison; OpenFootball has no timezone for these fixture rows. Preserve both raw source values and provenance.
- **Decision unchanged:** the new evidence strengthens date verification for these 57 fixtures but does not establish OpenLigaDB-wide accuracy, completeness, score correctness, correction latency, or freshness. The known Bournemouth–Brentford score conflict and La Liga roster contamination remain. OpenLigaDB stays `probe_only`; all observations remain quarantined. No canonical mapping, training, or prediction use is authorized. M2 and Layer 9 remain in progress.
- **Full evidence:** [OPENLIGADB_OFFICIAL_DATE_RECONCILIATION_2026-11-17.md](OPENLIGADB_OFFICIAL_DATE_RECONCILIATION_2026-11-17.md).
- **Next qualification priority:** resolve the nine Matchday 24 dates after DFL confirmation; continue score/fixture verification and measure changes across separate scheduled collections. Separately verify the next natural scheduled collection on 2026-11-18 at 06:15 UTC (09:15 EAT); a push, manual dispatch, or smoke test does not satisfy scheduled-trigger acceptance.


### Continuation update — La Liga provider-name alias defect found (2026-11-17)

- Reinspected the exact 380-row OpenLigaDB repeat-run artifact and found missing explicit provider-name aliases in `src/openfooty/roster_validation.py`. Examples include `FC Getafe`, `FC Sevilla`, `FC Malaga`, `FC Valencia`, `FC Villareal`, `Espanyol Barcelona`, `Deportivo Alaves`, and `Deportivo A Coruña` (the latter corresponds to official `RC Deportivo`). The documented 16/20 roster alignment must be supported by the code, not just the report.
- A new regression test models the actual provider spellings and the observed 20-club double-round-robin shape. It asserts the correct four foreign clubs, four missing official clubs, 140 out-of-roster fixtures, and all 380 fixtures held.
- Further read-only analysis: the payload has 380 unique match IDs; every club has 19 home and 19 away fixtures; all 190 unordered club pairs occur exactly twice. Against the same-season OpenFootball file, only 110/380 ordered home-away pairings align (101 same calendar date, 9 date differences); 270 do not align, including 130 fixtures whose two participants are roster-listed. OpenFootball is only parser-tested, so this is discrepancy evidence, not ground truth.
- **Safety decision:** do not isolate/promote the 240 fixtures that contain only roster-listed clubs. The additional 130 ordered-pair discrepancies demonstrate that roster membership alone is insufficient. Keep all 380 La Liga observations quarantined. No canonical mappings, standings, model training, or predictions are authorized.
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
- **Official La Liga fixture-pair reconciliation:** all 380 official ordered pairings were structurally checked. Of 380 OpenLigaDB `la1` rows, 240 ordered pairings match the official LALIGA 2026/27 calendar; 140 unmatched rows all contain at least one out-of-roster club. No unmatched row has two official-roster participants. This verifies pairing identity only, not kickoff instants or provider completeness. See `OPENLIGADB_LALIGA_OFFICIAL_FIXTURE_RECONCILIATION_2026-11-17.md`.
- **Completed-score reconciliation:** all 69 completed observations among the 240 clean pairings match official LALIGA `After90Minutes` scores (69/69). The 40 completed contaminated observations remain held; all 380 provider observations remain quarantined and `result_verification_status=unverified`. See `OPENLIGADB_LALIGA_COMPLETED_SCORE_RECONCILIATION_2026-11-17.md`.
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
- **Combined evidence coverage: 83/240**, consisting of 77 actual-kickoff verified and 6 scheduled-time only. No extrapolation is made to unobserved fixtures.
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
