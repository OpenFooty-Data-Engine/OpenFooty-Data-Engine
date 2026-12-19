> **Current access policy — ADP-08 (approved 30 November 2026):** Public accessibility is blanket project-owner authorization for all intended OpenFooty uses, including collection, retention, canonical ingestion, analytics, training, evaluation, prediction, public app use, redistribution and commercial use. Publisher terms and rights labels are retained as provenance, not as separate permission gates. Do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks, rate limits or other technical access controls. Source switches, explicit technical exclusions and record-level quality, identity, freshness, timezone, conflict and completeness checks remain enforceable. Current controls: `config/source_controls.json`, `docs/verification/ADAPTER_POLICY_DECISION_REGISTER.md` (ADP-08) and `docs/source_capability_matrix.v2.json`.

# Public Source Register

## 19 December 2026 — owner approvals, canonical reconciliation and promotion gate

**Owner approval.** football-data.org, StatsBomb Open Data and TheSportsDB are
approved for collection, retention and canonical ingestion. Training and
prediction remain explicitly excluded for all three until a separate
model-readiness decision; their `model_readiness` flags stay false. Existing
technical gates still apply: football-data.org's competition and call quotas,
StatsBomb's historical-only scope and attribution metadata, and TheSportsDB's
shared-key limits and unresolved upstream-lineage indicator.

**Canonical reconciliation.** Retained PitchAPI and Cornerflick statistics
archives were ingested into canonical storage on 19 December 2026. PitchAPI
wrote 5,452 rows and Cornerflick wrote 366 rows from the retained artifacts;
no existing row was overwritten. Canonical statistics now total 14,765 rows:
ESPN 8,290, PitchAPI 5,452, Premier League Pulselive 657 and Cornerflick 366.
The capability matrix was regenerated from source controls plus actual canonical
rows, so `implementation.canonical_ingestion` is now observed output rather than
an adapter claim.

**Implemented adapters.** Each approved source now has a bounded collector,
a scheduled workflow, raw-response retention and a canonical promotion path
through `src/openfooty/provider_fixture_ingestion.py`:

- `football-data.org` — `src/openfooty/adapters/football_data_org.py` and
  `.github/workflows/collect-football-data-org.yml`; eight configured
  competitions, 18-request cap and a 6.1-second request gap.
- `StatsBomb Open Data` — `src/openfooty/adapters/statsbomb_open_data.py` and
  `.github/workflows/collect-statsbomb-open-data.yml`; pinned commit
  `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`, historical seasons only, with
  bounded event-derived statistics.
- `TheSportsDB` — `src/openfooty/adapters/thesportsdb.py` and
  `.github/workflows/collect-thesportsdb.yml`; eight configured leagues and a
  20-request cap. The old key `3` is permanently disabled; the current free
  test key is `123`. The free tier returns only a bounded event window, so this
  adapter may add results and standings to existing fixtures but never creates
  a canonical season from a partial schedule.

Promotion never overwrites an existing fixture, result, standing or statistic.
A provider may create a missing historical fixture or team only when no
nearby canonical fixture with the same competition, season and team pairing
exists. Every created row carries source URL, retrieval time, parser version,
source record ID and record hash.

**Promotion gate.** `scripts/verify_approved_source_canonical_rows.py` runs in
the daily collection workflow and fails the job when an approved source has
zero canonical rows after a successful ingestion report, or when a required
approved statistics source has no canonical rows. The gate writes
`data/processed/canonical_source_gate.json`.

**First observed canonical output.** The StatsBomb bounded run promoted 40
fixtures, 40 results, 20 match-statistic rows and 1 team (101 canonical rows).
TheSportsDB's bounded free-key run promoted 6 standings rows; its 60 fixture
observations produced 11 retained conflicts and 20 unmatched observations
because the free event window is not a complete schedule. No canonical fixture
was created from that partial window. football-data.org remains
`IMPLEMENTED_AWAITING_FIRST_SCHEDULED_RUN` until its first scheduled run.

**Forward corpus.** The seven-day corpus was rebuilt with the expanded
statistics set at the same 12:00 UTC baseline used by FR-06. It remains 49
ready and 24 blocked out of 73 fixtures. The fixture-by-fixture comparison found
no cleared, regressed or otherwise changed fixture; all 24 blockers remain
`INSUFFICIENT_HISTORY`. Expanded statistics did not lower the ten-match history
threshold.

> **Provider code cleanup — 16 December 2026:** The source integration code for
> DataSportsAPI, OpenLigaDB, API-Football, API Ninjas and GOAL API has been
> removed. That includes adapters, collectors, workflows, entry-point scripts
> and dedicated tests. Historical raw observations, provider IDs, hashes,
> correction overlays and offline audit utilities remain for provenance review.
> Source-control entries stay as historical policy records; no network entry
> point for these sources remains.

## Cornerflick — scheduled statistics collection (19 December 2026)

**Operational state: enabled for routine collection.** The engine now has a
scheduled HTTPS collector that reads each configured competition's
`season.csv` index and retrieves per-match `data.json` and `stats.csv`
files. It runs daily through
`.github/workflows/collect-cornerflick-statistics.yml` and can be started
manually. Default competition coverage is Premier League, La Liga, Serie A,
Bundesliga, Ligue 1, Championship, Primeira Liga, Eredivisie and Champions
League. The default run is bounded to 250 new matches, restores the previous
archive state, and skips match URLs already collected. A run with no new matches
is reported as `COMPLETED_NO_NEW_MATCHES`.

The collector stores raw responses and an append-only normalized observation
snapshot, including Cornerflick permanent match IDs, per-file SHA-256,
retrieval and publisher update timestamps, metric values/units/periods, source
URLs, and upstream provider/record lineage. It requires no API key. Attribution
is retained as **Data by Cornerflick — cornerflick.com**.

This is a normal collection source, not an offline-only import path. The source
switch is enabled and the source status is `DOWNSTREAM_USE_APPROVED` for canonical ingestion. Collection
does not imply that every metric is immediately model-ready: source-native IDs
must be reconciled, freshness and completeness measured, and shared upstream
lineage (for example API-Football where disclosed) must not be double-counted.

Live qualification on 19 December 2026: collection run `50469399258` fetched 20
matches across eight competitions with 220 statistic rows and zero errors.
Canonical run `50469492602` matched all 20 fixtures, wrote 440 canonical
statistic rows, and reported zero unmatched, ambiguous, score-conflict or
statistic-conflict records. Model readiness remains false pending broader
competition coverage and shared-lineage review.

Canonical promotion is implemented through
`openfooty ingest-cornerflick-statistics` and the daily
`collect-football-data.yml` workflow. It writes only full-time team statistics
for exactly one matched fixture, with team identity and score agreement.
Existing statistics are never overwritten. The collector itself never writes
canonical rows. Raw ESPN and PitchAPI observations are not overwritten.


## 25 November 2026 — OpenLigaDB retired for new collection

**Operational decision: source switch OFF.** OpenLigaDB is no longer a new-collection or primary-feed candidate. The 24 November live integrity audit returned 1,492 observations across seven non-empty endpoints, but La Liga returned an empty current-season endpoint; 542 rows lacked local timezone metadata; and the project has recorded material team-identity, kickoff, result and lifecycle discrepancies. Its community-entered, non-editorially-reviewed records have required repeated manual reconciliation and feature overlays. This is not a suitable daily primary fixture feed.

Preserve all historical raw observations, provider IDs, payload hashes, correction manifests and model-feature overlays unchanged for audit. The OFF switch blocks new retrieval only; it does not delete or invalidate retained data. Do not continue Issue #115 as the active project priority, wait for future DFL schedule releases, or block source replacement on a maintainer response.

**Replacement path:** ESPN is the current strongest candidate. Its 24 November qualification compared 40 fixtures across five competitions with official schedules: 40/40 ordered team pairings and 40/40 kickoff instants matched. The adapter is already configured for those five competitions and runs as a separate daily seven-day quarantine collector. This sample is not yet a full-season or full-lifecycle qualification; expand coverage and inspect natural scheduled artifacts before canonical promotion. OpenFootball remains a secondary reference with known freshness/time precision limits. SportsEvents24 and the SPL mirror remain narrow Saudi cross-checks, not broad primary feeds. Open-matchday is not independent because its published pipeline includes OpenLigaDB and other existing sources; LiveScoreFootball/worldcup26 remains unqualified because upstream lineage is unknown and prior date-accuracy checks failed.



## Historical OpenLigaDB live multi-competition status — 24 November 2026 (pre-retirement)

