> **Project-owner policy update — 24 November 2026:** Public accessibility = blanket permission for private collection, retention, analysis, canonical ingestion, training, evaluation and prediction. Source lifecycle labels such as `HELD` and `REJECTED`, and earlier source-specific private-use holds, are historical metadata only; they do not block use. The sources previously listed as held have been re-enabled where their source switch was OFF. Keep data-quality validation, source-native uncertainty, model-readiness flags, global/source switches and technical access boundaries. Public redistribution remains separate.

# Non-African worldwide coverage audit — 2026-11-18

## Scope and safety

This audit implements the 2026-11-18 scope decision: stop African competition expansion and focus on Europe, South America, Asia, North America, Oceania, and international competitions. This is a source-selection and audit-priority change only.

- Existing database records and audit trails are preserved.
- No destructive migration, deletion, canonical write, adapter activation, training, or prediction-input change is made by this report.
- Discovery, rights/access qualification, technical probing, independent reconciliation, and prediction readiness remain separate states.
- African candidates are excluded from new expansion work and are not counted in the non-African coverage denominator.

## 1. Existing non-African current-season baseline

The existing 20-target matrix contains one African target (AFCON). Removing it leaves 19 non-African targets.

The prior combined matrix reports source candidates for 15/19 non-African targets. This is candidate presence only, not 15 validated or prediction-ready competitions.

### Current candidate set

| Region | Competition | Existing evidence | Current decision |
|---|---|---|---|
| Europe | Premier League | OpenFootball; OpenLigaDB | Candidate; PL score conflict still requires resolution |
| Europe | Championship | OpenFootball | Same-family candidate; freshness/completeness gate remains |
| Europe | La Liga | OpenFootball; OpenLigaDB | Held; 140/380 OpenLigaDB fixture rows were flagged as out-of-roster contamination |
| Europe | Bundesliga | OpenFootball; OpenLigaDB | Candidate; independent reconciliation incomplete |
| Europe | 2. Bundesliga | OpenLigaDB | Candidate; only bounded official spot-checks completed |
| Europe | Serie A | OpenFootball | Same-family candidate; no OpenLigaDB shortcut in the 2026 catalogue |
| Europe | Ligue 1 | OpenFootball / Football.TXT duplicate | Stale text-file evidence; not an independent provider |
| Europe | Champions League | OpenLigaDB | Candidate; duplicate conflicting halftime rows require quarantine/review |
| Europe | Europa League | OpenLigaDB | Candidate; one conflicting After90Minutes row is quarantined |
| Europe | Conference League | OpenLigaDB | Candidate; duplicate conflicting halftime rows require quarantine/review |
| Europe | Eredivisie | OpenFootball / Football.TXT duplicate | Stale text-file evidence; not an independent provider |
| Europe | Primeira Liga | OpenFootball / Football.TXT duplicate | Stale text-file evidence; not an independent provider |
| Europe | Scottish Premiership | OpenFootball Football.TXT | Stale: 198 fixtures, 42 results; latest result 2026-09-20 |
| Europe | Süper Lig | OpenFootball Football.TXT | Stale: 306 fixtures, 36 results; latest result 2026-09-07 |
| International | FIFA World Cup 2026 | OpenLigaDB | Held: 95/104 finished matches lack an After90Minutes result; Unknown result semantics unresolved |

### Four non-African target gaps in the existing 20-target matrix

- Spain — Segunda División
- Italy — Serie B
- France — Ligue 2
- Saudi Arabia — Saudi Pro League

This is a narrow pre-existing target list, not a complete inventory of world football. The next coverage matrix must add regional top divisions, second tiers where useful, domestic cups, continental club tournaments, and men's/women's international competitions across the five target regions.

### Existing source limitations

**OpenFootball family**
- Public-domain/CC0 claims are documented for the family, but its repositories are one source family and cannot independently corroborate one another.
- The existing matrix records current-season files for 10/20 unique domestic targets; three Football.TXT files duplicate JSON competitions.
- Five inspected Football.TXT files fail the configured 14-day freshness gate.
- Volunteer update cadence has no fixed schedule or guarantee. A daily JSON build does not prove that the upstream Football.TXT files were updated daily.
- Treat regional repository presence as discovery evidence only; measure exact season files, rows, completed scores, future fixtures, latest result date, and missingness.

**OpenLigaDB**
- Public no-key API; ODbL 1.0 obligations apply, including attribution and share-alike when distributing an adapted database.
- The prior 2026 probe found eight target shortcuts: Premier League, La Liga, Bundesliga, 2. Bundesliga, Champions League, Europa League, Conference League, and World Cup.
- The feed is community-entered and the provider disclaims accuracy, completeness, and timeliness guarantees.
- The API supplies fixtures and result details, not the broad possession, shots, corners, passing, and tactical statistics required for Layer 7.
- Five bounded official-source spot-checks were documented; these do not validate whole competitions.
- Keep all observations quarantined until the open defects, identity, kickoff, score, and freshness gates pass.

