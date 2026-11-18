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
| GOAL API Free | Account/API key; provider advertises 1,019 leagues across 184 countries, including Saudi Arabia, Japan, China, South Korea, Chile, Uruguay, Brazil, Argentina, USA and Australia; fixtures/results, stats and events vary by league | Its terms expressly grant no licence to underlying sports data and put third-party rights clearance on the user; raw-feed redistribution is prohibited. Catalogue totals are provider claims, not independently verified. | **Discovery only / rights hold**; seek written source-lineage and rights clarification before any account, key or payload access. Issue #150. |\n| football-data.org Free | Attribution required; API key is restricted to one application; terms say data may no longer be referenced after cancellation. No clear public data licence or explicit model-training/storage permission was established in this review. | Hold pending rights/retention/model-use review; no key requested |
| API Ninjas Free | API key; current-season fixtures/results for eight advertised competitions; 3,000 calls/month on Free | Terms updated 2026-11-04 restrict Free use to personal non-commercial development/testing/evaluation, prohibit third-party sharing, and pricing states caching/storing is not allowed | **Reject for persistent OpenFooty database/model ingestion**; no key used |
| open-matchday | Advertises 75 competitions and daily CSV refresh with fixtures/results/stats | Custom non-commercial compilation terms do not override upstream terms; league files mix multiple upstreams including restricted or unclear providers | Do not ingest as a blanket source or count as independent; discovery index only |
| footballapi.org complimentary tier | Free key; current-season Premier League on complimentary key; daily results and fixtures endpoints | Small scope; public evidence reviewed here does not establish durable storage/model-use rights or broad competition coverage | Low priority; rights and exact endpoint scope unresolved |

The free API options are not interchangeable. A free plan that prohibits storage or limits use to evaluation cannot serve as a durable central research database. Do not create keys or accept new provider terms without project-owner approval.

Sources: [American Soccer Analysis API](https://app.americansocceranalysis.com/api/v1/__docs__/), [ASA API wrapper documentation](https://american-soccer-analysis.github.io/itscalledsoccer/), [football-data.org coverage](https://www.football-data.org/coverage), [football-data.org terms](https://www.football-data.org/client/register), [API Ninjas football API](https://api-ninjas.com/api/football), [API Ninjas terms](https://api-ninjas.com/tos), [open-matchday disclaimer](https://github.com/oladeeayo/open-matchday/blob/master/DISCLAIMER.md), [footballapi.org](https://footballapi.org/).

## 4. Revised execution order

1. **Finish the non-African inventory.** Expand the target matrix beyond the original 19 targets across Europe, South America, Asia, North America, Oceania, and international competitions. For each competition record provider, source lineage, exact season, scheduled fixtures, completed results, latest result date, kickoff completeness, and missingness.
2. **Qualify free current-data candidates.** First run a read-only American Soccer Analysis inventory for MLS/NWSL/USL. Continue OpenLigaDB reconciliation under Issue #115. Assess football-data.org only if its rights and retention terms support the intended research use.
3. **Complete high-value historical audits.** Continue 11footy Issue #139; then inspect the actual schochastics Parquet, Fjelstul English files, and Proyecto Libero machine-readable archive. Do not infer data quality from README totals.
4. **Rights-first screen GOAL API.** Its 1,019-league catalogue is broad, but the provider disclaims rights to underlying sports data. Seek written source-lineage and reuse clarification under Issue #150; no account, key, or payload request until approved.\n5. **Qualify StrikerAPI carefully.** Review upstream provenance and rights first. Only after explicit owner approval, create a free account/key and run a tightly bounded 500-credit/month probe under Issue #149; never purchase credits or redistribute raw data.
5. **Use small benchmark datasets appropriately.** SkillCorner and DFL/IDSSE can inform tactical/event parser validation, not broad competition readiness.
6. **Publish measured coverage.** Distinguish discovered, rights-checked, technically probed, parser-tested, independently reconciled, fresh, and prediction-ready. Preserve all raw evidence and exceptions.

## 5. Current decision

- African expansion: **DISCONTINUED**.
- Existing African database records: **PRESERVED**; this report does not delete or rewrite them.
- Non-African current-season candidate coverage in the old target matrix: **15/19**.
- New independent source promoted: **0**.
- New prediction-ready competitions promoted: **0**.
- Layer 7 broad match-statistics collection: **BLOCKED**.
- Production/database/model changes: **NONE**.

This is a read-only research and prioritisation report. A source or competition advances only after its actual files/payloads, reuse rights, lineage, identity, quality, freshness, and independent reconciliation pass the relevant gates.