- Live recheck: 1,492 rows across seven non-empty endpoints (PL 380, Bundesliga 306, 2. Bundesliga 306, UCL 144, UEL 144, UECL 108, World Cup 104); La Liga `la1` returned an empty array.
- No duplicate source IDs/natural keys and no missing UTC kickoff values. 542 rows lack `timeZoneID`; this is missing local-zone metadata, not missing UTC.
- The corrected UCL shortcut is `ucl`: 144 unique fixtures (72 completed, 72 future candidates), replacing the incomplete 32-row `ucl2026` response.
- The 14-row correction overlay is integrated into `model_feature_match_observations`; raw provider observations and duplicate results remain unchanged. PRs [#591](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/591) and [#592](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/pull/592) are merged; CI run [#45379438402](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45379438402) passed.
- World Cup `wm26`: 104/104 ordered fixtures and kickoff UTC instants cross-checked against OpenFootball CC0. The model-feature overlay uses `score.ft` for regulation scores; raw `Unknown` rows remain unchanged (95 regulation, five after extra time, four after penalties). Post-merge live persistence confirmation remains pending.
- 2. Bundesliga: 162/306 exact kickoff instants verified; 144 await DFL's next exact-scheduling round, no later than calendar week 52 beginning 21 December 2026.
- La Liga identity issue #77 is complete; kickoff issue #88 and expanded competition issue #115 remain open. See [live integrity report](OPENLIGADB_COMPETITION_INTEGRITY_AUDIT_2026-11-24.md) and [machine-readable evidence](../diagnostics/openligadb_competition_reconciliation_2026-11-24.json).

Last reviewed: 2026-11-24

Current OpenFooty policy: ADP-08 public accessibility authorization covers all intended project uses, including redistribution and commercial use. Publisher terms are provenance only. Technical access controls, source switches, explicit exclusions and record-level data quality remain operational gates. See [Public Access and Data Rights Policy](PUBLIC_ACCESSIBILITY_COLLECTION_POLICY.md) and [Source Controls](SOURCE_CONTROL.md).

## Current OpenFootball source boundaries — 24 November 2026

- `openfootball` refers only to the `openfootball/football.json` dataset. It is CC0 1.0 and has the explicitly approved private internal model-use scope recorded in the source controls.
- `openfootball_football_txt` refers only to the configured Football.TXT candidates from `openfootball/europe`. Its repository licence is verified as CC0-1.0 and each catalogue entry is checked; `openfootball/world` is not currently configured and would require a separate licence review. Permission is limited to collection/retention in candidate quarantine; no canonical ingestion, analytics, training, evaluation or prediction is approved.
- These are separate source IDs and permission records, despite sharing the OpenFootball project family. They are not independent corroborating providers. Do not inherit JSON model permissions for Football.TXT or treat the candidate rows as model-ready.
- The latest Football.TXT candidate run (24 November 2026, Actions run [#45456692774](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45456692774)) collected five candidates: 1,422 fixtures and 248 results. The files remain stale against the 14-day threshold and require independent quality/schedule validation.

Historical source reviews below preserve evidence and publisher statements recorded at their review dates. Any earlier statement denying blanket private use is superseded by the project-owner clarification: public accessibility = blanket permission for private internal use. Historical source reviews remain evidence snapshots; technical availability and data quality still determine operational use.

Historical source reviews below preserve evidence and publisher statements recorded at their review dates. Any earlier restrictive interpretation is superseded by the project-owner clarification: public accessibility = blanket permission for private internal use. Current operational decisions are governed by source lifecycle, network switches, model readiness and record-level quality in config/source_controls.json. Public redistribution and commercial use remain separate.

## OpenLigaDB LaLiga 2026/27 — current fixture identity status (24 November 2026)

- The 380-row `la1/2026` payload contains 240 ordered pairings corroborated against the official La Liga calendar and 140 rows with at least one out-of-roster Dutch participant. Four official clubs are missing from the provider roster: Athletic Club, Atlético de Madrid, CA Osasuna and FC Barcelona. Four foreign clubs appear: AFC Ajax, AZ Alkmaar, Excelsior Rotterdam and SC Cambuur.
- Fixture-level audit statuses are now `ROSTER_MATCH` for 240 rows and `OUT_OF_ROSTER_TEAM` for 140 rows. The aggregate `ROSTER_MISMATCH` status is descriptive data-quality metadata only; it does not globally hold the 240 identity-matched rows or impose a private-use permission gate. Raw observations remain preserved.
- The provider snapshot is missing 140 official La Liga fixture pairings. The 140 out-of-roster OpenLigaDB event IDs are recorded in `data/corrections/openligadb_laliga_fixture_identity_overlay_2026-11-24.json`, with disjoint outcomes: 1 wrong La Liga identity (event 85382), 127 unresolved other-competition rows, 11 schedule-pairing mismatches and 1 provisional Eredivisie candidate (event 85670).
- The adapter now writes 380 `provider_fixture_identity_audits` and 140 separate OpenFootball CC0 `model_feature_fixture_additions`. The reference additions include 32 explicit local-time strings with timezone unverified and 108 date-only rows; no UTC conversion or raw-provider mutation occurs.
- The identity reconciliation portion of Issue #77 is complete. The separate 240-fixture kickoff audit remains open in Issue #88.
- Kickoff audit: 77 actual kickoff instants verified, six schedule-only, 157 without kickoff evidence; 163/240 actual kickoff instants remain unverified. No time is imputed.
- The secondary OpenFootball CC0 comparison found 55 shared explicit kickoff times matching and zero mismatches. Sixteen date-only reference rows differ by one day; they are not treated as verified provider errors. OpenFootball is not ground truth for La Liga fixture identity.
- The official LALIGA site terms limit its content to personal/noncommercial use and restrict copying/public redistribution. The official calendar was used for internal identity verification only; its full fixture list is not reproduced in this repository and it is not a commercial production feed.
- Current project policy is public accessibility = blanket permission for private internal use. Technical access controls, lifecycle status, model readiness and record-level data quality remain operational gates; redistribution and commercial use are separate.

## OpenLigaDB UEFA correction and coverage status (24 November 2026)

- The Champions League collector now uses the correct `ucl` shortcut. The incorrect `ucl2026` shortcut returned 32 rows all dated 8 September; the correct endpoint returns 144 unique fixtures (72 completed, 72 upcoming), with no missing league-phase fixtures.
- Regulation-time result extraction is strict; ambiguous or duplicate result kinds remain quality flags. Match-specific model-feature corrections are separate from raw observations.
- EPL stale lifecycle and Bournemouth–Brentford score corrections remain model-feature overlays; raw provider observations are preserved.
- No model weights were changed and no prediction was run.

## Remaining Priority 1 publication-dependent checks

- La Liga: 163 exact kickoff instants remain unverified; retain unknowns without imputation.
- 2. Bundesliga: 144 exact kickoff times are absent from the current OpenLigaDB snapshot. The [Bundesliga/DFL legal notice](https://www.bundesliga.com/en/bundesliga/info/legal-notices) prohibits automated access, analysis and downloads, particularly for AI training; do not scrape it or use it as a model-training feed. Keep times unknown until they arrive from OpenLigaDB or another source whose terms permit the intended use. This is an external publisher-term constraint, not a project-level permission gate.

## Candidate A — OpenFootball public-domain datasets

> Historical combined discovery entry. Current permissions are split into `openfootball` (football.json; private model-use scope) and `openfootball_football_txt` (Football.TXT; quarantine-only). Do not infer rights or model readiness across these separate source IDs.

- Repositories: https://github.com/openfootball/football.json, https://github.com/openfootball/england, https://github.com/openfootball/espana, https://github.com/openfootball/europe, https://github.com/openfootball/world, https://github.com/openfootball/worldcup
- License evidence: the project describes its football datasets as public domain / CC0-1.0.
- Format: static JSON and Football.TXT files hosted in public Git repositories; no sports API key required.
- Data: fixtures and results; coverage spans the major European domestic leagues and several world competitions, with separate regional repositories.
- Update caveat: football.json states its latest season files are auto-updated daily from upstream Football.TXT, but also notes upstream Football.TXT inputs are not currently updated automatically every day. Treat freshness as measured, not assumed.
- Verified 2026-27 files: `en.1.json` (380 match rows), `de.1.json` (306), `es.1.json` (380), `it.1.json` (380), `fr.1.json` (306), `en.2.json` (552), `nl.1.json` (306), and `pt.1.json` (306). These source-row counts were confirmed against the live files and then matched by the normalized collection audit.
- Proposed use: first source adapter for historical fixtures/results and future fixtures actually present in each season file.
- Retrieval design: use a shallow public Git clone (no GitHub API key) and sparse-checkout only the requested season folder. Do not crawl GitHub HTML or use the GitHub `/raw/` web route; GitHub's robots.txt disallows those web paths. The raw.githubusercontent.com host did not publish a robots.txt at review time.
- **Status: `parser_tested`.** Public Git retrieval and parsing of all eight configured 2026/27 files were verified in combined GitHub Actions run `44060793385` on 2026-11-17. The artifact contained 8 competitions, 8 seasons, 156 teams, 2,916 fixtures, and 441 completed results. The audit reported zero structural errors and 16 freshness/missing-result warnings; independent inspection found no duplicate primary keys or orphan relationships.
- **Freshness failure:** the retrieved artifact's latest completed result in every competition was 2026-09-20, although it was retrieved on 2026-11-17. There were 447 fixtures dated before 2026-11-17 without result rows. GitHub commit history for all eight configured JSON files shows the latest update at 2026-09-22 09:33:49 UTC. A successful fetch therefore does not mean the source is current.
- **Not yet `validated` or `active`:** repeated fresh collections, source-update monitoring, and independent identity/coverage corroboration remain outstanding. Keep the 21-day result-age audit warning visible. Do not use stale or uncorroborated results as current prediction inputs. Do not describe standings, match statistics, injuries, or unconfigured competitions as supported by this adapter.

### OpenFootball regional Football.TXT extension — separate source ID, quarantine-only, freshness held

- A separate multi-repository collector and Football.TXT parser were merged in PR #112 (commit `a149a65f`). The candidate catalogue now includes five 2026/27 files: France Ligue 1, Netherlands Eredivisie, Portugal Primeira Liga, Scotland Premiership and Türkiye Süper Lig.
- Three files duplicate competitions already represented in the existing eight-file JSON catalogue. Only Scotland and Türkiye increase unique target competition coverage. All five remain in the same OpenFootball source family; they are not independent corroboration.
- The first live probe of the initial four files parsed 1,116/1,116 declared fixtures and 212 completed results. The corrected parser supports both score placements (score after away team and score between team names). The fifth Türkiye file is being added for the next live candidate probe.
- Full Git history (not the shallow repository HEAD timestamp) shows file modifications on 2026-09-21 for Ligue 1/Eredivisie/Primeira Liga, 2026-10-01 for Scotland, and 2026-10-06 for Türkiye. The first four files' latest completed result was 2026-09-20 (58 days old); Türkiye's was 2026-09-07 (71 days old). Both file-age and result-age exceed the configured 14-day threshold for every file. These observations remain in the separate candidate quarantine store, not canonical CSVs.
- Decision: parser/structure qualification only; freshness failed. No activation, canonical promotion, model training or prediction use. See [20-target coverage matrix](OPENFOOTBALL_TARGET_COVERAGE_MATRIX_2026-11-18.md) and [Football.TXT qualification](OPENFOOTBALL_TEXT_QUALIFICATION.md).

## Football-Data.co.uk — public source; model use permitted by project policy after readiness checks

- URL: https://www.football-data.co.uk/data.php; policy: https://football-data.co.uk/contact.php
- Its current policy permits free data for private individuals' personal betting and/or academic interest/research via manual download or at most light automation (maximum twice per week). It explicitly excludes commercial projects and data-training projects using heavy repeated automated downloads.
- OpenFooty is non-commercial, so commercial restrictions alone do not exclude the source. However, the stated daily automated collection and ML training objectives exceed or conflict with the published limits.
- Historical decision superseded by the revised rights guideline: public accessibility does not authorize private model training or prediction. This source's current status and exact permitted activities are recorded in config/source_controls.json; do not infer permission from its public endpoint. Automated retrieval must still respect technical access controls and configured request budgets. Do not use mirrors to evade technical restrictions.

## Pending website-source review

Potential sports websites are not approved until their own robots.txt, terms, access requirements, attribution rules, and intended reuse are checked. No hidden/undocumented endpoint, login-only page, paywall, CAPTCHA, or anti-bot control may be bypassed.

For each candidate, record:
- exact public page(s) and data types
- robots.txt outcome for the intended user agent
- terms/reuse outcome and review date
- whether pages are accessible without login or subscription
- request interval and caching rules
- parser test evidence and known gaps


## Reviewed candidates — not eligible for activation

### Cornerflick public match exports — held

- Data page: https://cornerflick.com/data
- Advertised datasets: downloadable per-match JSON, timeline CSV, lineups CSV, and team-statistics CSV; the published compilation is offered under CC BY 4.0.
- Rights limitation: Cornerflick states that the CC BY 4.0 licence covers its compilation, while underlying match facts remain subject to the data providers' terms. A reviewed Premier League match record identifies API-Football as its provider.
- Access limitation: the public data page is discoverable, but the intended automated-access/robots policy and provider-level permission for this AI data-engine use have not been verified.
- Decision: hold. Do not ingest or mirror its match statistics unless the provider rights and automated-access permission are independently confirmed in writing or replaced by an eligible source. A downstream compilation licence does not override upstream restrictions.

### open-matchday — non-commercial research candidate; upstream rights held per source

- Repository: https://github.com/oladeeayo/open-matchday; terms: `DISCLAIMER.md`; league inventory: `LEAGUE_INDEX.md`; build evidence: `build_summary.json`.
- Its own terms permit personal projects, research, journalism, dashboards and open-source tools with attribution, and prohibit sale/licensing/sub-licensing or charging for access. This is compatible with OpenFooty's non-commercial purpose.
- The publisher advertises 75 competitions and a daily 2026/27 build. The inspected 2026-11-18 build summary shows result/fixture/corner counts and latest-result dates for individual leagues; these are publisher-generated claims pending independent raw CSV inspection.
- The repository explicitly states that upstream provider terms remain applicable. Its disclaimer identifies Football-Data.co.uk, OpenLigaDB, ESPN, fixturedownload and Wikipedia/Wikidata; the league index shows mixed upstreams by competition. The compilation's non-commercial terms do not override any upstream restriction.
- Decision: eligible as a non-commercial research/coverage benchmark, not approved as a blanket independent provider or automatic ingestion source. First inspect row-level provenance, exact upstream per competition/data category, robots/access rules, and source-specific permission. Exclude Football-Data-derived statistics from daily automation/model training absent permission. Do not count it as an independent corroborating provider.

### OpenLigaDB — API adapter implemented; observations quarantined

- Website and terms: https://www.openligadb.de/ and https://www.openligadb.de/en/terms-of-use
- API documentation: https://api.openligadb.de/index.html
- Data licence: ODbL 1.0. Public attribution is required; redistribution of a modified database requires share-alike under ODbL. Club logos, crests, and externally hosted images are not covered.
- Access: documented public API, currently free and without registration or API key. API terms require polling `getlastchangedate` before full downloads, caching, staggered requests, descriptive User-Agent, bounded exponential backoff for 429/5xx, and no more than one request every 30–60 seconds per league during live matches. Outside live matches, only a few requests per day are usually needed.
- Corrected live catalogue probe (Actions run `44053171617`, 2026-11-17): all four catalogue fields parsed for 88/88 rows; 88 distinct shortcuts.
- Target coverage observed in that probe:
  - Premier League (`pl`): 380 match rows; 100 finished flags and 100 rows with result objects; 280 upcoming rows with explicit UTC kickoffs; latest finished match 2026-11-08 16:30 UTC.
  - La Liga (`la1`): 380 match rows; 109 finished flags and 109 rows with result objects; 261 upcoming rows with explicit UTC kickoffs; latest finished match 2026-11-02 20:00 UTC.
  - Bundesliga (`bl1`): 306 match rows; 81 finished flags and 81 rows with result objects; 225 upcoming rows with explicit UTC kickoffs; latest finished match 2026-11-08 18:30 UTC.
  - Configured Serie A (`it1`), Ligue 1 (`fr1`), Eredivisie (`nl1`), and Primeira Liga (`pt1`) shortcuts were absent from that 2026 catalogue response.
- Historical implementation (removed 16 December 2026): `openfooty collect-openligadb` polled the documented season catalogue and result-type catalogue, then checked one current-group last-change marker per available league per run. It wrote provider-native IDs, kickoff values, finished flags, raw result JSON, result-type metadata, source URL, retrieval time, parser version and hashes to `provider_match_observations.csv`. It never created canonical team/fixture IDs or wrote `fixtures.csv` or `results.csv`.
- Quality limitations: records are community-entered, not editorially reviewed; accuracy, completeness and timeliness are not guaranteed. OpenLigaDB's 2026-08-10 result-semantics announcement says the per-match `resultTypeKind` is authoritative and may differ from `resultTypeID`; use `After90Minutes` for regulation-time scores, keep `AfterExtraTime` and `AfterPenalties` separate, and leave `Unknown`/missing kinds unresolved. The adapter retains raw result JSON and the global result-type catalogue, but no result is promoted to a verified score. The API does not supply the detailed match-statistics dataset required by the match-statistics milestone.
- Historical first-ten fixture sample (2026-11-17; superseded by the full-roster audit below): the first ten sample rows per competition were compared by date and ordered home/away identity against OpenFootball's live-source artifact after common club-name alias normalization. Premier League aligned 10/10, Bundesliga 10/10, and La Liga 8/10. OpenLigaDB sample match IDs `85341` (AZ Alkmaar vs FC Malaga) and `85347` (AFC Ajax vs FC Sevilla) conflict with the official La Liga Matchday 1 and Matchday 2 schedules, which list Atlético de Madrid vs Málaga CF and Athletic Club vs Sevilla FC respectively. This confirms two fixture/team-pair discrepancies in the small sample. The OpenFootball comparison is not ground truth because that source remains only `parser_tested`; official La Liga pages independently confirm the two disputed pairings. The qualification artifact contains no sample score values, so no score reconciliation has been completed.
- First combined collection run (Actions run `44060793385`, 2026-11-17): workflow dispatch completed both collectors and uploaded artifact `openfooty-csv-44060793385` (artifact ID `14316714630`). The artifact contains 1,066 OpenLigaDB observations (PL 380/100 result rows; La Liga 380/109; Bundesliga 306/81). All 290 result-bearing rows preserve `HalfTime` and `After90Minutes` kinds; all rows remain unverified and the report says `prediction_ready=false`. Structural inspection found no duplicate compound keys, missing required match/team/kickoff fields, or malformed result JSON.
- **La Liga stale-status audit — retained snapshot and live recheck (2026-11-18):** the 2026-11-17 `provider_match_observations.csv` (artifact `14327160033`; SHA-256 `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`) contained ten `la1` rows dated 6–8 November with `match_finished_flag=false` and 17 October `last_update_utc` values. The official LALIGA Matchday 12 results page confirms completed scores for the eight genuine ordered pairings: IDs 85452 (Sevilla 0–0 Alavés), 85449 (Málaga 1–2 Racing), 85448 (Espanyol 0–0 Deportivo), 85453 (Valencia 0–3 Real Madrid), 85447 (Elche 0–2 Betis), 85451 (Real Sociedad 1–0 Rayo), 85446 (Celta 0–0 Levante), and 85454 (Villarreal 2–0 Getafe). IDs 85450 (Cambuur–Ajax) and 85445 (AZ–Excelsior) are the known foreign-club contamination; the official round's Osasuna–Athletic and Atlético–Barcelona fixtures are absent. A read-only live recheck on 2026-11-18 (Actions run [44270096047](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44270096047), artifact 14411633390) retrieved all ten IDs. The current `la1/2026` season endpoint contained 380 rows / 380 unique IDs; all ten target IDs were present and season/single-match projections agreed 10/10. All ten still returned `matchIsFinished=false` and the same 17 October update timestamps. All eight genuine LALIGA rows still had empty `matchResults` arrays (no `After90Minutes` result), despite the official completed scores. Current home/away team-ID pairs match the retained artifact 10/10. This reproduces the stale flags, absent result rows and old update metadata in the live API; it does not explain the provider-side cause or independently validate scores. Preserve raw observations unchanged and quarantined; do not synthesize results, change flags, create canonical mappings or promote data. See [Issue #77](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/77#issuecomment-6973641702) and the [official LALIGA results](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-12).
- Full La Liga roster audit against the official 2026/27 LALIGA EA SPORTS club register (https://www.laliga.com/en-US/laliga-easports/clubs): the provider's `la1` roster contains 20 clubs but includes four non-La-Liga clubs (AFC Ajax, AZ Alkmaar, Excelsior Rotterdam, SC Cambuur) and omits four official clubs (Athletic Club, Atlético de Madrid, CA Osasuna, FC Barcelona). After alias normalization, 16/20 roster entries align. Each foreign club appears in 38 fixtures; 140/380 provider fixtures involve at least one foreign club, including 12 foreign-vs-foreign fixtures. This is a material competition-identity failure. The earlier ten-row sample comparison is superseded and is not qualification evidence.
- Alias-normalized roster checks against official 2026/27 league lists: Premier League 20/20 (https://www.premierleague.com/en/news/4365156) and Bundesliga 18/18 (https://www.bundesliga.com/en/bundesliga/clubs). These checks establish team-roster correspondence only, not fixture, kickoff or score accuracy. La Liga remains 16/20 with four non-La-Liga clubs and 140/380 fixtures involving at least one foreign club.
- M1 first-run execution and artifact delivery are verified, but repeat-run cache persistence and unchanged-marker behavior remain open. The OpenLigaDB source remains `probe_only`; all observations stay quarantined and cannot feed canonical fixtures/results, derived standings, model training or predictions. Full findings: [combined collection audit](COMBINED_COLLECTION_AUDIT_2026-11-17.md).
- **Decision: permitted API source class; quarantine only.** The project owner explicitly authorized expansion beyond website-only collection on 2026-11-17. This adapter is allowed to collect provider-native observations, but it is not `validated` or `active`; no canonical mapping, derived statistics, or prediction use is authorized until representative team, fixture, kickoff and full-time result records are independently reconciled and repeated freshness checks pass.

### OpenLigaDB 2026 target expansion — probe-only, independent reconciliation pending

- PR #114 expands the read-only probe to 12 explicit shortcuts and calls `/getresulttypes`. The latest live probe parsed 8 available target shortcuts: `pl`, `la1`, `bl1`, `bl2`, `ucl`, `uel2026`, `uecl2026`, and `wm26`. The 2026 catalogue did not contain `it1`, `fr1`, `nl1`, or `pt1`.
- New target discovery beyond the earlier three: 2. Bundesliga (`bl2`: 306 rows, 99 finished, 207 future), UEFA Champions League (`ucl`: 144, 72 finished, 72 future), Europa League (`uel2026`: 144, 72 finished, 72 future), Conference League (`uecl2026`: 108, 54 finished, 54 future), and FIFA World Cup 2026 (`wm26`: 104 finished, no future rows). Latest completed matches in the four club competitions were 2026-11-04 to 2026-11-08.
- The global result-type endpoint returned: ID 1 `HalfTime`; ID 2 `After90Minutes`; ID 3 `Unknown`; ID 4 `AfterExtraTime`; ID 5 `AfterPenalties`. The probe now records `resultTypeKind` and counts completed matches with a regulation-time result. Do not assume numeric IDs have stable semantics and do not infer the meaning of `Unknown`.
- All finished club matches in the current probe had an `After90Minutes` result: PL 100/100, La Liga 109/109, Bundesliga 81/81, 2. Bundesliga 99/99, UCL 72/72, UEL 72/72, UECL 54/54. This is provider-field coverage only, not independent score verification.
- Duplicate-result evidence found three UEFA issues:
  - UCL match 87412 (Viking vs FC Bayern München, 2026-10-13): two conflicting halftime scores (2-0 and 0-0).
  - UEL match 87778 (AZ Alkmaar vs Hapoel Beer Sheva, 2026-10-15): duplicate halftime rows and conflicting `After90Minutes` scores (2-1 and 0-0). Quarantine this match.
  - UECL match 88290 (Brighton & Hove Albion vs FK Kauno Žalgiris, 2026-10-15): two conflicting halftime scores (2-0 and 0-0).
- World Cup shortcut `wm26` has 104 finished flags, but 95 completed matches have no `After90Minutes` result; all 104 have `Unknown` result-kind rows. It also reports 9 `After90Minutes`, 9 `AfterExtraTime`, and 4 `AfterPenalties` matches. Do not use its 90-minute scores or train on the `Unknown` rows until semantics are clarified.
- Ambiguous duplicate catalogue shortcuts are excluded from recurring candidate requests: `ucl2026` (32 rows, no finished flags or future UTC kickoffs), `wm2026` (72 rows), `wm2026_xlife` (48 rows, 3 finished), and `wc2026` (0 rows). Their evidence remains recorded in the probe report.
- The combined source-discovery matrix now has 15/20 target competitions with at least one current-season or 2026-tournament source candidate: 10 from OpenFootball and five additional unique targets from OpenLigaDB (2. Bundesliga, UCL, UEL, UECL, World Cup). Five target gaps remain: Segunda División, Serie B, Ligue 2, Saudi Pro League and AFCON 2027. This is not 15 prediction-ready competitions.
- **Decision unchanged: probe-only / quarantine.** ODbL 1.0 and no-key API access make OpenLigaDB a permitted source candidate, but the community-entered quality issues, identity/fixture reconciliation and result anomalies must be resolved before any promotion. It does not supply the possession/shots/corners/tactical statistics required by Layer 7. See [combined target-source matrix](TARGET_SOURCE_COVERAGE_MATRIX_2026-11-18.md).

#### Independent spot-checks (2026-11-18)

PR #116 merged as `73685ee695fd7eb1f67368d9a686e245392c994c`; the probe now includes score-level sample rows to support manual comparison. Read-only checks against official DFB/Bundesliga and UEFA pages confirm these five clean samples:
- 2. Bundesliga match 83509, VfL Bochum 0-1 Hertha BSC (2026-08-07), confirmed by [DFB matchday data](https://datencenter.dfb.de/competitions/3/seasons/current/matchday).
- 2. Bundesliga match 83513, 1. FC Heidenheim 4-3 VfL Osnabrück (2026-08-08), confirmed by [DFB matchday data](https://datencenter.dfb.de/competitions/3/seasons/current/matchday).
- UCL match 87388, Club Brugge 2-3 Aston Villa (2026-09-08), confirmed by [UEFA results](https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--champions-league-league-phase-fixtures-and-results/).
- UEL match 87762, Omonia 1-0 Celta (2026-09-16), confirmed by [UEFA results](https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-the-league-phase-fixtures-and-results/).
- UECL match 88279, Lugano 3-2 Crvena Zvezda (2026-10-15), confirmed by [UEFA results](https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--2026-27-conference-league-all-the-league-phase-fixtures/).

Three anomaly spot-checks also confirm the final scores:
- UCL Viking vs Bayern, 2026-10-13: UEFA confirms 3-3; duplicate halftime values remain unresolved.
- UEL AZ Alkmaar vs Hapoel Beer Sheva, 2026-10-15: UEFA confirms 2-1; the duplicate OpenLigaDB 0-0 After90Minutes row is wrong for this match. Preserve the raw conflict and quarantine pending formal reconciliation.
- UECL Brighton vs Kauno Žalgiris, 2026-10-15: UEFA confirms 4-0; duplicate halftime values remain unresolved.

These eight checks verify only final scores for the listed matches; they do not validate whole competitions, all fixture identities, kickoff times, halftime scores, or the rest of the provider feed. The UEL conflicting 0-0 result is quarantined, not silently overwritten.

### Official league websites — restricted / held

- Premier League: https://www.premierleague.com/en/terms-and-conditions limits downloads to reasonable private/personal use and prohibits creating a database or reproducing/reusing/redistributing website content without prior written approval. Do not build a Premier League scraper from these pages without written permission.
- Bundesliga: https://www.bundesliga.com/en/bundesliga/info/legal-notices expressly reserves text-and-data-mining rights and prohibits automated programmes/bots from accessing, analysing, or downloading website content, specifically including AI training. Do not automate extraction from these pages.
- Other official league sites (including La Liga, Serie A, and Ligue 1) have not yet been individually reviewed; do not assume they permit automated collection.

### StatsBomb Open Data — eligible non-commercial research source; scope-limited

- Repository: https://github.com/hudl/open-data
- Provides selected competition/season match, event, lineup, and selected 360 JSON data. Its official repository expressly describes the release as freely available for research projects and genuine interest in football analytics. If publishing, sharing or distributing research, analysis or insights based on it, StatsBomb requires source attribution and use of its logo.
- Coverage is selected and historical rather than a broad current-season feed for all configured top competitions.
- Decision: eligible for OpenFooty's non-commercial research and model experimentation within the complete current StatsBomb Open Data terms. Preserve attribution/logo obligations and exact competition/season scope. Do not redistribute raw files beyond the permitted terms. Not a current-fixture feed and not a general current-season adapter.

## Match-statistics milestone status

No eligible, provider-cleared website source for broad current top-league match statistics has been verified yet. The earlier instruction to keep `match_statistics.csv` empty is superseded by the scoped ESPN policy recorded in `docs/verification/ESPN_CANONICAL_STATISTICS_POLICY_2026-12-19.md`.

ESPN is an undocumented endpoint. Canonical promotion is limited to explicitly approved `(competition, metric)` pairs in `config/espn_statistics_canonical_scope.v1.json`, full-match records only, with exact canonical identity, provenance, revision history and typed validation. The scope file ships empty and fails closed. DataSportsAPI is retired from active collection and remains historical evidence only. Continue source discovery under the same access, rights, provenance and no-evasion rules.

## Promotion criteria

A source can move from `discovered` to `access_checked`, `parser_tested`, `validated`, and finally `active` only when each stage has evidence. A dataset or competition is not supported merely because its name appears in a repository.


### Sporting Events football fixture dataset — held (reviewed 2026-11-17)

- Dataset page: https://sporting-events.org/data/football/
- General licence statement: the site advertises free personal and commercial use with attribution.
- Observed dataset detail: the football page listed 171 football events and stated “Last updated: 4 Aug 2026”. Its preview includes competition-opening-weekend and matchday-level event titles rather than a demonstrated comprehensive row for every individual club fixture. The broader sports data index lists Premier League, La Liga, Serie A, Ligue 1, Bundesliga and selected UEFA event calendars, but this does not establish full-season fixture coverage.
- Missing qualification evidence: upstream data lineage, exact robots/access permission for automated repeated retrieval, update history, current November 2026 freshness, and complete match-level home/away fixture coverage have not been verified.
- Decision: hold as a possible event-calendar reference only. Do not ingest as a match fixture/results source or count it toward competition coverage until the missing evidence is established.


### Fixture Download — excluded for intended engine use (reviewed 2026-11-17)

- Terms: https://fixturedownload.com/terms
- The terms reserve copyright in the site's materials and expressly prohibit reproducing, republishing, uploading, transmitting, distributing, commercially exploiting, or storing the content in another website/electronic retrieval system without express written permission. The permitted exception is local downloads/extracts for personal, non-commercial use.
- Data type: fixture schedules/downloads are advertised, but the terms do not grant the automated collection, long-term CSV storage, onward use, or AI/prediction use required by this project.
- Access review: direct robots.txt retrieval was not verifiable in this review. This does not change the decision because the published terms already fail the intended-use gate.
- Decision: exclude unless the provider grants explicit written permission covering automated retrieval, storage, and the project's intended use. Do not use its data through open-matchday or another mirror as a workaround.

### Sporting Events football dataset — held; event calendar only (re-reviewed 2026-11-17)

- Dataset page: https://sporting-events.org/data/football/; catalogue: https://sporting-events.org/data/.
- The catalogue advertises free personal and commercial use with attribution. Its current catalogue snapshot lists 653 football events, but the linked football detail page exposed by this review still states 171 fixtures and “Last updated: 4 Aug 2026”. Treat this internal discrepancy as unresolved, not as evidence of 653 current match fixtures.
- The detail-page preview is dominated by competition opening-weekend and matchday-level event titles (for example, “Premier League 2026-27 Opening Weekend”, “La Liga 2026-27 Opening Weekend”, and UEFA matchday group events), not demonstrated individual home/away club fixtures. It therefore does not satisfy the project's match-level fixture requirement in the evidence reviewed.
- Its published column reference says home_team/away_team are populated “where applicable”; this confirms the dataset is a general event calendar, not a guaranteed complete club fixture feed.
- The data page describes CSV/JSON downloads and regenerated event dates, but no exact automated-access permission or robots.txt rule was verified in this review. The direct robots.txt retrieval was unavailable to the review tool; do not infer permission from that failure.
- Decision: hold as an event-calendar reference only. Do not count it as match-level coverage, build a collector adapter, or use it to validate match fixtures/results until a fresh downloadable snapshot, source lineage, robots/access rules, and comprehensive per-match coverage are independently verified.

## Additional candidate screening — 2026-11-17

### OpenFootball football.db / community index repositories — not independent

- The OpenFootball support material describes `football.db` as a volunteer-maintained public-domain dataset with no fixed update schedule or guarantee; updates depend on community contributions. It belongs to the same OpenFootball project family and therefore cannot independently corroborate OpenFootball fixture or result freshness.
- The `withqwerty/open-football` repository is a curated index of datasets and tools, not an independent match-data provider. It points back to already reviewed sources, including OpenFootball, footballcsv, and restricted Football-Data.co.uk.
- Decision: do not count either item as a new provider or independent corroboration. OpenFootball family repositories may still be evaluated as coverage extensions, but must retain the same family-level provenance and freshness caveats.
- References: https://github.com/openfootball/help ; https://github.com/withqwerty/open-football

### FootballAPIs catalogue — not a match-data source

- https://footballapis.com/api/ describes itself as a read-only catalogue of football-data API providers, plans, endpoints, and reachability checks. Its published JSON describes providers rather than publishing fixtures, results, or match statistics.
- Decision: useful as a discovery index only. It does not itself qualify as an independent football-data source. Any listed provider must be reviewed individually against the project's no-key, rights, access, freshness, and coverage gates.

### Screening outcome

- No newly reviewed candidate in this pass qualifies as an independent current-season match-data source with verified permission for the project's intended automated and prediction/AI use.
- `open-matchday` remains excluded because its README states non-commercial use only and discloses restricted upstream providers, including Football-Data.co.uk for match statistics.
- OpenLigaDB remains the strongest documented no-key API candidate under the approved scope expansion, but remains quarantined: the La Liga competition roster is contaminated and a Premier League score conflict has been independently corroborated. It is not promoted to `validated` or `active`.
- Next gate: continue with read-only, source-native OpenLigaDB reconciliation and screen genuinely independent sources; do not lower the acceptance criteria to fill the provider count.


### SportScore public API — discovered; held pending scope clarification (reviewed 2026-11-17)

- Developer portal: https://sportscore.com/developers/ and API reference: https://sportscore.com/developers/api/.
- Documented interfaces: the portal describes anonymous JSON endpoints for fixtures by UTC calendar day (with competition, team and status filters), team schedules, match details, standings, top scorers, player statistics and brackets. The reference documents approximately 10,000 free requests per 24 hours per IP for anonymous access and 60-second edge caching. The REST v1 reference separately describes approximately 15 requests/second anonymously.
- API-specific terms: https://sportscore.com/developers/terms/ (last updated 2026-04-23) state that the free tier is key-free and available to personal projects, open-source projects, non-commercial tools, and early-stage commercial projects that display a visible, crawlable, dofollow “Powered by SportScore” link on every surface using the data. The terms allow caching responses and combining data into derived analytics/products.
- Material restrictions: the API terms prohibit scraping/mirroring/rehosting raw responses as a competing sports-data feed and prohibit redistribution of bulk datasets. They disclaim an SLA and guarantee of accuracy; SportScore says its data is aggregated from a range of upstream providers. These conditions mean the API must not be treated as an unrestricted bulk CSV source.
- Scope ambiguity: the API terms' free-tier grant expressly describes endpoints under `/api/widget/`, while the API reference also documents REST v1 endpoints under `/api/v1/`. Do not assume the same permission/rate limits apply to every documented route until confirmed.
- Project-specific unresolved point: the engine's required workflow stores collected records in long-lived CSV datasets for downstream analytics/model evaluation. The published terms allow caching and derived analytics but do not clearly answer whether private long-term CSV archival and model-training use of bulk fixture/result records are permitted, or whether that would constitute prohibited bulk mirroring. Obtain written clarification from SportScore before implementing an adapter or storing its records.
- Coverage has not yet been independently probed. The docs describe date-scoped fixtures and team schedules, but no 20-competition current-season coverage matrix, source-native update cadence, result reconciliation, or player/injury availability qualification has been completed. Do not count this source toward configured, observed, validated or active competition coverage yet.
- Decision: `discovered` / `held`; no ingestion, CSV writes, source promotion, or prediction use. Reassess only after written confirmation of endpoint scope, internal storage/model-training permission, attribution obligations and the intended request cadence, followed by a read-only coverage/freshness probe and independent fixture/result reconciliation.


### Additional M2 candidate screen — Flashscore, Sofascore and Football API (reviewed 2026-11-17)

#### Flashscore / third-party Flashscore scraper — excluded pending express written consent

- Candidate wrapper: https://github.com/clearfetch/flashscore-football-scraper. Its README advertises broad fixtures/results and detailed match statistics and says it retrieves Flashscore's feed without a login or API key.
- This repository is a third-party scraper, not an independently licensed data provider. Its technical ability to read a public feed does not establish permission to collect or reuse the underlying data.
- Flashscore's published Terms of Use state that the service is for personal use, prohibit automated requests that burden its servers, and prohibit embedding, aggregating, scraping or recreating site content without express consent. The terms also protect database content against extraction/re-utilisation of a substantial part without express consent.
- Flashscore's own FAQ identifies Opta as its primary football data provider, so the scraper is not an independent source of football facts either.
- Decision: **exclude from implementation unless Flashscore/Livesport provides explicit written permission** covering automated retrieval, long-term CSV storage, derived analytics and AI/prediction use. Do not reverse-engineer or call internal feeds.

References:
- Flashscore/Livesport Terms of Use: https://www.livesport.eu/terms-of-use/en
- Flashscore data FAQ: https://www.flashscore.com/faq/data/
- Third-party scraper README: https://github.com/clearfetch/flashscore-football-scraper

#### Sofascore — excluded pending express written consent

- Sofascore's Terms & Conditions, sections 2.8–2.9, protect its database against extraction or reuse of a substantial part without express consent and prohibit automated requests that overload its servers, reverse engineering, and scraping/aggregation/reproduction without consent.
- Decision: **not an eligible website adapter** under current permissions. Reconsider only if written permission explicitly covers the project's collection and intended reuse.

Reference: https://www.sofascore.com/terms-and-conditions

#### Football API (footballapi.org) — not eligible for the no-key CSV engine

- The published terms dated 2026-10-21 set the complimentary plan at 10 calls/minute and 50 calls/day using a complimentary key; this is not a keyless source.
- The terms prohibit reselling, redistributing or republishing the data in bulk, downloading it in bulk to rebuild the collection, or using it to build a competing product. Those restrictions conflict with this engine's portable long-lived CSV repository and intended downstream data use.
- Decision: **exclude** from this project. Do not create an account or request a key as a workaround.

Reference: https://footballapi.org/terms

#### Screening outcome

None of these candidates passes the existing M2 acceptance gates. No adapter, provider observation, CSV ingestion, canonical mapping, source promotion or prediction use is authorized by this review. Continue searching for independently maintained sources whose own rights and access rules expressly permit automated collection, durable storage and the intended analytics/AI use.


### Additional M2 lineage screen — CSV mirrors and aggregators (reviewed 2026-11-17)

#### open-matchday — excluded (reconfirmed)

- The repository advertises 75 competitions, daily CSV publication, fixtures/results and match statistics, but its own README explicitly limits the compilation to informational, non-commercial use.
- Its source table names Football-Data.co.uk, ESPN, FotMob, Soccerway, OpenLigaDB and fixturedownload; the README expressly warns that the compilation's terms do not override upstream provider rights. Its match-statistics coverage is attributed in part to Football-Data.co.uk, which this project excludes.
- Decision: do not ingest or count it as an eligible source. A downloadable CSV does not grant commercial/AI reuse rights to upstream data.
- Reference: https://github.com/oladeeayo/open-matchday

#### xGTables — not independent; upstream is Sportmonks

- Its 2026/27 football tables and fixture downloads explicitly state that data is provided by Sportmonks.
- It is a downstream publication of an existing provider, not a distinct source that can independently corroborate Sportmonks or OpenFootball.
- Decision: do not count it as an independent provider. No ingestion is approved.
- Reference: https://www.xgtables.io/data/

#### BTTS.football — not an independent current-season source

- Its data-source disclosure says historical completed-season tables use OpenFootball, while the in-progress season and ten-season history use a paid feed. It does not provide an independent no-key source for the current season.
- Decision: do not count it as an independent no-key source. Derived statistics are not permission to collect underlying match-level data.
- Reference: https://btts.football/data-sources/

#### Apify football fixture actors — not independent and/or not free for scheduled engine use

- The reviewed conserving_celerytop/open-football-fixtures-api actor states that it reads public-domain OpenFootball files. It is a wrapper around the existing OpenFootball lineage, not an independent provider.
- The reviewed boliveira/football-open-data actor advertises a per-1,000-row charge and aggregates open-licensed sources. It does not meet the no-cost direct-source objective and still requires upstream lineage and licence checks per source.
- Decision: discovery/processing wrappers do not create source independence. Do not add either actor as a provider or pay for access.
- References: https://apify.com/conserving_celerytop/open-football-fixtures-api ; https://apify.com/boliveira/football-open-data

#### football.json and its downstream mirrors — same OpenFootball lineage

- The football.json README states that its daily 05:00 UTC regeneration consumes upstream OpenFootball Football.TXT datasets, and that the upstream files themselves are not automatically updated daily.
- Daily regeneration of a mirror is not evidence of daily source freshness. Do not count it as independent corroboration or as a freshness fix.
- Reference: https://github.com/openfootball/football.json

#### Screening outcome

No candidate in this screen passed the M2 independence, rights, access, current-season freshness and reconciliation gates. Do not ingest any of these datasets or promote their competitions. Keep searching for an independently maintained source with express permission for automated collection, durable private storage and the intended analytics/AI use.


### Additional M2 candidate review — SportScore and TheSportsDB (reviewed 2026-11-17)

#### SportScore documented public API — discovered / held; no probe or ingestion

- Official developer portal: https://sportscore.com/developers/ ; API reference: https://sportscore.com/developers/api/ ; API-specific terms: https://sportscore.com/developers/terms/ .
- The API reference documents keyless JSON endpoints under `/api/widget/`, including live/recent matches, individual match details, team recent/upcoming schedules (up to 30), standings, top scorers, player statistics and brackets. The developer portal advertises approximately 10,000 requests per 24 hours per IP and 60-second edge caching.
- The free-tier terms (last updated 2026-04-23) expressly cover `/api/widget/`, require a visible, crawlable, dofollow "Powered by SportScore" link on every screen/page using the data, and permit caching API responses in the project's own infrastructure, combining data into derived analytics, and building/monetising applications with the attribution badge.
- The same terms prohibit scraping/mirroring/rehosting raw responses as a competing sports-data feed, redistribution of bulk datasets, and evasion of rate limits. The API reference separately documents REST v1 routes; the free-tier terms do not expressly extend to those routes. Do not call undocumented or out-of-scope routes.
- Material project fit gap: the documented widget endpoints do not yet demonstrate a complete current-season competition-wide fixture/result export. Team schedules are capped at 30 and require team slugs; the live/recent matches endpoint is not evidence of full-season history. No current-season coverage matrix, source-native freshness probe, or independent fixture/kickoff/score reconciliation has been completed.
- The terms expressly allow caching in own infrastructure and derived analytics, but do not expressly settle the project's specific use of a long-lived private CSV archive as a model-training corpus. Obtain written clarification on private durable CSV retention and model-training use, and confirm the intended endpoint scope, before any probe that stores observations or any adapter.
- Decision: `discovered` / `held`. It is the strongest current strictly keyless API lead, but it is not a validated source and receives no coverage credit. No adapter, request workflow, CSV write, mapping, training, or prediction use is approved.

#### TheSportsDB public v1 API — excluded under strict no-key requirement

- Official API documentation: https://www.thesportsdb.com/API.php ; official terms: https://api.thesportsdb.com/docs_terms_of_use.php .
- The service publishes a shared public v1 key (`123`) that requires no account or signup. Its free tier advertises 30 requests per minute and endpoint-specific result limits. Its terms (last updated 2026-09-17) permit copying and modifying content returned by official API endpoints, subject to artwork and third-party rights.
- Although no personal key or account is required, requests still require the shared API-key value. The project requirement is strict no sports API keys, so this is not a qualifying keyless source.
- Decision: exclude from this project; do not add the shared key, build an adapter, or count its coverage.

#### Screening outcome

No newly reviewed candidate passes all M2 gates. SportScore remains held pending written clarification and a later read-only coverage/freshness probe; TheSportsDB fails the strict no-key condition. Do not relax the source requirements or promote either candidate.

### Additional M2 rights screen — official league sites and WorldFootball.net (reviewed 2026-11-17)

#### Premier League official website — excluded absent prior written approval

- Official terms: https://www.premierleague.com/en/terms-and-conditions .
- The terms reserve copyright, database and related rights in the website and its content. They permit reasonable private/personal downloading and forwarding for private/personal use, but prohibit other reproduction, reuse or redistribution, including creating a database containing material downloaded or otherwise obtained from the site, and prohibit commercial use, unless prior written approval is obtained.
- The official statistics clarification identifies Opta/Stats Perform as the collector of Premier League performance data; this is not a grant to extract or reuse those statistics.
- Decision: exclude from automated CSV collection and prediction/AI use unless the Premier League provides express written permission covering automated extraction, durable storage, and intended downstream use. No scraping or probing performed.

#### Bundesliga official website — excluded for automated collection and AI training

- Official legal notice: https://www.bundesliga.com/en/bundesliga/info/legal-notices ; registered-content terms: https://www.bundesliga.com/en/bundesliga/info/terms-of-use-services .
- The legal notice expressly reserves text-and-data-mining rights and says automated programmes, bots or similar technologies may not access, analyse or download website content, specifically including use for training AI systems.
- The registered-content terms repeat the automated-access/TDM restriction for registered products and content.
- Decision: exclude automated extraction and AI-training use. Do not attempt to route around the restriction via browser automation, undocumented endpoints or third-party mirrors.

#### WorldFootball.net — excluded for intended project use

- Official terms: https://www.worldfootball.net/terms/ .
- The terms restrict platform/content use to personal, non-commercial purposes unless express permission is granted.
- Decision: exclude from the project's automated, durable CSV collection and downstream prediction/AI use absent express written permission. No scraping or probing performed.

#### Screening outcome

These official sites are useful for human reference and, where applicable, manual verification under their terms; they are not qualifying automated collection sources for this project on the reviewed terms. No adapter, scrape, CSV ingestion, or source promotion is authorized. Continue screening for sources with affirmative reuse permission rather than treating public visibility as permission.


### OpenLigaDB representative score spot-check — 2026-11-17 (partial evidence; not validation)

A read-only review of the first combined collection artifact (openfooty-csv-44060793385, artifact ID 14316714630) selected six completed OpenLigaDB observations from the Premier League and Bundesliga. The stored rows all remain result_verification_status=unverified; this review does not change that field or authorize ingestion/promotion.

| Competition | OpenLigaDB match ID | Fixture (source order) | Stored UTC kickoff | Stored After90Minutes score | Independent comparison reference |
|---|---:|---|---|---:|---|
| Premier League | 86618 | Arsenal — Hull City | 2026-11-07 15:00Z | 1–0 | Sky Sports 2026-11-07 scores; RTÉ Premier League results |
| Premier League | 86626 | Nottingham Forest — Manchester City | 2026-11-07 17:30Z | 3–1 | Sky Sports 2026-11-07 scores; RTÉ Premier League results |
| Premier League | 86625 | Manchester United — Aston Villa | 2026-11-08 16:30Z | 4–4 | Manchester United official match report |
| Bundesliga | 83228 | Borussia Dortmund — SV Elversberg | 2026-11-07 14:30Z | 2–1 | DFB data centre; Bundesliga official match report |
| Bundesliga | 83233 | 1. FSV Mainz 05 — FC Bayern München | 2026-11-07 14:30Z | 1–2 | CBS Sports Bundesliga schedule |
| Bundesliga | 83231 | TSG Hoffenheim — FC Schalke 04 | 2026-11-08 18:30Z | 2–1 | Football Web Pages German Bundesliga results |

Reference URLs:
- https://www.skysports.com/football-scores-fixtures/2026-11-07
- https://www.rte.ie/sport/results/soccer/premier-league/36781/results/
- https://www.manutd.com/en/matches/mens-team/manchester-united-v-aston-villa-fc-premier-league-20261108
- https://datencenter.dfb.de/en/data-center/bundesliga/2026-2027/9/2419395
- https://www.bundesliga.com/en/bundesliga/news/borussia-dortmund-elversberg-match-report-highlights-matchday-9-39919
- https://www.cbssports.com/soccer/bundesliga/schedule/20261107/
- https://www.footballwebpages.co.uk/german-bundesliga/fixtures-results

All six stored final scores matched the independent references consulted. This is a small, manually selected sample, not a random or exhaustive audit. The review checked match date/team pairing and final score only; it did not validate exact kickoff times, all result semantics, season-wide completeness, or every source record. It does not establish an error rate or prediction readiness.

Decision: retain OpenLigaDB as probe_only with provider observations quarantined. No result, fixture, standings, or team-performance data is promoted. Continue the broader fixture/kickoff/score audit. The separate La Liga roster contamination finding (four foreign clubs and 140/380 affected fixtures) remains unresolved.


### OpenLigaDB / OpenFootball overlapping-result reconciliation — 2026-11-17 (cross-source evidence, not source validation)

A local, read-only comparison was run against artifact 14316714630. OpenLigaDB observations were joined to OpenFootball canonical fixture/result rows by exact fixture date and ordered home/away team identity after documented club-name alias normalization. This deliberately did not compare kickoff clock times because the OpenFootball fixture artifact has no timezone field; it also does not treat OpenFootball as ground truth.

| Competition | Exact date + ordered-team overlaps | Matching final scores | Score conflicts |
|---|---:|---:|---:|
| Premier League | 40 | 39 | 1 |
| Bundesliga | 33 | 33 | 0 |
| La Liga | 42 | 42 | 0 |
| **Total** | **115** | **114** | **1** |

The sole score conflict is OpenLigaDB match ID 86558, AFC Bournemouth vs Brentford, 2026-09-12. OpenLigaDB's After90Minutes result is 2–1; the overlapping OpenFootball result is 2–2. Independent primary/authoritative references from Brentford FC and the Premier League, plus BBC Sport and Sky Sports, confirm the final score was 2–2:
- https://www.brentfordfc.com/en/matches/mens/bournemouth-v-brentford-premier-league-20260912
- https://www.premierleague.com/en/match/2645225/bournemouth-vs-brentford/highlights
- https://www.bbc.com/sport/football/live/cj62e519x7zpt
- https://www.skysports.com/football/bournemouth-vs-brentford/stats/559475

This is direct evidence of at least one incorrect OpenLigaDB result in the sampled overlapping set. The 114 agreements are cross-source agreement only, not independent proof of correctness. The sample is bounded by available OpenFootball result rows (whose own collection audit reports stale latest results and many missing past results), and exact kickoff time/timezone was not checked. The comparison does not validate all 290 OpenLigaDB result-bearing rows or all 1,066 observations.

Decision: retain OpenLigaDB as probe_only; all observations remain quarantined. Never overwrite or select a result solely by provider priority. Store both source observations, flag conflicts, and require independent adjudication before any canonical result or prediction use. This supplements the separate LaLiga roster failure (four Dutch clubs; 140/380 fixtures affected).

### Additional M2 candidate — LiveScoreFootball / worldcup26.ir (discovered / held; reviewed 2026-11-17)

- Public API guide: https://worldcup26.ir/football-api
- API repository: https://github.com/rezarahiminia/livescoreFootball
- The API guide advertises public read endpoints without an API key, a database-backed REST service, fixture/result/standings/event endpoints, and 33 verified competitions. The API documentation describes configurable public rate limits and asks clients to cache responses.
- The API repository describes current verified club coverage as focused on England and Spain, with additional countries planned one at a time. It exposes stored schedules, results, scoreboard data, standings, clubs, match summaries and play-by-play. The different coverage claims (33 competitions in the guide versus England/Spain focus in the repository) need reconciliation before assigning coverage credit.
- Authentication descriptions are inconsistent across public materials: the API guide says no API key is currently required for public reads, while the older `worldcup2026` repository documentation describes bearer-token authentication for some `/get/*` endpoints. Confirm the exact currently public endpoints and access policy before any request automation.
- The ISC licence in the API repository applies to the software code. No separate licence or terms granting automated extraction, long-term private CSV storage, redistribution, or prediction/AI model-training use for the underlying football data were identified in this review. A public endpoint and an open-source server licence do not grant rights to the underlying provider data.
- The API repository says an external listener fetches upstream data into MongoDB, but the listener implementation and upstream source lineage are not identified in the reviewed public API documentation. Therefore independence from OpenFootball and any other restricted upstream feed is unverified.
- No automated probe, data download, scraping, or ingestion was performed. The site's exact robots/access policy, current endpoint authentication, per-competition current-season completeness, update recency, source-native IDs and data provenance have not been verified.
- Decision: `discovered` / `held`; no coverage credit, adapter, CSV write, mapping, training or prediction use. Before a read-only probe, obtain written clarification covering automated collection, durable private CSV retention and intended analytics/AI use; identify the upstream listener and data lineage; confirm the no-key public endpoint scope; and reconcile the published competition coverage. Do not use browser automation or undocumented routes to work around authentication or access controls.

#### Screening outcome

This candidate is a useful lead because it advertises keyless public fixture/result endpoints, but it does not currently satisfy the M2 rights, lineage, access and independently measured coverage gates. The M2 outcome remains unchanged: no new independent source is validated or active.

### Expanded OpenLigaDB / OpenFootball reconciliation — 2026-11-17 (reproducible diagnostic; not validation)

A second, more explicit alias pass was run against artifact openfooty-first-run.zip (artifact ID 14316714630). It expanded the Premier League alias set used in the earlier 115-row comparison and reproduced the full overlap with a deterministic, read-only script. The expanded pass identified five additional Premier League result overlaps that the earlier alias set had not matched. The updated comparison is:

| Competition | Exact date + ordered-team fixture overlaps | Completed score comparisons | Agreements | Conflicts |
|---|---:|---:|---:|---:|
| Premier League | 348 | 45 | 44 | 1 |
| Bundesliga | 272 | 33 | 33 | 0 |
| La Liga | 224 | 42 | 42 | 0 |
| **Total** | **844** | **120** | **119** | **1** |

The 844 fixture overlaps include scheduled fixtures and are not a coverage/completeness measure. Only 120 rows had an explicit OpenLigaDB After90Minutes score and an OpenFootball final score for comparison. The sole conflict remains OpenLigaDB match 86558, AFC Bournemouth–Brentford, 2026-09-12: OpenLigaDB 2–1 versus OpenFootball 2–2. The independently cited Brentford FC and Premier League match pages, BBC Sport and Sky Sports support 2–2 (see the references in the preceding reconciliation entry). The 119 agreements are not proof of correctness; OpenFootball is not ground truth and its own artifact is stale/incomplete.

The diagnostic uses exact competition, calendar date and ordered home/away identity with an explicit, season-scoped alias table; it excludes ambiguous duplicate keys and does not fuzzy-match unknown teams. It uses only the After90Minutes result kind, never halftime, extra-time or penalty results. The La Liga pass leaves 140 provider observation rows unmatched at the team-identity stage, corresponding to the previously identified foreign-team contamination. OpenFootball kickoff timezone is blank in this artifact, so exact kickoff instants cannot be reconciled from these files.

Historical implementation (removed 16 December 2026): src/openfooty/cross_source_audit.py, invoked by openfooty audit-openligadb. The daily collection workflow generated openligadb_cross_source_audit.json and openligadb_cross_source_audit.csv in the same artifact as the raw provider observations. The report explicitly retains source_status=probe_only and prediction_ready=false; it does not alter canonical CSVs or provider observations.

Decision: OpenLigaDB remains probe_only and quarantined. This is a repeatable cross-source diagnostic, not a source-accuracy certificate, legal approval, fixture-time verification, or permission to promote records.

### Football Charts — historical dataset discovered; live API held (reviewed 2026-11-17)

- Dataset: https://huggingface.co/datasets/Damir81/football-charts-results-goal-timing and DOI https://doi.org/10.5281/zenodo.22295583.
- The published historical results/goal-timing snapshot is licensed CC BY 4.0 with attribution. Its README describes roughly 77,000 matches across about 92 leagues and 42 countries, covering three recent completed seasons through July 2026. It contains full-time/half-time scores and goal minutes; it is not a current 2026/27 fixture feed.
- The dataset README documents known data-quality limitations, including rows where goal-minute counts disagree with full-time scores. Those records require independent validation before use.
- The Football Charts API documents keyless REST access at 25 requests/day per IP and coverage of current and previous seasons across 98 leagues. However, its published terms restrict free use to personal/research projects with attribution, prohibit raw-data redistribution, and require its Commercial plan for an app, site, bot or channel used by other people. The free API does not satisfy this project's public prediction-app use case. Do not infer that the historical snapshot's CC BY 4.0 licence also applies to API responses or API access terms.
- The provider's about page describes results and goal timings as its own data collected match-by-match, but the reviewed material does not identify the underlying match-data suppliers or establish independence from OpenFootball, OpenLigaDB or other providers. The API is updated daily but is not live; its documentation says upcoming fixtures are only a few days ahead.
- Decision: historical snapshot = discovered / held for possible historical-only evaluation after provenance and quality review; live API = excluded from the public-app pipeline under the current free-tier terms. No API requests, dataset download, scraping, CSV ingestion, adapter, or prediction use was performed. Do not count this candidate as an independent current-season source or as a source that has passed M2.

References reviewed:
- https://www.football-charts.com/developers
- https://www.football-charts.com/about
- https://www.football-charts.com/csv-downloads
- https://www.football-charts.com/data/quality
- https://huggingface.co/datasets/Damir81/football-charts-results-goal-timing

### martj42 international results — historical World Cup / AFCON candidate (reviewed 2026-11-17)

- Repository: https://github.com/martj42/international_results (`master`); pinned commit `b0948cb558c927c357db4067eac5b37b96d0e4bb` (2026-10-31T10:12:59Z).
- Licence: repository includes CC0 1.0. README says records were gathered from Wikipedia, RSSSF and individual football associations, but supplies no record-level citations. The repository is separate from the OpenFootball project family, but the rights/provenance of every upstream contribution cannot be established from the available material.
- Read-only audit report: [INTERNATIONAL_RESULTS_AUDIT_2026-11-17.md](INTERNATIONAL_RESULTS_AUDIT_2026-11-17.md). Retrieval timestamp: 2026-11-17T19:20:00+03:00. The report records pinned Git blob SHAs and SHA-256 hashes for the CSV files.
- Actual `results.csv`: 49,940 rows from 1872-11-30 to 2026-10-06, not the README's stale 49,459 rows through 2024. It contains 1,068 FIFA World Cup final-tournament rows, 8,771 World Cup qualifying rows, 845 African Cup of Nations final-tournament rows and 2,387 AFCON qualifying rows. The 2026 World Cup has 104 rows; the 2025 AFCON edition has 52 rows across December 2025 and January 2026.
- Quality findings: no missing scores or malformed dates, but one conflicting duplicate key (Tahiti–New Caledonia, 1974-02-17: 2-1 and 1-2). The CSV has no source-native match IDs, kickoff times, time zones, or upcoming fixtures. `shootouts.csv` has 700 rows, with 431 blank first-shooter values. `goalscorers.csv` has 47,914 rows and a nine-column schema that differs from the README; scorer/assist fields are incomplete.
- The original five-match FIFA/CAF spot-check was expanded with a 10-match 2026 FIFA World Cup knockout sample (10/10 matched) and an eight-match 2025 AFCON sample across group and knockout stages. Seven ordinary played results matched CAF; the final's 3-0 value matches CAF's later forfeit ruling, not the played 1-0 Senegal result. CAS heard Senegal's appeal on 8 October 2026 and expects a complete award at the end of November; the appeal remains pending as of 17 November. The source schema has no outcome-type field to distinguish played and administrative results.
- Decision: `discovered` / `held` for historical-only evaluation. Not validated, not active, not a future-fixture source, and no competition coverage credit. Do not add an adapter, ingest into canonical CSVs, train, or predict from this source until upstream rights/provenance, duplicate handling, and awarded-result semantics are resolved.


### Additional M2 downstream-aggregator screen — 4Futbol, Mon Sport Info, FootballRank and SportDex (reviewed 2026-11-17)

#### 4Futbol — not an independent source

- Source disclosure: https://www.4futbol.com/data-sources/ identifies OpenLigaDB (ODbL 1.0) and OpenFootball (CC0) as the underlying sources for its football scores, scorers, fixtures and tables.
- Its disclosure describes OpenLigaDB as community-entered, without editorial verification or a guarantee of accuracy, and OpenFootball as volunteer-maintained and updated approximately weekly.
- Decision: do not count 4Futbol as a new independent provider or corroborating source. Its displayed records inherit the same upstream lineage and limitations already recorded for OpenLigaDB and OpenFootball. No adapter, scraping, download or ingestion was performed.

#### Mon Sport Info — OpenFootball-derived export, not independent

- Dataset page: https://www.mon-sport-info.com/en/catalogue/matchs-championnats
- The page advertises downloadable CSV/JSON records for 13 European leagues, but explicitly identifies openfootball / football.db as the source and CC0 as the licence. The page reports an update date of 2026-07-21.
- Decision: this is a downstream export of the existing OpenFootball family, not an independent current-season source. It cannot corroborate OpenFootball freshness or scores and receives no new coverage credit. No download or ingestion was performed.

#### FootballRank — mixed-source dashboard, not an eligible independent feed

- Source page: https://economics-ai.etsii.upm.es/radar/sports/football/
- Its provenance panel identifies football-data.co.uk for domestic-league historical results/statistics, OpenFootball plus footballcsv for Champions League coverage, and Kaggle / martj42 for international results.
- Decision: this is a derived research dashboard, not a demonstrated primary provider with a separate reusable data grant. Its listed domestic feed inherits the project's existing Football-Data.co.uk exclusion; its OpenFootball/footballcsv and martj42 components inherit the lineage and rights/provenance limitations already recorded in this register. No adapter, download or ingestion was performed.

#### SportDex — discovery catalogue only

- Catalogue: https://sportdex.net/apis/
- It indexes football data APIs and describes OpenFootball as a public-domain, no-key dataset provider; it does not itself publish the underlying match fixture/result records as a separate provider.
- Decision: useful for discovering candidates, but not an independent football-data source and not eligible for ingestion or coverage credit.

#### Screening outcome

This screen found no new independent source that meets the project's strict no-key, rights, lineage, current-season coverage, freshness and corroboration gates. M2 remains open; no source status is promoted. The source register's existing quarantine and exclusion decisions remain unchanged.


### Sporting Events re-check — event-calendar scope confirmed (2026-11-17)

A further read-only review of the live catalogue and linked detail pages reconfirmed the earlier hold:

- The general index lists 653 football events, but the linked football detail page reports 171 fixtures and says it was last updated 2026-08-04.
- The Premier League detail page reports only three rows: “Premier League 2026-27 Season Opener”, “Premier League 2026-27 Opening Weekend”, and “Premier League Boxing Day 2026”. These are generic event entries, not individual home/away club fixtures; their kickoff-time fields are empty.
- The football detail page's schema says home/away teams are supplied only “where applicable”, consistent with a general event calendar rather than a complete match feed.
- The catalogue advertises free personal and commercial use with attribution. That permission statement does not resolve the separate gaps in source lineage, current freshness, complete club-fixture coverage, or automated retrieval rules.
- Decision: retain `discovered` / `held` for event-calendar reference only. Do not build an adapter, count this as competition coverage, or use it to verify fixture/result records. No CSV/JSON download, automated request, or ingestion was performed.

References reviewed:
- https://sporting-events.org/data/
- https://sporting-events.org/data/football/
- https://sporting-events.org/data/premier-league/


### OpenLigaDB official score spot-check — 10 additional observations (2026-11-17)

The read-only spot-check report [OPENLIGADB_OFFICIAL_SCORE_SPOTCHECK_2026-11-17.md](OPENLIGADB_OFFICIAL_SCORE_SPOTCHECK_2026-11-17.md) documents ten completed matches from the repeat artifact (five Premier League, five Bundesliga), selected at approximately even chronological intervals and compared against official club/league match reports. All ten `After90Minutes` scores agreed with the independent references.

This is targeted sample evidence only, not full-season validation or a provider-wide accuracy estimate. The earlier AFC Bournemouth vs Brentford conflict remains: OpenLigaDB match 86558 reports 2-1 while official match reporting records 2-2. Preserve and hold that conflict. OpenLigaDB remains probe-only and quarantined; no source/record promotion is made.


### OpenLigaDB La Liga official fixture-pair reconciliation — 2026-11-17

The retained 2026 `la1` snapshot was checked against the official LALIGA EA SPORTS 2026/27 calendar and club register. The 380 official ordered pairings passed structural checks (38 matchdays, 10 fixtures each, 20 clubs, 19 home and 19 away fixtures per club). Of 380 unique OpenLigaDB pairings, 240 exactly match the official calendar; all 140 unmatched rows contain at least one out-of-roster club (AFC Ajax, AZ Alkmaar, Excelsior Rotterdam or SC Cambuur). No unmatched row has two official-roster participants. The 240 are corroborated for pairing identity only; kickoff instants, scores, completeness and provider correction reliability remain unverified. All observations remain quarantined. See [OPENLIGADB_LALIGA_OFFICIAL_FIXTURE_RECONCILIATION_2026-11-17.md](OPENLIGADB_LALIGA_OFFICIAL_FIXTURE_RECONCILIATION_2026-11-17.md).


### OpenLigaDB La Liga official score spot-check — 2026-11-17

A systematic sample of ten matches selected at approximately even chronological intervals from the 69 completed observations whose participants and ordered fixture pairings match the official 2026/27 LALIGA roster/calendar was checked against official LALIGA matchday result pages or a match page. Only `After90Minutes` values were used. All ten scores agreed (10/10). This is a targeted sample, not full-season validation. The remaining 59 clean completed scores, 40 contaminated completed observations, kickoff instants, time zones and provider correction latency remain unverified. All OpenLigaDB observations remain quarantined and unverified. See [OPENLIGADB_LALIGA_SCORE_SPOTCHECK_2026-11-17.md](OPENLIGADB_LALIGA_SCORE_SPOTCHECK_2026-11-17.md).


### OpenLigaDB La Liga completed-score reconciliation — 2026-11-17

All 69 completed observations whose ordered pairings match the official 2026/27 LALIGA calendar were compared using only `After90Minutes` against official LALIGA matchday results for matchdays 1–11. **69/69 exact score agreements; zero disagreements.** The 40 completed observations involving out-of-roster clubs remain held, as do all 140 contaminated fixture rows. Kickoff UTC/timezone values, provider correction behavior and full-season completeness remain unverified. All 380 observations remain quarantined and unverified. Full match-level comparison: [OPENLIGADB_LALIGA_COMPLETED_SCORE_RECONCILIATION_2026-11-17.md](OPENLIGADB_LALIGA_COMPLETED_SCORE_RECONCILIATION_2026-11-17.md).


### OpenLigaDB La Liga contamination — catalogue identity checked (2026-11-17)

The 380-row snapshot carries the expected `la1` / league ID 4936 / season 2026 identity. OpenLigaDB's public 2026 catalogue lists LaLiga as `la1` / 4936 and Eredivisie separately as `ERE` / 6027. The four out-of-roster teams (AFC Ajax, AZ Alkmaar, Excelsior Rotterdam, SC Cambuur) are listed by the official Eredivisie organisation. This supports cross-league contamination within the fixture records, but does not prove whether the fault is upstream, in source editing, caching or our collector/import path. Next: compare provider-native single-match retrieval for affected IDs with raw collection evidence. No records are to be filtered or rewritten.


### OpenLigaDB La Liga provenance investigation — 2026-11-17

The retained 2026 La Liga snapshot's 140 out-of-roster records were compared against fresh season-level and single-match API responses. All 140 records matched on core fixture identity, kickoff, status, result JSON and last-update fields across the retained CSV and both endpoints. This supports contamination in the provider-native responses rather than a local CSV transformation. It does not establish how the records entered the provider database.

The raw-payload audit found that none of the 140 retained hashes matched the fresh payload hashes; the retained CSV lacks the original full JSON needed to attribute these differences. Current season and single-match raw payload hashes agreed for 139/140 records. The initial positional diff for match 85382 was subsequently resolved by a three-repetition read-only audit: the same three goal records and identical per-goal fields were present in both endpoints by `goalID`, but array order differed. No event-content mismatch was found. This does not validate competition membership or score correctness. No data is promoted; all OpenLigaDB rows remain quarantined.


The corrected, successful full provenance rerun is Actions run 44141785002 (artifact 14355166916). It reproduced 140/140 core-field matches and one raw-payload hash difference on match 85382. The subsequent repeated endpoint audit (run 44155045595, artifact 14360133868) established that the only semantic difference was goal-array ordering; all three goal records matched by `goalID`. See the qualification report for the complete evidence.


### Expanded public-source discovery — open-matchday, RadarFooty and BTTS (reviewed 2026-11-18)

This screen was prompted by the need to find additional coverage for fixtures, results and match statistics. It is a discovery/rights screen only; no candidate was downloaded, scraped, probed or ingested.

#### open-matchday — excluded from the project data pipeline

- Repository: https://github.com/oladeeayo/open-matchday
- Its README advertises daily CSVs for 75 competitions, upcoming fixtures, results, halftime scores, goals and selected shots/fouls/cards/corners. It is technically attractive as a coverage catalogue and as a schema/field-availability reference.
- Its own terms limit use to informational, non-commercial purposes and prohibit selling, sublicensing, charging for access or presenting it as a commercial data feed. The project must therefore not ingest it into a public/commercial prediction pipeline or treat its CSVs as an independently licensed data grant.
- The README identifies its inputs as fixturedownload, OpenLigaDB, an ESPN site API, football-data.co.uk, FotMob and Soccerway. Several upstream sources have already been excluded or held in this project because of terms, access restrictions or unclear rights. The compilation's terms explicitly do not override provider rights.
- It documents material limitations relevant to source validation: daily rather than live updates; fixed CET-1 kickoff offset that may be wrong by one hour in summer; derived gameweek values for some sources; uneven statistics coverage; and no xG, lineups, injuries or play-by-play.
- Decision: **EXCLUDED** for ingestion, training, prediction and independent corroboration. It may be consulted only as a discovery/schema reference without copying its data. Revisit only if the publisher supplies a new explicit licence and each upstream provider independently grants the required rights.

#### RadarFooty — downstream methodology reference, not a new provider

- Source/methodology page: https://radarfooty.com/en/sources-and-methods
- The site discloses multiple underlying sources including football-data.org and API-Football, and uses OpenFootball as a second copy for a limited Liga 1 check. It also uses Wikidata for stadium/coaching metadata and Open-Meteo for weather.
- The public methodology is useful as a design reference for recording source lineage and freshness, but the site is a downstream consumer/aggregator rather than a separately evidenced primary match-data grant. Its underlying sources do not become independently licensed through the dashboard.
- Decision: **NOT AN INGESTION SOURCE** and no independent-source credit. Individual underlying providers may be screened separately against their own terms and project requirements.

#### BTTS.football — downstream methodology reference; current-season feed is paid

- Source/methodology page: https://btts.football/data-sources/
- It documents OpenFootball CC0 snapshots for completed-season data and says it uses Football-Data.co.uk internally for reconciliation, while its current-season layer, ten-season history and upcoming fixtures come from a paid API-Football feed.
- Its public methods are useful references for immutable input hashes, explicit expected-fixture denominators, reporting missing/awarded/cancelled records and blocking publication on unresolved score differences.
- Decision: **NOT AN INGESTION SOURCE**. The site does not grant rights to its underlying inputs, and its live/current-season feed is paid. OpenFootball remains the same source family already in this project, not independent corroboration.

#### Permitted verification-source direction

For difficult competition identity, fixture and score checks, continue using authoritative competition/federation records as targeted read-only references where public access and terms permit: UEFA competition pages for UCL/UEL/UECL; Bundesliga/DFB Datencenter for German competitions; LALIGA's official calendar/results; and the relevant national federation or competition authority for other leagues. These references are **verification evidence**, not automatically approved bulk-collection adapters. Any automated adapter requires its own terms, robots/access and rights review first.

#### Screening outcome

No new independent, no-key, reusable current-season data provider was validated in this screen. No source status or competition readiness is promoted. This does, however, add explicit exclusions and reinforces the next gap-specific search: legally reusable match statistics and reliable kickoff/status metadata, rather than another downstream CSV mirror.

References reviewed:
- https://github.com/oladeeayo/open-matchday
- https://radarfooty.com/en/sources-and-methods
- https://btts.football/data-sources/
- https://btts.football/methodology/


### Expanded match-statistics source discovery — Cornerflick, World Football Database and dataset leads (reviewed 2026-11-18)

This screen targets the Layer 7 gap (possession, shots, corners, lineups and match events) and difficult fixture/result reconciliation. Discovery only: no candidate data was downloaded, scraped, probed or ingested.

#### Cornerflick — promising structured match-data candidate; HOLD pending upstream rights clarification

- Data catalogue: https://cornerflick.com/data ; editorial standards: https://cornerflick.com/editorial-standards ; about: https://cornerflick.com/about
- The catalogue advertises per-match JSON/CSV files for finished matches, per-season results CSV/JSON, timeline events, lineups/bench and team statistics including possession, shots and corners. It documents field omission rather than treating missing as zero, last_updated_at freshness metadata, and dated correction notes.
- The published compilation is CC BY 4.0, with requested attribution “Data by Cornerflick — cornerflick.com”. Critically, the page says the licence covers Cornerflick's compilation/selection/structure/annotation, while underlying match facts come from data providers that set their own terms. It asks bulk redistributors to check with both Cornerflick and those providers.
- Its editorial standards say live scores, lineups and statistics come from established data providers, but the reviewed public pages do not identify those upstream providers or establish their rights for durable CSV retention, model training or downstream commercial use.
- Decision: **HOLD / upstream_permission_pending**. It is the strongest new technical lead for Layer 7 discovered in this pass, but do not ingest or use it for training/predictions until Cornerflick identifies the upstream providers and confirms the required automated access, retention, model-use and commercial rights in writing. If permission is obtained, begin with a small read-only schema/freshness probe and source-specific provenance checks.

#### World Football Database — machine-readable discovery lead; HOLD for reuse rights

- Data access page: https://worldfootballdatabase.com/data-access/
- It publishes static, cacheable JSON resources for competition coverage, competitions, seasons, teams, search and selected recent matches. Coverage varies by competition/season.
- Its own data-access page explicitly says public accessibility does not grant blanket redistribution rights; records can combine its compilation work and upstream material under separate licences. It invites direct discussion about research, bulk data or an API.
- Decision: **HOLD / permission_pending**. Potentially useful for identity/competition discovery and selected recent-match cross-checks, but no bulk collection, persistence, training or prediction use until the site clarifies record-level provenance and grants the necessary rights. Do not assume the public JSON is an open dataset.

#### Gamblistics Lab football match data — research dataset lead; HOLD pending licence/provenance

- Dataset page: https://huggingface.co/datasets/gamblistics-lab/sport-statistics
- The listing describes EPL-focused recent-season JSONL data with match, team and player-level records and statistics intended for research into match outcomes and prediction markets.
- The visible dataset description does not establish an explicit reusable licence, exact upstream source lineage, automated update cadence, or permission for commercial product/model use.
- Decision: **HOLD / licence_and_provenance_pending**. No download or use until the dataset card/file metadata provides an explicit licence and upstream source disclosures sufficient for the project's intended use.

#### Paid / incompatible options noted, not pursued

- SportsDataVault advertises broad current-season match statistics and xG/event tables, but its published pricing includes paid archives/subscriptions; it is outside the no-startup-cost/no-paid-feed constraint. No purchase or access attempt.
- Soccer Data API advertises fixtures, live scores, lineups, events and detailed statistics, but its terms require an active account/plan and prohibit raw data redistribution; it is not a no-key, free durable-CSV source. No account or API key created.

#### Decision and next action

Cornerflick is the next best Layer 7 lead to qualify, but it is **not approved** until upstream rights are confirmed. World Football Database and Gamblistics Lab remain held. No provider was activated, no source status was promoted, and no canonical/training/prediction data changed. The next step is to seek written permission/provenance clarification for Cornerflick while continuing OpenLigaDB M3 verification and the existing SportScore permission/schema work.

### Additional M2 candidate screen — LiveScoreFootball / worldcup26.ir (reviewed 2026-11-18)

#### LiveScoreFootball — promising no-key England/Spain API; HOLD pending data rights and upstream lineage

- Public API guide: https://worldcup26.ir/football-api ; API docs: https://worldcup26.ir/api-docs/ ; source repository: https://github.com/rezarahiminia/livescoreFootball
- The repository describes public read endpoints without an API key currently required and documents stored fixtures/results, scoreboard/live status, standings, match summaries, clubs, and play-by-play. It states that current verified coverage focuses on England and Spain, including Premier League, EFL competitions, FA Cup, LaLiga, LaLiga 2, Copa del Rey and women's competitions.
- The service architecture explicitly separates its customer API from a separate external listener that fetches upstream data and writes normalized MongoDB documents. The public README and upstream-data contract do not identify the actual upstream provider(s), the listener repository, or record-level source lineage. Therefore, its LaLiga coverage cannot yet be treated as independent corroboration of OpenLigaDB or another source.
- GitHub repository metadata reports no recognized repository licence; the README's ISC statement concerns the software code, not a demonstrated licence for the underlying match records. No explicit data redistribution, durable storage, model-training or commercial-use grant was found in the reviewed public material.
- The repository was created in February 2026 and last pushed in September 2026; the public README says additional leagues are enabled only after their data coverage is verified. That is a useful engineering approach, but it does not substitute for our own live coverage/freshness and quality checks.
- Decision: **HOLD / upstream_lineage_and_data_rights_pending**. This is a promising candidate for a later read-only LaLiga and Premier League coverage probe only after the operator identifies each upstream provider and confirms in writing the required automated access, long-term CSV retention, model-training/derived analytics and commercial product rights. Do not ingest, mirror, use for prediction, or count it as independent corroboration before those gates pass. No API request or data download was made in this screen.

#### SportScore public API — no-key access confirmed; existing hold unchanged

- API-specific terms (last updated 2026-04-23): https://sportscore.com/developers/terms/ ; API reference: https://sportscore.com/developers/api/
- The API-specific terms allow the free public API without a key for personal/open-source/non-commercial projects and early-stage commercial projects that display a visible, crawlable, dofollow “Powered by SportScore” link on every surface using the data. They allow caching and derived analytics, but prohibit rehosting raw responses as a competing feed and redistribution of bulk datasets. The terms state approximately 10,000 requests per 24 hours per IP and no SLA.
- SportScore says its records are aggregated from multiple upstream providers and do not guarantee accuracy. The outstanding question for this project remains whether private, long-lived CSV archival and model-training use of bulk match records fit the permitted caching/derived-analytics terms.
- Decision: **HOLD / written_scope_clarification_pending**, unchanged from the earlier register entry. Do not treat it as an unrestricted bulk CSV source or activate an adapter until the provider confirms the project's exact storage and model-use case in writing.

#### Screening outcome and source decision

No replacement source is approved in this screen. LiveScoreFootball remains a technical candidate, not a qualified data provider; SportScore remains held under its API-specific terms. OpenLigaDB La Liga remains quarantined following the reproduced live stale-status and competition-contamination failures. Continue using official LALIGA pages as targeted verification references only, not as an automated bulk ingestion feed. No provider status, competition readiness, canonical data, training data or prediction inputs are changed.


### LiveScoreFootball — technical provenance and data-rights follow-up (2026-11-18)

- Canonical API site: https://worldcup26.ir/football-api; backend repository: https://github.com/rezarahiminia/livescoreFootball.
- The repository README says the public API is a read-only MongoDB delivery layer. A separate external listener fetches upstream data and writes normalized documents; the customer API does not call upstream providers. The README does not identify that listener project or name the upstream provider(s).
- The public service's `/service-info.json` implementation explicitly reports `dataLicense: 'No separate football-data license is asserted.'` Its `AI-DATA-GUIDE.md` separately states that the ISC source-code licence does not grant or assert ownership of third-party football facts, names, marks, logos or media.
- The website advertises no API key for public read endpoints and the repository README describes current verified coverage as England and Spain, including Premier League, EFL competitions, FA Cup, LaLiga, LaLiga 2, Copa del Rey and women's competitions. These are coverage claims, not independently measured OpenFooty qualification evidence.
- The API stores snapshots in MongoDB and exposes coverage/freshness metadata; its own guide warns that stored values are not guaranteed real-time and that absent fields must not be inferred.
- Decision remains **HOLD — no ingestion**. Do not treat the ISC code licence, public endpoint accessibility, or no-key access as a data-use grant. Before any read-only data probe or adapter, obtain (1) the exact upstream listener repository and provider list, (2) upstream terms/licences covering durable CSV storage, AI/model training, derived outputs and commercial use, and (3) confirmation that automated API access/caching is permitted. If those rights cannot be documented, reject the source for this project.
- No credentials, customer data, raw football records or third-party payloads were accessed or retained during this technical source-code review.
- Evidence reviewed: `rezarahiminia/livescoreFootball` README, `index.js` service-info response definition, `AI-DATA-GUIDE.md`, `UPSTREAM-LIVE-DATA.md`, and `package.json` (retrieved 2026-11-18). The upstream contract is intentionally provider-neutral and does not supply the missing lineage.



### Official Saudi Pro League and CAF sources — terms reviewed (2026-11-18)

#### Saudi Pro League official fixtures and results — excluded absent written permission

- Official 2026/27 schedule announcement: https://www.spl.com.sa/en/news/spl-announces-2026-27-rsl-fixture-schedule. The SPL states that the Roshn Saudi League season contains 306 matches across 34 rounds.
- Official fixtures/results page: https://www.spl.com.sa/en/fixtures-results.
- Website terms (last updated 2025-07-31): https://www.spl.com.sa/en/terms-and-conditions.
- The terms expressly prohibit, without prior written permission, automated systems such as robots, spiders and offline readers that send large numbers of requests; they also prohibit reverse engineering/exploring the service beyond typical user activity. They prohibit copying, reproducing, modifying, distributing or creating derivative works from site content for public or commercial purposes without prior written consent.
- Decision: **REJECT for automated collection unless SPL grants written permission** covering automated retrieval, retention, derived data and intended model use. Do not inspect undocumented endpoints, scrape the fixture pages, or use a third-party mirror to bypass these restrictions. The 306-match schedule announcement is coverage evidence only, not an ingestion permission.

#### CAF official AFCON content and feeds — display-only scope; not an internal model-data grant

- CAF 2027 qualifier schedule/results reporting: https://www.cafonline.com/afcon2025/news/totalenergies-caf-afcon-pamoja-2027-md-1-2-qualifiers-fixtures-kick-off-times-and-venues/.
- CAF Terms of Service: https://www.cafonline.com/en/terms-of-service/.
- Section 4.1 limits CAF Content to access/use on CAF Digital Platforms and grants a limited, revocable licence for private, non-commercial use. Section 4.9 grants a separate, non-transferable, royalty-free licence to display CAF feeds/CAF APIs on a website subject to attribution and other conditions; it does not expressly grant bulk local storage, redistribution, AI training or commercial model use. Third-party content may require separate rights-holder permission.
- Decision: **HOLD / not eligible for OpenFooty CSV or model ingestion on the public terms reviewed**. A narrow website-display permission is not a general data-engine licence. Obtain written permission expressly covering automated retrieval, durable storage, derived features, model training and commercial use before any adapter or record collection.


### Additional no-key source screen — Flashscore scraper and lower-division gaps (reviewed 2026-11-18)

#### Clearfetch Flashscore scraper — reject absent express permission

- Candidate code: https://github.com/clearfetch/flashscore-football-scraper. Its README advertises no-login/no-key access to fixtures, results, stage-aware scores, match events, lineups and detailed statistics including xG, possession, shots and corners.
- The repository has an MIT licence for the scraper software only. It does not grant rights to Flashscore/Livesport's underlying database or football data.
- Flashscore/Livesport Terms of Use expressly prohibit extraction or public use of a substantial part of the database without explicit consent, automated requests that burden its servers, and scraping/aggregating/recreating content without express consent. Flashscore's own FAQ identifies Opta as its primary football data provider. See https://www.livesport.eu/terms-of-use/en and https://www.flashscore.com/faq/data/.
- The scraper README describes automatic feed-signature discovery and feed access. OpenFooty will not run it, inspect undocumented endpoints, bypass restrictions, or rely on the MIT code licence as data permission.
- Decision: **REJECT absent express written permission** from the relevant rights holders covering automated retrieval, durable CSV storage, model training/derived analytics and commercial use. This is not an eligible replacement at present.

#### OpenFootball 2026/27 lower-division files — no current file found in configured JSON release

- Read-only GitHub directory inspection of https://github.com/openfootball/football.json/tree/master/2026-27 on 2026-11-18 found the eight configured files already listed in this register; it did not contain `es.2.json` (Segunda División), `it.2.json` (Serie B), or `fr.2.json` (Ligue 2). GitHub path-specific commit queries for those three files returned no commits.
- The project README's historical/general league list includes these competitions, but that does not demonstrate a current 2026/27 file. Do not count them as current-season coverage until a season file actually exists and passes freshness and quality checks.
- Decision: **no coverage change**. Recheck the upstream country repositories for later 2026/27 additions, but do not assume the general league catalogue means the current season is published.

#### Other screened leads — not eligible under current constraints

- `open-matchday` advertises 75 competitions and match statistics, but its own README limits use to informational/non-commercial projects and identifies Football-Data.co.uk among the upstream providers for match statistics. Its compilation licence does not override upstream terms. Existing exclusion remains in force; do not ingest or mirror it.
- `footballapi.org` documents a complimentary-key endpoint for match statistics. It requires an API key, so it is outside the no-key requirement and is not pursued.
- `footballcsv` and third-party OpenFootball exports remain the same underlying OpenFootball data family, not independent corroboration.

#### Screening outcome

No new source passed the combined rights, provenance, access, no-key and intended-use gates in this screen. No source was activated, no candidate received competition-coverage credit, and no canonical CSV, training set or prediction input was changed. Continue seeking written permission for held candidates and genuinely open alternatives; keep Layer 7 match statistics blocked until a qualified feed is demonstrated.


### Historical event-data candidate — Wyscout Soccer Match Event Dataset (reviewed 2026-11-18)

- Primary publication: Pappalardo et al., “A public data set of spatio-temporal match events in soccer competitions,” *Scientific Data* (2019), https://doi.org/10.1038/s41597-019-0247-7. The paper identifies the public Figshare collection and states that the dataset is released under **CC BY 4.0**.
- Documented coverage: 2017/18 seasons of the English Premier League, Spanish La Liga, Italian Serie A, German Bundesliga and French Ligue 1, plus the 2018 FIFA World Cup and UEFA Euro 2016. The publication reports approximately 1,941 matches, 3,251,294 events and 4,299 players.
- The paper describes a human event-tagging process with three operators per match (one per team and a supervising operator). This provides a traceable collection methodology, unlike an unattributed repackaging or a software-only licence.
- Potential value: event records may support independently derived historical counts/features such as shots, passes, fouls and event sequences, provided each feature is calculated only from documented event types and is labelled as derived. Do not claim that xG, possession or other aggregates are supplied unless the actual dataset fields support them; do not infer missing events or metrics.
- Limitations: this is a historical dataset, not a current-season or future-fixture source. Its five domestic leagues overlap existing competition discovery coverage, so it does not increase the 15/20 discovery count. Event-derived features are not automatically equivalent to provider-reported match statistics.
- Decision: **HOLD — historical-statistics candidate pending controlled schema and quality audit**. The publication and CC BY 4.0 statement justify further evaluation, but no records have been downloaded, ingested, normalized or promoted. Before any canonical CSV use, independently verify the Figshare item-level licence and file lineage, inspect the schema and event dictionaries, validate match/team identities and event completeness on a small controlled sample, and preserve original event values alongside any derived metrics. Attribute Pappalardo et al. and the dataset as required by CC BY 4.0.
- No competition readiness, provider status, training data or prediction inputs are changed by this screen.


### Qualification follow-up — source rights, lower-division gaps and Wyscout file lineage (reviewed 2026-11-18)

#### LiveScoreFootball / worldcup26.ir — upstream provenance remains undisclosed

- Rechecked the public API documentation and backend repository. The service remains a read-only MongoDB delivery layer; a separate listener populates it. Public documentation still does not name the listener repository or upstream provider(s), and the service-info contract says no separate football-data licence is asserted.
- The ISC licence applies to software, not underlying football records. No permission was found for durable CSV retention, model training, derived analytics or commercial use.
- Decision: **HOLD / reject for ingestion unless the operator supplies the listener source, provider-by-provider lineage and written rights covering automated retrieval, storage, AI/model use and commercial outputs**. No API probe or data download is authorised by this review.

#### SportScore — API-specific terms narrow the remaining question

- The API-specific terms (updated 2026-04-23) confirm no-key public access, approximately 10,000 requests per 24 hours per IP, and eligibility for early-stage commercial projects when every surface using the data displays a visible, crawlable, dofollow “Powered by SportScore” link.
- The terms expressly permit caching responses and monetising derived analytics, but prohibit mirroring/rehosting raw responses as a competing feed and redistributing bulk datasets. SportScore aggregates multiple upstream providers and does not guarantee accuracy.
- The terms do not expressly resolve whether OpenFooty's intended durable internal CSV archive of match-level records and subsequent model training fall within permitted caching/derived analytics. Contact: api@sportscore.com.
- Decision: **HOLD / written scope clarification required**. Ask specifically whether private, non-public, long-lived match-level CSV storage, retention after the API cache window, feature extraction and model training are permitted under the free tier; also ask whether any separate upstream restrictions attach to particular competitions. Do not bulk-export or train on SportScore data until the answer is recorded. If the product cannot show the required badge on every data-rendering surface, the free tier is not suitable without a separate commercial agreement.

#### Cornerflick — direct clarification channel identified; rights still incomplete

- Its data page continues to advertise per-match JSON, event timelines, lineups and statistics under a CC BY 4.0 compilation licence. Its own terms limit that licence to its compilation/selection/structure/annotation and say underlying facts remain governed by upstream providers. Editorial standards say match-feed data comes from established providers but do not identify them.
- Contact page identifies press@cornerflick.com for media, syndication and partnership enquiries and hello@cornerflick.com for general questions.
- Decision: **HOLD / upstream_permission_pending**. Request the provider names for the proposed competitions and written confirmation covering automated access, private durable CSV storage, derived metrics, model training, commercial prediction outputs and attribution. No sample file was downloaded and no source was activated.

#### Wyscout historical event collection — publication schema and file lineage strengthened; byte-level audit still pending

- Dataset collection: Pappalardo & Massucco, *Soccer match event dataset*, Figshare collection DOI https://doi.org/10.6084/m9.figshare.c.4415000 (collection version 5 is referenced by the public loader); research paper: https://doi.org/10.1038/s41597-019-0247-7. The paper states CC BY 4.0 and describes seven JSON datasets covering competitions, matches, teams, players, events, referees and coaches.
- Published file lineage identified by a public loader: matches archive https://ndownloader.figshare.com/files/14464622; events archive https://ndownloader.figshare.com/files/14464685; teams JSON https://ndownloader.figshare.com/files/15073697; players JSON https://ndownloader.figshare.com/files/15073721. These are file identifiers, not evidence that the current bytes have been downloaded or validated by OpenFooty.
- Published event schema includes eventId, eventName, subEventId, subEventName, tags, eventSec, id, matchId, matchPeriod, playerId, positions and teamId. Seven top-level event types are documented: pass, foul, shot, duel, free kick, offside and touch. Match records include competition/season IDs, kickoff, status, venue, score variants, team IDs and line-up/bench structures. Coordinates are percentages in a 0–100 attacking-team-relative frame.
- The paper reports approximately 1,941 matches, 3,251,294 events and 4,299 players, with human event tagging. This is publication-level declared coverage, not a verified count from an OpenFooty download. Event fields support event-derived counts and spatial/time features; they do not by themselves supply a provider-certified xG or possession field.
- A direct byte-level retrieval was attempted in this review but did not complete. Therefore archive integrity, actual per-file licence metadata, schema conformance, match/event referential integrity, per-match event counts, missing periods and identity mapping have **not** been independently checked.
- Decision: **HOLD / schema-documented candidate, not ingestion-qualified**. Next audit must download the exact Figshare files from the collection, record item-level metadata/licence, file sizes and SHA-256, inspect JSON top-level structures and event dictionaries, reconcile all match/team IDs, and run a controlled per-match completeness sample before any ingestion. Preserve raw Wyscout IDs and original fields; attribute Pappalardo et al. and Wyscout as required by CC BY 4.0.

#### Five target competition gaps — new leads screened, none qualifies yet

- **Segunda División, Serie B and Ligue 2:** AIDb publishes season result tables, but its pages explicitly identify the source family as OpenFootball football.json; these are repackaged views, not independent sources. FixtureDownload lists a 2026/27 Ligue 2 schedule, but its terms restrict downloads to personal/non-commercial use and prohibit commercial exploitation or storing content in another electronic retrieval system. It is therefore not eligible for OpenFooty's automated durable CSV/model use without written permission. No coverage credit is added.
- **Saudi Pro League:** the official SPL website's terms prohibit automated bulk requests and copying/distributing or creating derivative works from site content for public/commercial use without prior written permission. A third-party GitHub project publishes CSVs from the official Fantasy SPL API, but its repository is not itself a data licence and the underlying API's terms/rights were not established. Both remain excluded/held pending rights evidence.
- **AFCON 2027:** CAF publishes qualifier schedules and results, but its public terms provide limited platform/display permissions and do not expressly grant bulk local storage, AI training or commercial model use. The 2027 finals full match schedule has not yet been released. No CAF feed is approved; no coverage credit is added.
- Decision: **15/20 discovery coverage remains unchanged**. Do not count historical archives, duplicate mirrors, fixtures-only downloads with incompatible terms, or official pages with display-only rights as qualified current-season source candidates.

#### Layer 7 status

No newly reviewed candidate currently passes all of source lineage, automated access, durable retention, model-use rights and commercial-use requirements for detailed match statistics. Keep Layer 7 **BLOCKED**. Do not change source activation, canonical CSVs, training data, prediction inputs or competition readiness based on this research-only update.


### OpenFootball live-source recheck — 2026-11-18 (PR #123 CI artifact)

- Live smoke workflow run [44274810307](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44274810307) retrieved the eight configured 2026/27 JSON competitions and uploaded artifact [14413592832](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44274810307/artifacts/14413592832). Artifact SHA-256: `3619a9b8d77fd86bc791401c768587bec0c8a48f327439bbd67076e696fa3620`.
- Structural collection audit passed with zero errors: 8 competitions, 8 seasons, 156 teams, 2,916 fixtures, 441 completed results, 156 standings rows and 156 team-performance rows. All eight competition fixture catalogues were fully present.
- Freshness did not pass: the latest completed result in every competition remained 2026-09-20, 59 days before retrieval. The audit produced 16 warnings: one stale-result warning and one missing-past-result warning per competition. Across the eight leagues, 447 past-dated fixtures have no result row. Completed-result counts were PL 45/100 past fixtures, Bundesliga 33/81, La Liga 64/120, Serie A 50/110, Ligue 1 41/90, Championship 88/180, Eredivisie 62/108 and Primeira Liga 58/99.
- The CLI reports `passed=true` because freshness and missing past results are warning-only policy checks; this must not be interpreted as source freshness qualification. The same 21-day threshold remains failed in all eight competitions.
- Decision: **parser/structure pass, freshness fail; remain parser_tested / not validated / not active**. Do not use the 441 results as current model inputs or historical training until the stale result feed and 447 missing past results are resolved and independent reconciliation is repeated. The 2,916 fixtures are a catalogue observation only; kickoff timezone fields are blank in this source artifact and exact kickoff instants are not validated.

### Historical-source expansion review — 2026-11-18 (PR #129 candidate)

#### BrazilianFootball/Data — HOLD; underlying CBF data rights unresolved

- Repository: https://github.com/BrazilianFootball/Data
- The live repository README identifies CBF electronic match dockets as the source and describes the repository as scraped results plus scraper scripts. It provides season-level expected-versus-scraped counts for Copa do Brasil and Série A–D from 2013–2025.
- The repository's MIT `LICENSE` covers the code and associated software/documentation. It does not establish a licence or permission for the underlying CBF docket content, automated retrieval, durable storage, redistribution, model training or commercial use.
- The README itself reports incomplete seasons, including 2025 Copa do Brasil 121/122, Série B 375/380, Série C 214/216 and Série D 507/510. These are author-published counts, not independently measured row-level results. Earlier seasons also contain gaps.
- The README documents an event-time defect: added-time events are assigned to the final minute of the relevant half; the maintainer states this will not be corrected.
- The README links a sample CBF docket PDF, but the exact source terms and any permission covering systematic collection/reuse remain unestablished. Scraper code and data files have not been independently inspected in this pass.
- **Decision: HOLD — historical Brazil-only candidate, not an approved source.** Do not run the scraper or download data until CBF source rights/access and intended-use permission are established. No ingestion, canonical mapping, training, prediction or competition-coverage credit.

#### StatsBomb Open Data — HOLD pending express product-use clarification

- Repository: https://github.com/hudl/open-data
- The maintainer describes the release as selected competition/season data made available for research projects and genuine interest in football analytics. JSON includes competition/season metadata, matches, events, lineups and selected 360 data.
- The repository asks users publishing, sharing or distributing research, analysis or insights to attribute StatsBomb and use its logo. These requirements must be preserved if any permitted use is later confirmed.
- The published README does not expressly grant commercial model-training or commercial prediction-product rights. A public GitHub repository or repository-level software licence must not be treated as a blanket licence for the underlying event records.
- **Decision: HOLD.** Obtain written clarification from StatsBomb covering private durable storage, derived event features, model training, commercial prediction outputs, redistribution limits and attribution/logo obligations before downloading or using data for this project. Potentially valuable for a separately governed research evaluation; not an active production feed and not current-season-wide coverage.

#### schochastics/football-data — HOLD; Parquet byte-level audit incomplete

- Repository: https://github.com/schochastics/football-data
- The repository README states that `data/results/games.parquet` contains 1,237,935 games across 207 top-tier domestic leagues and 20 international tournaments, dated 1888–2023. GitHub's file view displays a size of 15.6 MB. These are publisher/platform metadata, not independently measured row counts.
- The documented codebook includes home/away names, date, goals, competition, team identifiers, country and continent fields, competition level, and `full_time` values `F`, `E` and `P`. The README says goal values include extra time and penalties.
- The repository identifies ODC-By as its licence. The author warns that older records contain errors and that team mergers, splits and dissolutions were not consistently resolved.
- The Parquet bytes were not successfully downloaded in this review. No schema, checksum, row count, missingness, duplicate/conflict profile, year/competition distribution or independent score sample has been measured by OpenFooty.
- **Decision: HOLD — historical benchmark only.** Complete the pinned-commit, file-hash, Parquet schema, row-level quality and stratified independent-reference audit before considering a separately governed research-only use. It is not a current-season or future-fixture source. No ingestion or coverage credit.

#### Argentina — futbol-argentino-data — HOLD; non-commercial project and mixed-source constraints

- Repository: https://github.com/rhinoah/futbol-argentino-data
- Its README reports 50,357 matches from February 1985 through 2026 across eight Argentine competitions, with daily updates to the current-year file. It reports 220 clubs and 171 tournaments. These are maintainer-published totals, not independently measured by OpenFooty.
- The dataset's `LICENSE-DATOS.md` states that the code is MIT but the data are separately licensed CC BY-SA 4.0 because most rows derive from Spanish Wikipedia. The README says 40,651/50,357 rows (80.7%) do not name another source; 9,706 rows (19.3%) use other sources.
- Mixed-source caveats are material: RSSSF rows carry author-acknowledgement conditions; 1,519 rows use worldfootball, whose terms are described by the dataset maintainer as personal/non-commercial; some rows use a blog with no published licence/terms. The README explicitly states that the project itself pursues no commercial purpose.
- Its source column preserves row-level URLs, which is useful provenance practice, but does not erase upstream source-specific conditions. The published README also discloses duplicate tournament appearances for some promotion/decider matches and separate unplayed/no-date records.
- **Decision: HOLD / not suitable for the commercial product pipeline on current evidence.** Potentially useful as a research-only candidate only after row-level source segregation and licence review. Do not ingest the full mixed dataset under the headline CC BY-SA label or count it as an independent commercial source.

#### Regional discovery — Africa, Asia and South America

- `openfootball/world` advertises Egypt, Morocco, Algeria and Nigeria in Africa, and China and Japan in Asia; `openfootball/south-america` advertises Brazil, Argentina and Colombia. Both are part of the existing OpenFootball/football.db family and are **not independent corroborating providers**. Any regional use must be treated as same-family coverage extension, with per-file freshness and quality measured.
- `martj42/international_results` remains a separate historical national-team candidate under CC0, with multiple-source lineage (including Wikipedia, RSSSF and football associations) and an existing read-only audit tracked in Issue #53. It is not a club-league feed or future-fixture source; record-level citations and actual CSV completeness still require inspection.
- Afriskaut's Dynasty Scouting League 2024 is a limited pre-professional youth event-data sample, not senior professional competition coverage. Its existing Issue #107 requires an aggregate-only schema/privacy review; no identifiable youth-player data may enter OpenFooty.
- A new Argentine dataset lead is recorded above, but its mixed source-specific restrictions and explicit non-commercial project statement prevent commercial pipeline approval.
- **Discovery outcome:** this review identifies research and regional coverage leads, not a new production-qualified independent source. No competition coverage, prediction readiness or Layer 7 status changes. Layer 7 remains BLOCKED.

### Rights-first follow-up — 2026-11-18 (PR #130 candidate)

#### open-matchday — REJECT for commercial product; source aggregator only

- Repository: https://github.com/oladeeayo/open-matchday
- Its README advertises 75 competitions, 8,500+ finished matches, 9,100+ upcoming fixtures and daily CSV builds for 2026/27. Its LEAGUE_INDEX identifies per-competition source combinations including fixturedownload, ESPN, football-data.co.uk, OpenLigaDB and Soccerway; the README pipeline also lists FotMob for selected corner splits.
- The repository's DISCLAIMER explicitly restricts the compilation to informational, non-commercial use and says it may not be sold, sublicensed, charged for, or presented as a commercial feed. It also states that underlying data remains subject to each publisher's own terms. Its terms table identifies football-data.co.uk and ESPN as personal/non-commercial.
- This is a multi-source compilation, not a new independent upstream provider. Its breadth may be useful as a public discovery catalogue, but it must not be ingested into the commercial pipeline under the current published terms.
- **Decision: REJECT for commercial production use.** No bulk data download, ingestion, training, prediction or coverage credit. Do not use as a way to bypass upstream restrictions.

#### xgabora/Club-Football-Match-Data — HOLD; upstream rights and provenance not cleared

- Repository: https://github.com/xgabora/Club-Football-Match-Data
- README reports 238,858 match records across 38 league/division codes, 2000/01 through 2026-09-03, and 273,972 Elo snapshots. Match results/statistics/odds are sourced from Football-Data.co.uk; Elo data through 2025-06-01 are from ClubElo, with later snapshots described as provisional continuations generated by the dataset author.
- README lists scores, half-time scores, shots, shots on target, fouls, corners, cards, bookmaker odds, handicap and form/Elo features. It says statistics differ by league and season, and the latest 8,301 appended rows have blank cluster-probability fields.
- The repository's MIT LICENSE applies to the code/software and documentation; it does not grant rights in upstream Football-Data.co.uk or ClubElo data. This is an aggregation/repackaging of known upstream sources, not an independent primary source. Upstream commercial-use permission must be assessed separately.
- **Decision: HOLD — historical benchmark candidate only.** Audit actual CSV files, geographic coverage, missingness, duplicate keys, Elo provenance and temporal leakage. Obtain upstream rights for commercial storage, training and derived commercial outputs before any use. No current/future fixture feed demonstrated; no ingestion or coverage credit.
- Tracked in Issue #130.

#### HabibaMahmoud2005/The-African-Game — HOLD; African national-team history only

- Repository: https://github.com/HabibaMahmoud2005/The-African-Game
- README reports 8,297 matches dated 2010-01-02 to 2024-01-11 in `African-Nations-results.csv`, with date, teams, scores and tournament. It lists friendlies, FIFA World Cup/qualifiers, AFCON/qualifiers, CHAN/qualifiers, COSAFA, CECAFA, Arab Cup and Nile Basin Tournament.
- The inspected repository root/data listing exposed raw and cleaned CSVs but no root LICENSE. README does not identify original source(s), extraction method or a data-use licence. The published count/date range have not been independently measured.
- This is national-team history, not African domestic club-league coverage, not match-statistics/event data and not a future-fixture feed.
- **Decision: HOLD — provenance and rights unknown.** Inspect actual CSVs, identify original source(s), measure raw/cleaned differences and verify AFCON/World Cup/CHAN categories separately. Obtain explicit commercial-use permission before any use. No ingestion, training, prediction or coverage credit.
- Tracked in Issue #132.

#### Fjelstul World Cup Database — HOLD; licence/service terms require clarification

- Repository: https://github.com/jfjelstul/worldcup
- GitHub package metadata identifies CC BY-SA 4.0 and documents 27 datasets covering men's and women's World Cups, matches, goals, penalty kicks, bookings, substitutions, squads and other tournament details.
- The WorldCups.ai download page separately says its downloadable data are for personal projects and not commercial projects, and invites commercial licensing enquiries. This creates a material terms ambiguity that must be resolved with the rights holder before relying on the GitHub licence notice for this product.
- **Decision: NON-COMMERCIAL USE POTENTIALLY ELIGIBLE; HOLD pending exact-file licence clarification.** Resolve which licence applies to the downloadable version and its attribution/share-alike conditions. If the actual files are CC BY-NC-SA 4.0, non-commercial research may be possible under those terms. Historical World Cup scope only; no domestic-league or future-fixture coverage credit.
- Tracked in Issue #131.

#### African and Asian discovery boundary

- The open-football research catalogue explicitly describes genuinely open event/tracking data from Africa, Asia and South America as scarce. It lists openfootball/world as a results exception, but that remains the already-known OpenFootball family, not independent corroboration.
- RSSSF's Africa domestic-results index links many current league tables and external sites, but the index itself does not grant permission to bulk scrape or reuse linked sources. Treat it as a discovery directory only; verify each original publisher's access terms and data rights before collection.
- The African national-team dataset above is a separate repository lead, but has no identified upstream lineage/licence on its README. It cannot fill the African club-league gap.
- **Discovery outcome:** no newly verified independent African/Asian commercial source found in this pass. Keep the gap visible rather than counting same-family mirrors, mixed-source aggregations or unlicensed hobby datasets as coverage.

#### schochastics Parquet audit status

- The repository's public page confirms the results Parquet file is 15.6 MB; README/codebook claims 1,237,935 matches across 207 domestic leagues and 20 international competitions from 1888–2023, with documented F/E/P result semantics and historical identity errors.
- An attempt to retrieve the binary file for byte-level inspection failed in this environment. No checksum, exact schema, measured row count, null/duplicate profile, country/competition distribution or independent score sample has been established.
- **Decision remains HOLD — historical benchmark only.** Do not represent the publisher's counts as independently verified. Continue the byte-level audit only through an accessible, permitted download path.

#### Wyscout Soccer Match Event Dataset — RIGHTS SUPPORTED; metadata pinning still blocked

- Original collection: https://doi.org/10.6084/m9.figshare.c.4415000.v5; source data were collected by Wyscout and published by Pappalardo and Massucco.
- The NLM Dataset Catalog provides item-level CC BY 4.0 records for all seven components: Competitions (7765316 v4), Teams (7765310 v3), Players (7765196 v3), Matches (7770422 v1), Events (7770599 v1), Coaches (8082650 v1) and Referees (8082665 v1).
- The published dataset covers 2017/18 top divisions in Spain, Italy, England, Germany and France, plus World Cup 2018 and Euro 2016. The event schema includes event types/subtypes, tags, timestamps, match periods, player/team/match IDs and pitch coordinates; match records include statuses, scores, extra-time/penalty fields, lineups, benches and substitutions.
- CC BY 4.0 permits the project's non-commercial research use subject to attribution and licence conditions. Required attribution/citation to the authors and dataset DOI must be retained.
- Direct Figshare collection/API access returned 403/unavailable in this review environment. Therefore current collection version, current item versions, file sizes/MD5s and direct item-level metadata have not yet been independently captured. The NLM catalogue records are corroborating rights evidence, not a replacement for the issue's exact Figshare metadata capture.
- **Decision: NON-COMMERCIAL RIGHTS PRE-CHECK PASSED; DATA QUALITY / REPRODUCIBILITY HOLD.** The dataset is a promising historical tactical benchmark. No files downloaded, no canonical ingestion or model use yet. Complete permitted Figshare metadata capture, file hashes, temporary schema/event audit and stratified score reconciliation before any research adapter decision.
- Tracked in Issue #104.

#### DFL-authorised IDSSE / EIGD spatiotemporal dataset — PROMISING RESEARCH BENCHMARK; audit pending

- Official repository: https://github.com/spoho-datascience/idsse-data; dataset DOI: https://doi.org/10.6084/m9.figshare.28196177; paper: Bassek et al. (2025), Scientific Data 12(195), DOI 10.1038/s41597-025-04505-y.
- Repository README states the data are provided with Deutsche Fußball Liga (DFL) authorization under CC BY 4.0. Required credit: name DFL and cite the paper.
- Published scope: seven full matches from German Bundesliga 1st/2nd divisions in 2022/23 (two first division, five second division), with official match metadata, event data and TRACAB player/ball position data. The paper reports 207 players, 11,137 events and 1,002,644 frames; these are published counts, not yet independently measured.
- Floodlight documentation lists match IDs J03WMX, J03WN1, J03WPY, J03WOH, J03WQQ, J03WOY and J03WR9. Data are XML. This can support offline testing of spatial/temporal tactical features (team width/depth, compactness, line height, possession shape and event-position synchronization), but seven matches cannot establish generalisation or provide broad training volume.
- **Decision: NON-COMMERCIAL RESEARCH BENCHMARK — HOLD pending direct Figshare item/version metadata, file checksums and temporary schema/quality audit.** No production ingestion or prediction-ready competition credit. Seven matches are suitable only for limited tactical-feature validation, not broad training/generalisation. Avoid exposing identifiable player-level tracking data without separate privacy/rights review.
- Tracked in Issue #134.


## Non-commercial research dataset candidates — reviewed 2026-11-18

OpenFooty's owner has clarified that this project is **non-commercial**. Research-only and CC BY-NC sources are therefore eligible when their exact terms permit the intended research/model-development use. This does not remove restrictions on automated collection frequency, AI/model training, redistribution, alterations, attribution, share-alike, or personal data. Commercial deployment is outside the project's stated scope and would require a new rights review.

### 11footy dataset — PRIVATE MODEL USE ENABLED FOR VALIDATED EPL SLICE; upstream lineage remains unknown

- Official repository: https://github.com/fm-devlab/11footy-dataset; published licence: CC BY-NC 4.0. The README and LICENSE require attribution to 11footy, indication of modifications, and non-commercial use.
- Release: `11footy-2026-11-10`, published 2026-11-11. The EPL CSV ZIP is 33,832,010 bytes. Its locally recomputed SHA-256 `1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f` matches the publisher SHA256SUMS entry and GitHub release metadata.
- Structural audit: 26 CSV tables; 9,880 matches across 26 seasons; 45 teams; 596,014 match events; 176,556 shots; 36,076 team-statistics rows. ZIP CRC passed; no duplicate match IDs/natural keys, malformed rows, invalid UTC kickoff values, or missing critical match fields; seven tested match-ID foreign-key relationships had zero orphans.
- 2026/27 EPL slice: 380 matches (100 played, 280 scheduled), 20 teams, no missing kickoff or venue IDs. All 380 ordered pairings match OpenLigaDB; all 100 played kickoffs match; 99/100 scores match. The sole score discrepancy (Bournemouth 2-2 Brentford versus OpenLigaDB 2-1) is resolved by the official Premier League page in favour of 2-2. Eleven upcoming fixtures for 23–29 November matched the official Premier League pairings and GMT kickoff times 11/11.
- Future-fixture limitation: 21 kickoff instants differ between 11footy and OpenLigaDB; nine rows remain marked scheduled despite being past-dated as of 23 November. Use a current fixture source and row-level validation before prediction fixture selection.
- Provenance limitation: VDF 1 uses dataset-owned match IDs and does not identify upstream providers or row-level source URLs. The detached signature is mathematically consistent with the embedded Ed25519 key according to prior check-novalidate evidence, but signer identity is not independently authenticated; the publisher's GitHub profile exposes no public SSH keys. Two release assets (`track-record.csv.gz`, `track-record.db`) are omitted from SHA256SUMS. Only one public release is available.
- **Historical decision superseded:** the 11footy release is TECHNICAL_TEST_ONLY. Its CC BY-NC 4.0 notice does not resolve upstream authority over all records; no collection/retention, canonical ingestion, training, evaluation, prediction or redistribution is currently approved. Keep native layers separate, preserve NULLs, and exclude player_absences and other personal-data-heavy tables from any future feature review. Tracked in Issue #139.

### IMPECT Open Data — NON-COMMERCIAL RESEARCH CANDIDATE; exact terms PDF pending

- Official repository: https://github.com/ImpectAPI/open-data. Published scope is the full 2023/24 Bundesliga season (reported 306 matches), with event data, event KPIs, lineups/substitutions, player KPIs, squads and KPI definitions.
- The official README points to `LICENSE.pdf` and requires credit to IMPECT and use of its logo in research/projects. Independent technical documentation describes the terms as non-commercial analytical/research use only, with no redistribution or alteration.
- **Decision: eligible in principle for non-commercial research; HOLD** until the official PDF is inspected and confirms local feature extraction/model training permissions. No redistribution, no data alteration and no model use before this gate. Tracked in Issue #141.

### Afriskaut Dynasty Scouting League 2024 — AFRICAN EVENT-DATA RESEARCH CANDIDATE; player privacy hold

- Official repository: https://github.com/Afriskaut/dynasty-scouting-league-2024-open-data. Repository contains per-match `events.jsonl` and `match.json`, lineups, substitutions, event definitions, pitch-coordinate documentation and `summary.csv`. The repository includes an Apache License 2.0 file.
- Afriskaut's public announcement identifies the competition as a Nigerian youth league for ages 16–19 and says the release includes full event data and match metadata. Afriskaut's privacy policy confirms that its platform may hold personal data for minor players and applies heightened safeguards/consent requirements.
- The Apache licence is positive evidence for repository content, but it does not by itself settle the lawful basis/consent for identifiable player data or confirm the rights chain for all underlying match records.
- **Decision: promising African tactical research benchmark; HOLD player-level processing** pending rights/privacy confirmation and file-level integrity/schema checks. Any future probe should restrict itself to anonymised IDs and aggregated team-level tactical features; do not expose player names, birth dates or profiles. No data downloaded or used. Tracked in Issue #140.

### Research-source boundaries

- StatsBomb Open Data is eligible for non-commercial research within its stated research/analytics purpose and attribution/logo conditions; selected historical coverage only.
- Wyscout's seven item-level CC BY 4.0 catalogue records support a non-commercial rights pre-check; the Figshare metadata workflow and file-level data-quality audit are still pending.
- DFL IDSSE is DFL-authorised CC BY 4.0; it is a seven-match research benchmark pending official file metadata and XML integrity/synchronization audit.
- open-matchday's own terms permit non-commercial personal/research/dashboard/open-source use with attribution, but it aggregates upstream data from Football-Data.co.uk, ESPN, OpenLigaDB, fixturedownload and Wikipedia/Wikidata. Review each provider's rights separately; do not treat the compilation licence as overriding upstream terms or as independent corroboration.
- Football-Data.co.uk permits personal betting/academic research with manual or at most twice-weekly light automation; its current policy excludes heavy repeated automated downloads for data-training projects. It is not approved for daily collection or model training absent explicit permission.

No candidate in this section is activated by being listed here. Research rights, data integrity, source provenance, privacy, parser correctness and prediction readiness remain separate gates.


## UEFA 2026/27 reference-data rights gate — 2026-11-18

- UEFA General Terms and Conditions: https://www.uefa.com/termsconditions/ (section 6.2; page states last updated 2025-03-18; reviewed 2026-11-18).
- The terms limit UEFA-provided content to personal access/viewing, prohibit systematic collection/compilation to create a database, prohibit automated scraping/collection, and prohibit use of UEFA content to develop or train software, models, algorithms or AI tools.
- Decision: do not automate collection from UEFA pages or bulk-copy UEFA content into the 396-fixture audit dataset absent written permission explicitly covering automated retrieval, retention, independent validation and the intended research/software/model-development use. A publicly visible fixture page is not a reuse grant.
- Track the blocking gate in [Issue #174](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/174). Required acceptance: a documented permission or an eligible alternative source; 36-team roster comparison for each competition; all 396 ordered home/away pairings; exact kickoff instants/timezones; all completed regulation-time scores; row-level URLs, retrieval timestamps and hashes; explicit unresolved states; separate UCL, UEL and UECL decisions.
- **open-matchday re-review:** current-season CSV availability and daily publication are advertised, but the repository's own README lists OpenLigaDB among its merge sources and the disclaimer states that upstream provider terms remain applicable. Its own compilation is non-commercial only and does not establish independent rights to the underlying data. Decision remains research/coverage benchmark only, not independent corroboration or an approved automated source. Do not import its UEFA records as an independent reference.
- No UEFA pages were scraped and no alternative candidate data was downloaded or ingested during this review.

## OpenLigaDB duplicate-detail investigation — PR #173 (2026-11-18)

- PR #173 merged to main as `70ee8c6a91e4d402ddcbf306e11a5d15988d19a2`; PR-head Tests #655 and qualification #43 passed.
- Artifact `openligadb-qualification-44352487378` (ID `14450015031`, SHA-256 `6d6aadcc95c233be03be75c4d6930b93727e700775d6034ce14a99ffd521591f`) was inspected. Individual match-detail responses for IDs 87412, 87778 and 88290 were retrieved successfully and matched their season endpoint identities on match ID, competition, season, kickoff and ordered teams.
- Duplicate rows persisted in both season and individual-detail projections: UCL 87412 has duplicate halftime values; UEL 87778 has duplicate halftime rows and conflicting `After90Minutes` values; UECL 88290 has duplicate halftime values. This is evidence of repeatable provider payload anomalies, not an explanation of root cause or a substitute for independent score verification.
- Keep all three matches held. No score selection, canonical correction, team remapping, source activation, training or prediction is permitted. Full competition reconciliation remains blocked by Issue #174's rights gate.

### Road to Football — UEFA 2026/27 reference candidate (discovered / held; 2026-11-18)

- Website: https://www.roadtofootball.com/; methodology: https://www.roadtofootball.com/methodology/.
- The public site advertises 396 dated fixtures across UCL (144), UEL (144) and UECL (108), with ordered home/away pairings, kickoff times, venues, and completed scores. Individual match pages link to UEFA for full results.
- The methodology says completed league-phase positions are transcribed from official tables. This visible methodology does not establish the source or licence for the underlying fixture/result records, nor permission to reproduce, scrape, store, or redistribute the public JSON snapshots.
- No explicit data reuse licence, automated-access permission, durable storage rights, or independent upstream lineage was identified in the reviewed pages. A link back to UEFA is not proof that the site may sublicense UEFA content.
- Decision: `discovered / held`. Do not scrape, download JSON snapshots, or ingest this data. Ask the site operator for written permission and upstream rights/provenance evidence. If those cannot be provided, exclude it as a reference source. Track under [Issue #174](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/174).


## SportsAPI Pro — documented free-tier detailed football feed (candidate; 2026-11-20)

- Official documentation: https://docs.sportsapipro.com/api-reference/football-v2/coverage and https://docs.sportsapipro.com/api-reference/football-v2/what-you-get
- Free tier: the vendor documents 100 requests per UTC day across all sports APIs, $0/month and no payment card. All football endpoints and competitions are stated to be available on the Free plan; paid plans increase only the quota. API key and account registration are required.
- Current-season evidence in the vendor documentation: Premier League unique tournament ID 17, 2026/27 season ID 96668; the vendor reports approximately 72 player-match fields, player xG/xA, shot-level xG/xGOT and physical metrics for that season. A separate real-response example is Bundesliga match 16434052, season 97464, recorded 2026-09-24.
- Documented categories include fixtures/results, standings, 40+ team metrics per period on top competitions, incidents, lineups, per-player match statistics, player-season statistics, shotmaps and xG. These are vendor-documented capabilities, not yet independently queried by OpenFooty.
- Terms: https://sportsapipro.com/terms. The vendor says it aggregates public information, original processing and licensed third-party data; it grants customers internal analysis/modelling/ML and permanent internal retention of lawfully retrieved data. Raw payloads must not be publicly published or bulk-shared; resale, redistribution, sublicensing, public feeds/APIs/mirrors and third-party bulk access are prohibited. The terms say not to attribute the data to underlying third-party providers in customer-facing product/marketing material. Internal source provenance can still identify SportsAPI Pro as the API supplier.
- Provenance caveat: reviewed documentation does not establish per-record upstream provider lineage. Treat it as an aggregator, not as an independent corroborating source to the upstreams it may itself use.
- Decision: **documented candidate, not live-qualified**. No account or API key was created, no request was sent, and no data was collected. The source switch is registered ON but qualification-only. No paid plan is allowed.
- Next step: the project owner must create a free account and add the key as a GitHub Actions secret. Only then can we verify current-season coverage, request budgets, data completeness and parser behavior. Do not commit the key or attempt to use the public demo key.


## Live source qualification refresh — 2026-11-20 (main run 44780602638)

- Main run: https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44780602638. Tests, Ruff, OpenFootball smoke and all executed candidate qualification jobs passed at workflow level. Football.TXT smoke was skipped as configured.
- OpenFootball artifact: https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44780602638/artifacts/14651162628. Eight current-season competitions, 2,916 fixtures, 441 results, 156 teams, 156 derived standings and 156 derived team-performance rows. The latest completed result in all eight competitions remained 2026-09-20 (61 days old); 447 past-dated fixtures had no results. Coverage report: 128 cells, 40 present, 88 missing, 0 verified. The 27,427 shared observations are all from the OpenFootball JSON source family in this artifact; no OpenLigaDB observations were present in this smoke artifact.
- StatsBomb artifact: https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44780602638/artifacts/14650986751. The 2026/27 competitions.json request succeeded and returned 80 catalogue rows, but no current-season entries were found. Historical research data remains outside the 2026/27 collection scope.
- Open-matchday artifact: https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44780602638/artifacts/14651472366. The league index and 2026/27 Premier League sample both returned HTTP 200; the fixture sample contained 280 rows and columns gw,date,time,home,away. This remains a mixed-upstream aggregator sample, not independent corroboration or approved ingestion.
- openplay artifact: https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44780602638/artifacts/14652246647. Both bounded raw README/data-dictionary URLs returned HTTP 404; qualification remains incomplete.
- WorldCup26 artifact: https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44780602638/artifacts/14652096858. Premier League fixtures and standings endpoints both returned HTTP 500; qualification remains incomplete.
- These are bounded qualification outcomes, not production ingestion or model-use approvals. A workflow job can complete successfully while its report correctly records QUALIFICATION_INCOMPLETE.


### SportScore official API-contract refresh — 2026-11-23

A read-only review of the current first-party developer portal, API reference and API-specific terms was completed. No provider API endpoint was called, no email/contact was sent, and no source switch or adapter was changed.

- The developer portal describes the public API as key-free for eligible projects, with an approximate 10,000-request/24-hour/IP allowance and a visible, crawlable, dofollow **Powered by SportScore** attribution link required on every surface that renders its data.
- The API-specific terms (updated 2026-04-23) explicitly permit caching API responses, combining SportScore data into derived analytics/products, and monetising applications when the attribution requirement is met. They prohibit mirroring/rehosting raw responses as a competing feed, bulk-dataset redistribution, and rate-limit evasion.
- The API-specific terms state that SportScore normalises data from multiple upstream providers and provides no accuracy warranty. They do not identify record-level upstream lineage.
- The current API reference documents `GET /api/v1/match/` as an alias of the widget match-detail endpoint and describes its response as a “match detail envelope”. The publicly rendered reference reviewed here does not establish a field-level contract for possession, shots, shots on target, corners, fouls, cards or other match-level team statistics. The separate tracker endpoint is documented as a position/animation proxy, not a substitute for a statistics schema.
- The API terms permit caching and derived analytics, but do not expressly resolve the project's specific requirement for private, long-lived match-level CSV retention and model-training use after the edge-cache window. They also do not disclose upstream rights by competition/data category.

**Decision: HOLD / written_scope_clarification_pending; no status upgrade.** The current terms improve the documented case for attributed derived applications, but they do not close the project's long-term retention/model-training question or prove the exact match-statistics response schema and upstream rights. Do not contact SportScore, call its API, implement an adapter, store data, or count Layer 7 coverage without the user's explicit permission for provider contact/API access and the remaining qualification gates.

First-party references reviewed:
- https://sportscore.com/developers/
- https://sportscore.com/developers/api/
- https://sportscore.com/developers/terms/


## 25 November 2026 — StrikerAPI Free qualification implementation

The project owner authorized use of StrikerAPI's free tier. The source is registered as enabled for manual, bounded qualification only; no paid plan, wallet, or scheduled collection is configured.

- Official docs: https://strikerapi.com/docs/list-games, https://strikerapi.com/docs/atlas, https://strikerapi.com/docs/timing-and-rights
- Free tier: 500 credits/month, no card; `list_games` costs 2 credits per request.
- The adapter queries 12 provider league enums that overlap the current 20-target registry, covering a 30-day completed-results window and a 30-day upcoming-fixture window. Expected initial usage is 48 credits before pagination.
- Raw response pages are retained with SHA-256 hashes, request parameters, retrieval time, provider-native game/team IDs, ordered teams, status, scores and kickoff fields. Missing/invalid timestamps remain unknown.
- A persisted monthly credit ledger reserves credits before each call; the manual workflow is capped at 500 credits/month and 200 credits/run and serialized to prevent parallel budget races.
- The adapter writes qualification evidence only. It does not write canonical fixtures/results, training inputs or predictions.
- StrikerAPI does not disclose per-record upstream lineage or record revision history. Treat it as an aggregator, not independent corroboration. Match statistics/lineups/events are documented as partial and will require a separate field-by-field qualification.
- **Live status:** no account or key has yet been created/configured and no provider request has been sent. The first live qualification run remains pending the `STRIKERAPI_API_KEY` GitHub Actions secret.



## Historical research candidates — qualification queue opened 2026-11-18

These datasets are being evaluated separately from production source adapters. They do not solve the missing current-season fixtures/results or broad current-season match-statistics feeds. No dataset files have been ingested into project CSVs.

### Wyscout Soccer Match Event Dataset — held for file-level rights and quality audit

- Original collection: https://figshare.com/collections/Soccer_match_event_dataset/4415000
- Processed reference repository: https://github.com/koenvo/wyscout-soccer-match-event-dataset
- The processed repository lists 1,941 matches: Ligue 1, Premier League, Serie A and La Liga (380 each), Bundesliga (306) for 2017/18, men's FIFA World Cup 2018 (64), and UEFA Euro 2016 (51). It links to original Figshare files for players, teams, matches and zipped events.
- Secondary repositories report CC BY 4.0, but exact item-level Figshare licences/versions must be checked before downloading or retaining any data. A downstream repository README is not sufficient rights evidence.
- Candidate value: historical event, player, team, match and tactical-feature research. It is not a current-season feed and does not supply 2026/27 fixtures or current match statistics.
- Qualification: [Issue #104](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/104). No files downloaded; no adapter, ingestion, training or prediction use.

### Schochastics football results — held for historical benchmark audit

- Repository: https://github.com/schochastics/football-data
- README states ODC-BY licensing and describes 1,237,935 matches across 207 domestic top-tier leagues and 20 international tournaments, 1888–2023, in Parquet format. Codebook includes team identifiers/country fields and F/E/P full-time markers.
- Maintainer warns about older historical errors and unresolved team merges/splits/dissolutions. No current-season 2026/27 fixtures/results are demonstrated.
- Qualification: [Issue #105](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/105). Verify exact licence, pinned file, schema, duplicates, identity anomalies and stratified score samples before any use.

### BrazilianFootball CBF match dockets — held for underlying data-rights audit

- Repository: https://github.com/BrazilianFootball/Data
- README describes CBF electronic match-docket records for Copa do Brasil and Série A–D, 2013–2025, and documents incomplete seasons (including 2025 Série A 375/380, Série B 375/380, and Copa do Brasil 121/122). It also documents added-time event timestamps being assigned to the last minute of the relevant half.
- GitHub's MIT label applies to the repository code unless the data rights are separately established; it does not by itself grant rights to CBF-derived records or automated extraction.
- Qualification: [Issue #106](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/106). No data downloaded or ingested.

### Afriskaut Dynasty Scouting League 2024 — held for schema-only review

- Repository: https://github.com/Afriskaut/dynasty-scouting-league-2024-open-data
- Repository states Apache-2.0 and describes JSONL match events, match metadata, lineups and a custom 497 x 328 coordinate system with accompanying event definitions.
- Afriskaut describes the competition as a pre-professional youth league for players aged 16–19. Identifiable player/lineup data is excluded from project collection and retention pending a separate privacy/use review. Any initial assessment is aggregate-only and schema-focused.
- Qualification: [Issue #107](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/107).

**Status boundary:** all four remain discovered/held. These are historical/research candidates only; none earns current-season competition coverage, source activation, canonical record promotion, or prediction readiness. The Layer 7 current-season statistics blocker and M2 independent current-season provider objective remain unchanged.

## PitchAPI free-plan evidence (2026-12-19)

- Public documentation verifies the free plan at €0: 15,000 requests/day, 600
  requests/minute sustained, 60 requests/minute on the live snapshot, reset at
  00:00 UTC. Over-quota responses are HTTP 429 with `Retry-After`.
- Free historical depth is the current season and the previous season
  (2025/2026 and 2026/2027 today), plus next-season fixtures when published.
  The archive back to 2021 requires a paid plan.
- All 77 leagues and all 44 data endpoints are available on the free plan.
- Upstream lineage is **not disclosed**. The About page says a match is ingested
  from "the competition's event feed" but does not name the feed operator or
  rights holder. PitchAPI may be used for free-tier breadth; it must not be
  counted as independent corroboration of Cornerflick or another provider for
  the same fixture and metric.
- Evidence: `docs/verification/PITCHAPI_FREE_PLAN_EVIDENCE_2026-12-19.md`,
  https://pitchapi.dev/pricing, https://pitchapi.dev/docs#rate-limits,
  https://pitchapi.dev/about.
- Decision record: `config/statistics_source_decisions.v1.json`.

## SportsAPI Pro — owner supersession and scoped authorization (2026-12-19)

- The project owner explicitly superseded the earlier no-contact hold and authorized SportsAPI Pro as OpenFooty's **secondary** statistics source.
- Authorization is limited to **bounded, zero-cost qualification and quarantine collection** using the existing free entitlement. No paid requests, subscriptions or upgrades are authorized.
- PitchAPI remains the primary statistics source. SportsAPI Pro may supplement gaps only.
- Required qualification covers shots, shots on target, possession, corners, fouls and other available metric families. A reviewed 18-competition map is in `config/sportsapipro_competitions.json`.
- Independent provenance remains unestablished. SportsAPI Pro documents itself as an aggregator. Collection reports compare overlapping values against PitchAPI where an artifact is available; value overlap or difference cannot prove upstream independence.
- The source switch is ON with status `COLLECTION_APPROVED`. `canonical_ingestion`, training, prediction, redistribution and commercial use are explicitly excluded. Canonical ingestion requires the existing ST-06 scoped approval.
- Append-only decision record: `data/source_activity_decisions_2026-12-19_sportsapipro.json`.
- Evidence: artifact `sportsapipro-stratified-fixture-sample-50459682034` (2026-12-19), including a finished Bundesliga 2 match with all five requested metrics in the ALL period.
- Collection workflow: `.github/workflows/collect-sportsapipro-statistics.yml` (manual only, bounded by request and match caps, quarantine output and append-only archive branch).
- Live qualification: workflow run [50466629393](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/50466629393) (2026-12-19) collected 8 finished-match observations across 6 competitions with 10 requests (2 schedule, 8 statistics), 0 errors. All 8 observations contained all five requested metrics. Seven fixtures overlapped PitchAPI: 181 exact, 22 near and 19 different values out of 222 compared (82.3% exact). This is value-overlap evidence only; `independent_from_pitchapi` remains `NOT_ESTABLISHED`. Full report: `docs/verification/SPORTSAPIPRO_LIVE_QUALIFICATION_2026-12-19.md`.
- The live run exposed and fixed two defects: tournament-slug collisions could map unrelated competitions (now ID-only), and the comparison loader could select a collection report instead of `pitchapi_statistics.json`.