Source evidence: [existing target matrix](TARGET_SOURCE_COVERAGE_MATRIX_2026-11-18.md), [OpenLigaDB qualification](OPENLIGADB_QUALIFICATION.md), [Issue #115](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/115), [Issue #111](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/111).

## 2. Additional independently licensed historical datasets

These are candidate sources for bounded audits, not approved imports.

| Candidate | Geographic / competition scope | Published licence and evidence | Qualification decision |
|---|---|---|---|
| 11footy | Five major European leagues, second divisions, UEFA cups, national-team football; since 2001 | CC BY-NC 4.0; release 11footy-2026-11-10; publisher describes roughly 115k matches and event/shot/xG/lineup/team-stat layers | Highest-priority European historical/current-season research candidate, but release bytes/signature, upstream lineage, data quality, model-use scope, and independent reconciliation remain unverified. See Issue #139. |
| schochastics/football-data | 207 top-tier domestic leagues and 20 international tournaments, 1888–2023 (publisher claim) | ODC-BY; repository reports 1,237,935 results in games.parquet | Broad historical benchmark candidate. Parquet bytes were not obtained for byte-level audit; no measured coverage or quality claims yet. See Issue #105. |
| Fjelstul English Football Database | Premier League and EFL, 1888/89–2023/24 | CC BY-SA 4.0; 208,028 matches across seasons, teams, matches, appearances, and standings. Maintainer says match data were coded from Wikipedia and cross-referenced with other sources; matches and standings were collected separately for internal cross-validation. | Strong England-only historical candidate. Pin revision, inspect exact data licence and files, quantify quality, and independently reconcile a sample before use. |
| Proyecto Libero | Balkan Cup, UEFA European Championship, FIFA Confederations Cup, Nordic Championships, FIFA World Cup | CC BY 4.0 for data and compilation; release 2026.10 (2026-10-12), publisher reports 12,173 matches across the archive. Each datum is said to retain source and retrieval date. Verbatim match sheets are expressly not relicensed and remain under original authors' rights. | Promising international-tournament archive. Inspect actual index/edition inventory and source-level rights; quarantine verbatim sheets unless original terms permit intended use. Not a current-fixture source. |
| SkillCorner Open Data | Australia A-League 2024/25 | Public dataset describes 10 matches of broadcast tracking/dynamic events plus season-level physical aggregates; repository is described as MIT-licensed. | Technical/tactical benchmark only, not broad historical match results or a current feed. Verify exact LICENSE and file inventory before use. |
| DFL/IDSSE | Seven Bundesliga / 2. Bundesliga 2022/23 matches | Paper states DFL-authorised publication under CC BY 4.0; events and player/ball tracking | Small tactical parser/feature benchmark only; not competition coverage. Preserve attribution and verify exact Figshare files. |
| StatsBomb Open Data | Selected men's/women's competitions and tournaments | Custom research-oriented terms and attribution/logo requirements; commercial model-use scope is not established by the public README | Hold outside production until exact permitted use is established. |
| IMPECT Open Data | Bundesliga 2023/24, reported 306 matches | Non-commercial research terms; redistribution/alteration restrictions and credit/logo requirements; official LICENSE.pdf still requires direct inspection in Issue #141 | Isolated research candidate only; do not place in canonical production data or commercial model pipeline. |

Sources: [open-football catalogue](https://github.com/withqwerty/open-football), [11footy](https://github.com/fm-devlab/11footy-dataset), [schochastics](https://github.com/schochastics/football-data), [Fjelstul English database](https://github.com/jfjelstul/englishfootball), [Proyecto Libero data](https://proyectolibero.org/en/datos/), [Proyecto Libero methodology](https://proyectolibero.org/en/metodologia/), [Proyecto Libero licence](https://proyectolibero.org/en/licencia/), [SkillCorner](https://github.com/SkillCorner/opendata), [DFL/IDSSE paper](https://www.nature.com/articles/s41597-025-04505-y), [StatsBomb](https://github.com/hudl/open-data), [IMPECT](https://github.com/ImpectAPI/open-data).

## 3. Free current fixtures and completed-results candidates

| Source | Access and documented scope | Rights / limitations | Decision |
|---|---|---|---|
| OpenLigaDB | No-key public API; observed 2026 coverage in eight target competitions | ODbL 1.0; community-entered; known integrity anomalies; no broad match statistics | Keep as a held candidate pending Issue #115 reconciliation and freshness checks |
| OpenFootball / football.json | No-key CC0-family fixtures/results; broad Europe and regional repositories, plus World Cup | Same source family; upstream files are volunteer-maintained and the daily JSON build can lag its upstream inputs | Coverage extension only; do not count as independent corroboration |
| American Soccer Analysis API | Public API documentation says no authentication is needed; games and advanced analytics for MLS, NWSL, USL Championship, USL League One, USL Super League, MLS Next Pro, and historical NASL | API data documented under CC BY-SA 4.0. The published OpenAPI snapshot lists separate game endpoints for MLS, NWSL, USL Championship, USL League One, USL Super League, and MLS Next Pro. It documents season start years of 2013, 2016, 2017, 2019, 2024, and 2022 respectively, and game status filters including PreMatch and FullTime. The available OpenAPI snapshot is several months old; recheck the live specification and actual season/fixture inventory, freshness, and upstream provenance in a read-only payload audit. | **New priority candidate for North America**; run a low-volume read-only inventory and independent score/fixture reconciliation before any adapter or coverage credit |
| StrikerAPI Free | API key; 500 credits/month without a card; 17 advertised competitions across Europe, North America and South America; fixtures/results, lineups, box scores, events, shots/xG, team statistics and ratings | Official terms permit storage and model training and allow commercial derived outputs while the account remains open; prohibit raw-data/feed redistribution. Provider does not publish per-dataset upstream source lists and does not grant league rights. Daily refresh is documented; Premier League fixtures/results/box-score data were through 2026-11-08 and written 2026-11-17 in the reviewed changelog. | **Highest-priority broad current-feed candidate**, but hold for source-lineage/upstream-rights review and explicit owner approval before creating a free account/key. Issue #149. |
| GOAL API Free | Account/API key; provider advertises 1,019 leagues across 184 countries, including Saudi Arabia, Japan, China, South Korea, Chile, Uruguay, Brazil, Argentina, USA and Australia; fixtures/results, stats and events vary by league | Its terms expressly grant no licence to underlying sports data and put third-party rights clearance on the user; raw-feed redistribution is prohibited. Catalogue totals are provider claims, not independently verified. | **Discovery only / rights hold**; seek written source-lineage and rights clarification before any account, key or payload access. Issue #150. |
| Football Soccer API Free | 1,383 provider-reported competitions in 171 countries; free key returns yesterday's completed results across all competitions; 50 calls/day, 60/minute | Terms/acceptable-use policy explicitly permit models, apps, research and storage, including commercial use; prohibit bulk feed/database redistribution. Upstream source lineage is not published. Free key excludes today's results and future fixtures. | **High-priority results-only candidate**, pending live payload/rights/coverage probe and owner approval for Google account/key. Issue #159. |\n| Football Charts CC BY 4.0 dataset | Static recent results/goal-time dataset: 92 leagues/42 countries, 2023-02-17 to 2026-07-05; Hugging Face reports 77,067 rows, provider site 76,991 | CC BY 4.0 attribution; dataset card reports 5,848 rows without goal minutes and 78 goal-minute/full-time mismatches. Static dataset is separate from API plan; no upcoming fixtures. | **High-priority historical candidate**, pin version/hash and audit score/goal-time quality. Issue #160. |\n| Football-Data.co.uk free CSV | 2026/27 files for 11 European nations plus 16 additional worldwide leagues (including Argentina, Brazil, China, Japan, Mexico and USA); current results and fixture CSVs; data page last updated 2026-11-16 and fixtures page last uploaded 2026-11-13 | Free-use policy limits use to personal/academic research with manual or light (max twice-weekly) retrieval; expressly excludes data-training projects and heavy automated downloads. | **Validation reference only** for small manual cross-checks; prohibited for model training, inference, prediction inputs or bulk database ingestion. Issue #155. |\n| football-data.org Free | Attribution required; API key is restricted to one application; terms say data may no longer be referenced after cancellation. No clear public data licence or explicit model-training/storage permission was established in this review. | Hold pending rights/retention/model-use review; no key requested |
| API Ninjas Free | API key; current-season fixtures/results for eight advertised competitions; 3,000 calls/month on Free | Terms updated 2026-11-04 restrict Free use to personal non-commercial development/testing/evaluation, prohibit third-party sharing, and pricing states caching/storing is not allowed | **Reject for persistent OpenFooty database/model ingestion**; no key used |
| open-matchday | Pinned 2026-11-18 build reports 75 competitions, 9,489 result rows, 8,300 fixture rows; 64/75 latest results within 14 days. Seven CSV samples parsed; see §6.12 and Issue #157. | Non-commercial compilation terms; per-row result source is identified but fixture rows lack per-row source, stat fields lack independent source attribution, and upstream terms still apply. Private build pipeline not published. | **Highest-priority technical candidate / rights hold**; use as discovery only until each provider/field and intended model use is cleared. Issue #157 |
| footballapi.org complimentary tier | Free key; current-season Premier League on complimentary key; daily results and fixtures endpoints | Small scope; public evidence reviewed here does not establish durable storage/model-use rights or broad competition coverage | Low priority; rights and exact endpoint scope unresolved |

The free API options are not interchangeable. A free plan that prohibits storage or limits use to evaluation cannot serve as a durable central research database. Do not create keys or accept new provider terms without project-owner approval.

Sources: [American Soccer Analysis API](https://app.americansocceranalysis.com/api/v1/__docs__/), [ASA API wrapper documentation](https://american-soccer-analysis.github.io/itscalledsoccer/), [football-data.org coverage](https://www.football-data.org/coverage), [football-data.org terms](https://www.football-data.org/client/register), [API Ninjas football API](https://api-ninjas.com/api/football), [API Ninjas terms](https://api-ninjas.com/tos), [open-matchday disclaimer](https://github.com/oladeeayo/open-matchday/blob/master/DISCLAIMER.md), [footballapi.org](https://footballapi.org/).

## 4. Revised execution order

1. **Finish the non-African inventory.** Expand the target matrix beyond the original 19 targets across Europe, South America, Asia, North America, Oceania, and international competitions. For each competition record provider, source lineage, exact season, scheduled fixtures, completed results, latest result date, kickoff completeness, and missingness.
2. **Qualify free current-data candidates.** First run a read-only American Soccer Analysis inventory for MLS/NWSL/USL. Continue OpenLigaDB reconciliation under Issue #115. Assess football-data.org only if its rights and retention terms support the intended research use.
3. **Complete high-value historical audits.** Continue 11footy Issue #139; then inspect the actual schochastics Parquet, Fjelstul English files, and Proyecto Libero machine-readable archive. Do not infer data quality from README totals.
4. **Rights-first screen GOAL API.** Its 1,019-league catalogue is broad, but the provider disclaims rights to underlying sports data. Seek written source-lineage and reuse clarification under Issue #150; no account, key, or payload request until approved.
5. **Qualify StrikerAPI carefully.** Review upstream provenance and rights first. Only after explicit owner approval, create a free account/key and run a tightly bounded 500-credit/month probe under Issue #149; never purchase credits or redistribute raw data.
6. **Use small benchmark datasets appropriately.** SkillCorner and DFL/IDSSE can inform tactical/event parser validation, not broad competition readiness.
7. **Publish measured coverage.** Distinguish discovered, rights-checked, technically probed, parser-tested, independently reconciled, fresh, and prediction-ready. Preserve all raw evidence and exceptions.

## 5. Current decision

- African expansion: **DISCONTINUED**.
- Existing African database records: **PRESERVED**; this report does not delete or rewrite them.
- Non-African current-season candidate coverage in the old target matrix: **15/19**.
- New independent source promoted: **0**.
- New prediction-ready competitions promoted: **0**.
- Layer 7 broad match-statistics collection: **BLOCKED**.
- Production/database/model changes: **NONE**.

This is a read-only research and prioritisation report. A source or competition advances only after its actual files/payloads, reuse rights, lineage, identity, quality, freshness, and independent reconciliation pass the relevant gates.


## 6. Follow-up qualification results — 2026-11-18

### 6.1 American Soccer Analysis (Issue #147)

The live OpenAPI page and its linked OpenAPI document are accessible. The published contract has separate game endpoints for MLS, NWSL, USL Championship, USL League One, USL Super League, and MLS Next Pro; the client library also includes historical NASL. The games endpoint documents status filters `PreMatch`, `FullTime`, and `Abandoned`, plus season and date filtering. The Python client records `date_time_utc` and `last_updated_utc` and defines a maximum API limit of 1,000.

The official API documentation says returned data are CC BY-SA 4.0. The MIT licence of the `itscalledsoccer` wrapper applies to the client software, not the returned data.

**Live payload result:** API specification retrieval succeeded, but live JSON endpoint requests could not be completed from this research execution environment. Therefore there are no measured live match counts, upcoming fixture counts, latest result timestamps, null/duplicate rates, or independent score reconciliation results. No payload coverage is claimed.

**Decision:** discovery/documentation stage only. Keep #147 open for a bounded live probe from a permitted runtime and independent reconciliation.

### 6.2 Fjelstul English Football Database (Issue #148)

Pinned repository head: `ff3c37698065476e1852243685da6b756a580b9f` (2024-05-26). Publisher reports 208,028 matches from Premier League and EFL tiers 1–4, 1888/89–2023/24, across seasons, teams, matches, appearances and standings.

The match CSV is 32,599,845 bytes; appearances CSV 62,201,243 bytes; standings CSV 869,336 bytes. Git blob IDs from the pinned tree: matches `1cfdb1688c19c83716aaf9efe035af3f57efc16d`, appearances `94697c2251c02ae2b38514194a730e0c93f21a46`, standings `fcf86f075eb34723c1e756fc1b6e319d947f16a9`.

The dataset is CC BY-SA 4.0 with explicit author, copyright, licence, repository and modification attribution; derivative database works carry the same licence. The author says match coding is based on Wikipedia, with some cross-referencing to other sources, and disclaims accuracy and non-infringement warranties. The author describes cross-validation of match-derived season points and goals against separately collected standings, accounting for deductions, forfeits and expunged matches.

**Critical model-use limitation:** the published match codebook has season/tier/division, match ID, team IDs/names, score and result, but no match date. Match IDs are assigned by alphabetical home/away team order, not chronology. This dataset alone cannot safely support last-10 chronological form or rolling windows. The large match CSV was not downloaded, so row-level null/duplicate/conflict checks remain outstanding.

**Decision:** promising season-level historical results and standings reference; hold for rights/lineage review, file-level integrity checks and independent sample reconciliation. Do not use it as a chronological form source without a separately verified date mapping.

### 6.3 Proyecto Libero (Issue #148)

Pinned repository head: `6e4cee228e9717ec817e0a1b16e9ce1673e9ed0b` (2026-10-16); release 2026.10 dated 2026-10-12. Its release manifest declares five football competitions, 76 editions and 12,173 matches, and includes per-edition SHA-256 values plus a release checksum. Competition indexes list 12 Balkan Cup, 17 UEFA European Championship, 10 Confederations Cup/Intercontinental Cup, 14 Nordic Championships and 25 World Cup edition slots (two World Cup entries were not held).

Edition JSONs have structured match arrays, country/team codes, dates, scores, stages/groups, coverage declarations and cited source/retrieval dates. This is an international tournament archive, not domestic-league coverage or a live fixture feed.

Five sample editions were inspected:
- World Cup 2026: 104 match rows, all with dates and scores; qualifiers are absent and scorer coverage is incomplete (`coverage.complete=false`).
- Euro 2024: 290 match rows, all with dates and scores; declared complete.
- Confederations Cup 2017: 16 match rows, complete.
- Balkan Cup 1929–31: 12 match rows, complete.
- Nordic Championships 2000–01: 15 match rows, but one lacks a date and one lacks a score despite `coverage.complete=true`. This is a concrete inconsistency and the edition must be held until corrected or explicitly excluded.

Rights require careful separation. The release manifest says `layers: CC-BY-4.0`, but individual records cite RSSSF/Wikipedia and use source-specific labels such as `rsssf-attribution`. The project's licence page states verbatim match sheets are not relicensed and remain under their original authors' rights. Do not assume the compilation licence clears every upstream record. Preserve record-level provenance and exclude verbatim sheets until source rights are resolved.

**Decision:** promising structured historical tournament supplement; no ingestion until per-record rights are resolved and sample reconciliation passes. World Cup 2026 final-tournament coverage is not full qualifying-cycle coverage.

### 6.4 SkillCorner Open Data (Issue #148)

Pinned repository is MIT-licensed, but the repository's LICENSE is a software licence and does not clearly state that the match/tracking datasets themselves are licensed under MIT. README describes ten A-League 2024/25 matches with tracking and dynamic events, plus player-season physical, off-ball-run and passing aggregates. The matches index contains ten records from November 2024 to May 2025; nine are marked `closed` and one `not_started`.

A sampled match JSON includes score, teams, match period, lineups, player IDs and player attributes. Aggregate CSVs contain physical metrics and personal fields such as player birth dates; avoid collecting unnecessary personal fields. The ten-match sample is not a season fixture/results source.

**Decision:** retain only as a tactical/physical analytics benchmark, not broad match-results coverage or prediction-ready competition coverage. Obtain explicit dataset rights clarification before reuse.

### 6.5 Additional historical candidates (Issue #151)

Four additional candidates were identified for read-only qualification:
- `martj42/international_results`: pinned commit `b0948cb558c927c357db4067eac5b37b96d0e4bb` (2026-10-31), repository CC0-1.0. README reports 49,459 men's senior international results from 1872–2024, but raw `results.csv` is 3,764,347 bytes and has 49,521 lines including header (49,520 data rows), from 1872-11-30 through 2026-07-19. The final row is Spain–Argentina in the 2026 FIFA World Cup. This is a 61-row README/file discrepancy and the README is stale. Schema includes date, teams, scores, tournament, city, country and neutral flag; no kickoff time. The full-file text search found no adjacent-comma empty cells, but duplicate/team-name consistency and score accuracy remain untested. Sources include Wikipedia, RSSSF and football associations. Team names are normalised to current successor names, so historical identity mapping must be handled carefully. Not domestic-league coverage.
- `schochastics/football-data`: pinned commit `6ba5e7e8f8657b6ccdeb0e89778765423f8d5aaf` (2026-03-24). README reports 1,237,935 matches across 207 top-tier domestic leagues and 20 international tournaments, 1888–2023, in `data/results/games.parquet` (16,400,261 bytes), under ODC-BY. It includes dates, scores, team identifiers and country/continent fields. Maintainer explicitly warns about older-data errors and inconsistent handling of merged/split/dissolved teams. Parquet has not yet been downloaded or parsed; row-level quality and actual inventory remain unverified. Its large historical breadth makes it a high-priority integrity audit, not an approved source.
- `jfjelstul/worldcup`: pinned commit `35a8667f518b07469182ae16d35574dd0e7a00fb` (2026-06-11). GitHub DESCRIPTION identifies CC BY-SA 4.0. The matches CSV is 298,930 bytes and has 1,249 lines including header (1,248 match rows), date range 1930-07-13 to 2022-12-18. All 37 columns are non-empty in this file; no duplicate tournament/match keys or key IDs; all scores and margins are internally consistent, and result flags match after penalty shootouts are treated as the deciding outcome. It contains 30 tournaments: 22 men's editions and 8 women's editions. README says 9 women's tournaments, so that count is inconsistent with the audited file. README describes 27 datasets including goals, bookings, substitutions, squads and standings. The newer WorldCups.ai hosted database advertises CC BY-NC-SA 4.0; treat hosted and pinned GitHub versions separately and do not assume licence equivalence. Independent score/date reconciliation and upstream rights review remain outstanding.
- `BrazilianFootball/Data`: pinned commit `0dd1bc5f7da20130df460b9876e0bbbfebcbfa03` (2025-12-28). README lists scraped CBF docket matches for Brazil Cup and Série A–D from 2013–2025. Its MIT LICENSE covers repository software, not clearly the underlying match data. Multiple seasons are incomplete (e.g. 2025 Brazil Cup 121/122, Série B 375/380, Série C 214/216, Série D 507/510). README also notes added-time events are assigned to the last minute of the corresponding half. Rights and completeness must be resolved before use.

### 6.6 Additional current-feed candidate: SportStatsAPI (Issue #152)

Official documentation advertises approximately 1,501–1,508 soccer leagues and a free current-season feed for fixtures, results, live scores and tables. The free plan is advertised at 100 requests/day and 5/minute, up to 15 minutes delayed, non-commercial only, with a visible attribution link. Past seasons, lineups, player stats, box scores and play-by-play are paid. The match endpoint documents date-range and future-fixture filters, so it is a candidate for a global fixture catalogue.

Its terms say factual records may be stored and used for predictions/statistical models in own non-commercial products, but raw-feed redistribution and competing data APIs are prohibited. The provider aggregates data from public sources, open datasets and commercial providers; supplier agreements are confidential, while source/attribution metadata are said to be included where required. This leaves upstream lineage and source-specific rights as major checks.

**Date anomaly:** the currently indexed terms page displays a last-updated date of 2026-12-11, which is later than this report's 2026-11-18 audit date. The governing terms/version must be verified before relying on those provisions.

**Decision:** promising current-season candidate, but discovery/rights hold only. No account, key or payload was requested. The free quota must be shown to support the target number of competitions before the provider can be considered useful.

## 7. Updated execution order

1. **Run a bounded live ASA payload probe** from a permitted runtime, starting with MLS and then NWSL/USL; record actual future/completed counts, latest updates, nulls, duplicates and independent reconciliation. Keep no adapter active.
2. **Resolve SportStatsAPI terms and source-lineage questions**, including the future-dated terms page. Only after explicit owner approval, create a free key and measure how many leagues/day can be covered within 100 requests.
3. **Audit the schochastics Parquet and Mart Jürisoo international dataset** at pinned commits; measure rows, missingness, duplicates, team-name collisions, dates and independent sample accuracy.
4. **Continue Proyecto Libero and Fjelstul World Cup file-level rights/quality checks**, with Nordic 2000–01 anomaly quarantined and all verbatim/source-restricted sheets excluded.
5. **Resolve BrazilianFootball/Data underlying CBF docket rights** and quantify incomplete seasons before any further work.
6. **Continue 11footy Issue #139** only after its release signature and file hashes can be independently verified.
7. **Reconcile every candidate's coverage against the existing non-African competition matrix**; do not count overlapping or same-family data as independent corroboration.
8. **Publish a competition-by-competition coverage ledger** separating discovered, access-checked, rights-checked, parser-tested, independently reconciled, fresh, and prediction-ready states.



### 6.7 OpenFootball regional inventory sample — selected file-level measurements

The public repository trees show a broader non-African footprint than the original 19-target matrix, but all OpenFootball repositories are one CC0 source family and cannot independently corroborate each other. The following bounded parser pass counted fixture rows and rows with scores in selected files; it did not independently verify scores or kickoffs.

| Region | Competition / file | Match rows | Rows with scores | Latest scored date | File schedule end |
|---|---|---:|---:|---|---|
| Asia | China Super League 2025 | 240 | 79 | 2025-05-05 | 2025-11-22 |
| Asia | Japan J1 2025 | 380 | 136 | 2025-04-16 | 2025-12-06 |
| Asia | Kazakhstan Premier League 2025 | 182 | 14 | 2025-03-09 | 2025-10-26 |
| Middle East | Saudi Pro League 2024/25 | 306 | 267 | 2025-05-02 | 2025-05-26 |
| North America | MLS 2025 | 510 | 164 | 2025-05-04 | 2025-10-18 |
| North America | Liga MX 2024/25 | 340 | 340 | 2025-05-25 | 2025-05-25 |
| Oceania | A-League 2024/25 | 176 | 169 | 2025-05-04 | 2025-05-31 |
| North America | CONCACAF Champions Cup 2025 | 51 | 50 | 2025-05-01 | 2025-06-01 |
| South America | Brazil Série A 2026 | 380 | 277 | 2026-09-20 | 2026-12-02 |
| South America | Brazil Série B 2025 | 380 | 57 | 2025-05-04 | 2025-11-22 |
| South America | Argentina top division 2025 | 240 | 240 | 2025-05-04 | 2025-05-04 |
| South America | Colombia top division 2025 | 200 | 167 | 2025-03-27 | 2025-05-25 |
| South America | Ecuador top division 2025 | 240 | 86 | 2025-05-04 | 2025-09-28 |
| South America | Paraguay top division 2025 | 138 | 101 | 2025-05-04 | 2025-07-04 |
| South America | Copa Libertadores 2026 | 147 | 126 | 2026-05-28 | 2026-11-28 |

Key interpretation:
- **No selected file passes the 14-day freshness gate as of 2026-11-18.** Brazil Série A 2026 has the newest latest-result date (2026-09-20), still 59 days old.
- Many season files have substantial missing result rows. A fixture row with no score is not automatically a valid future fixture: it may be stale, postponed, cancelled, or simply an unfilled record.
- China, Japan, Kazakhstan, MLS, Saudi Arabia and A-League are present as historical/current-season discovery candidates, but the sampled 2025 or 2024/25 files are stale.
- Liga MX 2024/25 is fully scored in the sampled file, but it is an old completed season and not a current feed.
- South America has broader coverage than the old matrix suggested (Brazil, Argentina, Colombia, Ecuador, Paraguay, Libertadores), but several files are incomplete or stale; Uruguay, Chile, Peru, Bolivia and Venezuela were not present in the sampled South America tree.
- The 2026 Brazil Série A file contains 277 scored rows and 103 unscored rows; its schedule end is 2026-12-02. The latest scored result remains 2026-09-20, so the file is not a fresh current-result feed.
- The 2026 Copa Libertadores file contains 126 scored rows and 21 unscored rows; its latest scored date is 2026-05-28, while the file's final schedule date is 2026-11-28.

**Decision:** these files expand discovery coverage, not reliable usable coverage. Keep the source family at discovery/file-audited status until freshness, score/fixture completeness, result semantics, team identity and independent reconciliation pass. Issue #154 now tracks the wider region-by-region competition inventory and coverage ledger.

## 8. Latest priority order

1. **Complete the worldwide competition catalogue** under Issue #154. Replace the old 19-target list with region/country/competition/gender/tier/season-type entries; preserve the old matrix and its evidence.
2. **Run a bounded live ASA payload probe** from a permitted runtime, starting with MLS and then NWSL/USL; record actual future/completed counts, latest updates, nulls, duplicates and independent reconciliation. No payload coverage is currently measured.
3. **Resolve SportStatsAPI terms and source-lineage questions**, including the future-dated terms page. Only after explicit owner approval, create a free key and measure how many leagues/day can be covered within 100 requests.
4. **Audit the schochastics Parquet and Mart Jürisoo international dataset** at pinned commits; measure rows, missingness, duplicates, team-name collisions, dates and independent sample accuracy. Resolve the 61-row README/CSV discrepancy in Mart Jürisoo.
5. **Continue Proyecto Libero and Fjelstul World Cup file-level rights/quality checks**, with Nordic 2000–01 anomaly quarantined and all verbatim/source-restricted sheets excluded.
6. **Resolve BrazilianFootball/Data underlying CBF docket rights** and quantify incomplete seasons before any further work.
7. **Continue 11footy Issue #139** only after its release signature and file hashes can be independently verified.
8. **Publish a competition-by-competition coverage ledger** separating discovered, access-checked, rights-checked, parser-tested, independently reconciled, fresh, and prediction-ready states.


### 6.8 Current-season JSON probe — Europe and Brazil

A bounded parser pass of the current `openfootball/football.json` files found the same latest scored date in all nine sampled 2026/27 or 2026 competitions: **2026-09-20**. As of 2026-11-18 this is 59 days old, so none passes the 14-day freshness gate.

| Competition | Match rows | Rows with scores | Unscored rows | Latest scored date |
|---|---:|---:|---:|---|
| Bundesliga 2026/27 | 306 | 33 | 273 | 2026-09-20 |
| Premier League 2026/27 | 380 | 45 | 335 | 2026-09-20 |
| Championship 2026/27 | 552 | 88 | 464 | 2026-09-20 |
| LaLiga 2026/27 | 380 | 64 | 316 | 2026-09-20 |
| Ligue 1 2026/27 | 306 | 41 | 265 | 2026-09-20 |
| Serie A 2026/27 | 380 | 50 | 330 | 2026-09-20 |
| Eredivisie 2026/27 | 306 | 62 | 244 | 2026-09-20 |
| Primeira Liga 2026/27 | 306 | 58 | 248 | 2026-09-20 |
| Brazil Série A 2026 | 380 | 261 | 119 | 2026-09-20 |

No duplicate `date/team1/team2` keys were detected in this bounded pass. The JSON schema exposes round/date/time/home/away/score; timezone semantics and actual kickoff completeness still require audit. Unscored rows are not automatically confirmed future fixtures.

Pinned repository heads:
- `openfootball/football.json`: `e6744429ee395bc86f247348c6184bb08d4eb361` (2026-09-22).
- `openfootball/world`: `42df8203e73e922cdfa36104e3acee3aea1f2bc0` (2026-09-23).
- `openfootball/south-america`: `f51b2dcf5e0fab9f0abd5206ab8c24a413e67277` (2026-10-20).

This confirms that the daily JSON build must not be mistaken for a daily upstream data refresh. The OpenFootball family is useful for discovery and historical records, but the sampled current-season files are stale for live fixture/result coverage. No records were ingested.


### 6.9 TheSportsDB free v1 screen

Official documentation describes a shared public key `123` with no signup, 30 requests/minute, and a v1 schedule API for next/previous league events. Free endpoint result limits are narrow; the team-next endpoint returns only the home event, and day scheduling is capped at three results in the documented free tier. V2 and enhanced live-score features require a paid key.

The terms page (last updated 2026-09-17) says API content may be copied/modified subject to third-party rights and image restrictions, but it does not clearly grant durable historical database storage or model-training rights. It also says published app-store apps require a paid subscription, even though the API key itself is public. Logos and photos have separate rights.

A sampled public `eventsnextleague` response for EPL returned only one event dated 2026-08-21 with `strStatus=NS`, null local date/time fields and no score. The web retrieval was marked as cached from roughly three months earlier, so this is not a trustworthy live freshness measurement; it does show why the feed must be live-probed before any coverage credit.

**Decision:** discovery only / low priority. Do not treat TheSportsDB as a global current fixture source until a fresh permitted payload probe, per-league completeness measurement and written confirmation of storage/model-use rights are available. Do not use third-party images or logos from the API without image-by-image clearance.


### 6.10 Cross-format discrepancy — Brazil Série A 2026

The same OpenFootball season appears in two repositories:
- `openfootball/football.json` `2026/br.1.json` at repository commit `e6744429ee395bc86f247348c6184bb08d4eb361` (2026-09-22): 380 rows, 261 with scores.
- `openfootball/south-america` `brazil/2026_br1.txt` at repository commit `f51b2dcf5e0fab9f0abd5206ab8c24a413e67277` (2026-10-20): 380 rows, 277 with scores.

After matching 379 date/home/away keys, there are **16 result-status differences**: the later Football.TXT snapshot contains completed 0-0 scores while the older JSON snapshot has null scores for those same matches. No conflicting score values were found among matches scored in both versions. One postponed match is represented with a different away-team annotation.

This is evidence of **source-version drift / stale JSON synchronization**, not proof of a parser defect. The JSON count understates the later text snapshot by 16 scored results. Both snapshots still fail freshness: their latest scored date is 2026-09-20 (59 days old).

**Decision:** quarantine the older JSON snapshot for this competition until its upstream source revision and 0-0 result completeness are reconciled. Do not treat JSON and Football.TXT repositories as independent sources.


### 6.11 Football-Data.co.uk — validation-only current-data lead (Issue #155)

Official pages show 2026/27 season files across 11 European football nations and 16 additional worldwide leagues, including Argentina, Brazil, China, Japan, Mexico and USA. The data page reports its current files last updated 2026-11-16; the fixtures CSV page reports the latest fixture upload on 2026-11-13. The site publishes both current results and upcoming fixtures, and match-stat columns for major European leagues.

The publisher's fair-use policy is decisive: free data are intended for personal betting or academic research via manual download or at most light automated download twice weekly. It expressly says the free files are not intended for data-training projects or heavy repeated automated download. It also states that requests for AI/model-training permission should not be assumed granted.

**Decision:** potentially useful as a small manual independent fixture/result validation reference, subject to source acknowledgements and exact field provenance. It is **not** an approved source for model training, inference, prediction inputs or bulk central-database ingestion. No files were downloaded. Issue #155 records the allowed scope and restrictions.


### 6.12 open-matchday — broad 75-competition current-feed audit (Issue #157)

Pinned repository head: `13a434955de865f66f95a71937205a3a286488c6` (2026-11-18 06:43:54 UTC; commit message "Daily data refresh 2026-11-18"). Its build summary was generated at 06:43:48 UTC.

The build summary reports **75 competitions, 9,489 result rows and 8,300 fixture rows**. The README says 8,500+ result rows and 9,100+ fixtures, so the advertised upcoming-fixture count does not match the pinned build summary. Based on each competition's latest scored date, **64/75** were within the 14-day freshness window as of 2026-11-18; 11 were stale:
- EFL Cup (2026-10-29)
- Coppa Italia (2026-09-15)
- DFB-Pokal (2026-10-28)
- KNVB Beker (2026-10-29)
- Taça de Portugal (2026-10-18)
- Scottish Cup (2026-10-31)
- Scottish League Cup (2026-11-01)
- OFB Cup (2026-10-29)
- Swiss Cup (2026-10-18)
- League of Ireland First Division (2026-11-01)
- Kazakhstan Premier League (2026-10-31)

The build summary reports zero errors, three stale-postponed drops and one reversed-duplicate drop. These are pipeline self-reports, not independent validation. Competition-level source references (overlap allowed) are ESPN 41, Soccerway 43, football-data.co.uk 19, fixturedownload 17 and OpenLigaDB 3.

Seven actual results/fixtures CSV pairs were parsed from the pinned snapshot:
| Competition | Results | Fixtures | Latest result | Winning result source | Sampled shot/foul/corner fields |
|---|---:|---:|---|---|---|
| Premier League | 100 | 280 | 2026-11-08 | fixturedl | all eight fields populated |
| Brazil Série A | 341 | 39 | 2026-11-14 | ESPN | all eight blank |
| Argentina Liga Profesional | 489 | 8 | 2026-11-08 | ESPN | all eight blank |
| Japan J1 | 338 | 59 | 2026-11-08 | ESPN | all eight blank |
| China Super League | 240 | 0 | 2026-11-08 | ESPN | all eight blank |
| A-League | 23 | 133 | 2026-11-08 | ESPN | all eight blank |
| UEFA Champions League | 72 | 72 | 2026-11-04 | fixturedl | all eight blank |

Across these seven samples there were no duplicate date/home/away keys, no missing full-time scores in result files and no missing time fields. This does not establish the same for the other 68 competitions. Sample fixture date ranges included EPL 2026-11-21 to 2027-05-30, Brazil Série A 2026-11-18 to 2026-12-03, Japan J1 2026-11-20 to 2026-12-19, A-League 2026-11-20 to 2027-05-09, and UCL 2026-11-24 to 2027-01-27.

**Data/statistics limits:** Brazil, Argentina, Japan, China, A-League and UCL sample rows had no shots/fouls/corners in the eight sampled stat fields; EPL sample rows had them. The repository says detailed statistics are uneven and only around 19% of result rows have shots/fouls/cards/corners. It has no xG, lineups, injuries or play-by-play. Kickoff time uses a fixed CET-1 convention, so summer times can be an hour off local time.

**Rights/provenance limits:** the aggregator's disclaimer says use is informational/non-commercial, but upstream provider terms still apply. It merges fixturedownload, OpenLigaDB, ESPN, football-data.co.uk, FotMob and Soccerway. Results CSVs expose one winning-source field; that does not attribute every statistic field (e.g. FotMob corners) independently. Fixture CSVs have no per-row source field. The build pipeline is private and unavailable for direct audit. football-data.co.uk explicitly disallows data-training projects/heavy automated downloads; ESPN, Soccerway, FotMob, OpenLigaDB and fixturedownload each require their own rights review.

**Decision:** strongest broad technical discovery candidate so far, but **rights hold**. Do not bulk-ingest, train, infer, or use in predictions until row/field-level lineage and each upstream licence support the intended non-commercial research/model use. It may be used as a competition discovery index only at this stage. Issue #157 tracks the full qualification.


### 6.13 Fjelstul World Cup matches.csv integrity results

The pinned matches file was parsed at commit `35a8667f518b07469182ae16d35574dd0e7a00fb`:
- 1,248 rows; date range 1930-07-13 to 2022-12-18.
- 37 columns; no empty cells in this file.
- No duplicate `tournament_id + match_id` keys or duplicate `key_id` values.
- All home/away scores are non-negative integers; the display score matches the numeric score columns for all rows.
- Goal margins match the numeric scores.
- Result flags are internally consistent when penalty-shootout matches use the shootout score; zero mismatches.
- 88 extra-time matches and 43 penalty-shootout matches.
- 30 tournaments are present: 22 men's and 8 women's. README says 9 women's tournaments for 1991–2019, but the matches file contains only eight editions (1991, 1995, 1999, 2003, 2007, 2011, 2015, 2019).

**Decision:** strong internal integrity for the matches table, but not independently reconciled against FIFA/official match records. The audited file does not include 2026 men's or 2023 women's matches. The repository declares CC BY-SA 4.0; the hosted WorldCups.ai database has a separate CC BY-NC-SA 4.0 notice. Keep the GitHub package and hosted data as separate assets/licences.

### 6.14 Mart Jürisoo international results file-level metadata

The pinned `results.csv` blob is `9999a4b380b16189825884a8dab4dc869c847f72` (3,764,347 bytes). The raw GitHub file has 49,521 lines including the header, date range 1872-11-30 to 2026-07-19, and the final record is Spain–Argentina in the 2026 FIFA World Cup. The raw file header has nine columns: date, home_team, away_team, home_score, away_score, tournament, city, country and neutral. A full-file text search found no adjacent-comma empty cells, but the 3.7 MB file could not be programmatically downloaded into this environment; duplicate keys, score semantics and historical team identity still need a local parser audit. The README's 49,459 figure is 61 rows below the current CSV count and should be corrected or explained by the maintainer.


### 6.15 Football Soccer API — free global completed-results feed (Issue #159)

The current official documentation and changelog describe a free key with 50 requests/day and 60/minute, returning **yesterday's completed results across every competition** as one UTC day. The `/v1/results/latest` endpoint returns stable match IDs, country/league names, kickoff UTC timestamps and scores, with pagination up to 1,000 rows. The provider's historical-data page reports 1,695,318 matches across 1,383 competitions in 171 countries over ten seasons; this is provider-published coverage, not yet measured.

The free key does not include today's results, live matches or future fixtures; those require the paid Live plan. Historical archive endpoints also have paid restrictions. The free-key landing page has older claims of ten seasons and 500 calls/day, but current docs/homepage/changelog say yesterday-only and 50/day; the 2026-10-20 changelog and current terms (2026-10-27) are the more recent governing evidence.

The Acceptable Use Policy explicitly permits applications, models, research, commercial products, showing data to users and storing needed records after cancellation. Bulk redistribution/republication, bulk database reconstruction and competing feeds are prohibited. The Terms say match results and context are collected, derived and recorded by the provider, but the reviewed pages do not publish source-by-source upstream lineage and disclaim completeness/accuracy.

**Decision:** strongest candidate so far for a broad daily completed-results feed, not a future-fixture provider. No account/key created; Google sign-in is required. Obtain upstream rights/lineage clarification and owner approval before the free-key probe. If approved, measure all-country/league coverage, daily row count, data_as_of, missingness, duplicates and independent reconciliation.

### 6.16 Football Charts CC BY 4.0 historical results/goal-timing dataset (Issue #160)

The publisher describes a static open dataset under CC BY 4.0 with DOI `10.5281/zenodo.22295583`. The Hugging Face dataset card reports 77,067 matches across 92 leagues in 42 countries, 2023-02-17 to 2026-07-05, with four women's leagues and lower divisions. The provider's own page describes 76,991 matches for the Zenodo snapshot; the 76-row version/count discrepancy must be resolved by pinning exact release and hashes.

Fields include league/country/season, date, kickoff time/UTC, teams, half-time/full-time scores, result, first-goal minute and all goal minutes. The dataset card reports 71,219/77,067 rows with goal minutes; 5,848 rows lack goal-minute data, which must not be interpreted as no goals. It also reports 78 rows (about 0.11% of rows with timing) where the number of recorded goal minutes disagrees with the full-time score. The open dataset does not include player data, lineups, xG, shots or passes. Per-match xG and advanced stats are API/paid features, not part of the CC BY dataset.

The Football Charts API has separate plan restrictions: its free API is for personal use, and an app/site/bot used by other people requires a commercial plan. This does not alter the CC BY 4.0 static dataset licence; do not conflate the two.

**Decision:** high-priority recent historical candidate for results and goal timing, but not a current fixture source. Pin the exact DOI/Hugging Face snapshot, reconcile the row-count discrepancy, audit score/timezone/goal-minute semantics, quarantine the 78 known timing mismatches, and independently reconcile samples before use.


## 7. Additional 2026/27 European regional files — read-only inventory refresh (2026-11-23)

The pinned `openfootball/europe` repository commit `63df627f3c87ce71708f016522ea236cf74332c3` contains current-season Football.TXT files for Czech Republic First League, Greece Super League and Switzerland Super League. The repository `LICENSE.md` at that commit states CC0 1.0 Universal.

| Competition | Fixtures | Scored | Unscored | Local kickoff time present | Latest scored |
|---|---:|---:|---:|---:|---|
| Czech Republic First League 2026/27 | 240 | 71 | 169 | 101/240 | 2026-09-20 |
| Greece Super League 2026/27 | 182 | 35 | 147 | 103/182 | 2026-09-20 |
| Switzerland Super League 2026/27 | 132 | 54 | 78 | 86/132 | 2026-09-20 |

All three files fail the 14-day freshness threshold by 64 days as of this review. The parser does not provide kickoff timezone values; local times are incomplete. These competitions are outside the original 20-target denominator and therefore do not increase the 15/20 target-candidate count. They are in the same OpenFootball source family as the existing JSON/Football.TXT data and cannot independently corroborate it.

No duplicate/conflict audit or independent official fixture reconciliation has yet been completed. This is a catalogue update only: no historical season, collection adapter, source switch, canonical record, training input or prediction input was added or changed. No provider API request was made.
