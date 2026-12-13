# Source expansion review — 2026-11-18

## Executive decision

This review advanced the historical and regional source screen but did **not** qualify a new production source.

- New production-qualified sources: **0**
- New prediction-ready competitions: **0**
- Layer 7 match statistics: **BLOCKED**
- Canonical datasets, model inputs and prediction inputs changed: **No**
- Data files downloaded or ingested during this review: **No**

The review prioritised BrazilianFootball/Data, StatsBomb Open Data and schochastics/football-data, then screened regional alternatives in Argentina, Africa and Asia.

## 1. BrazilianFootball/Data

Repository: https://github.com/BrazilianFootball/Data

### Evidence inspected

- Live README and MIT LICENSE were read from the repository.
- README identifies CBF electronic match dockets as the source and describes the project as scraped results plus scraper scripts.
- Its season-level expected-versus-scraped table covers Copa do Brasil and Série A–D for 2013–2025.
- Reported 2025 counts include Copa do Brasil 121/122, Série B 375/380, Série C 214/216 and Série D 507/510. These are maintainer-published counts, not independently measured file counts.
- README documents that added-time events are assigned to the final minute of the relevant half; the maintainer says this limitation will not be fixed.
- The repository's MIT licence is for code/software and documentation. It does not establish rights in the underlying CBF docket records.

### Outstanding

- CBF terms and written permission for automated retrieval, durable storage, model training, commercial derived outputs and redistribution.
- Pinned repository commit and complete file inventory.
- Actual row-level counts, schema, missingness, duplicate/conflict checks and score/event completeness.
- Stratified validation against original CBF dockets.

### Decision

**HOLD — historical Brazil-only candidate.** No scraper execution, dataset download, ingestion, canonical mapping, training, prediction or competition-coverage credit.

Tracked in [Issue #106](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/106).

## 2. StatsBomb Open Data

Repository: https://github.com/hudl/open-data

### Evidence inspected

- Maintainer README describes selected competition/season data for research projects and genuine interest in football analytics.
- Data structure includes competition/season metadata, matches, events, lineups and selected StatsBomb 360 files.
- README requires attribution to StatsBomb and use of its logo when publishing, sharing or distributing research, analysis or insights.
- The published README does not expressly grant commercial model-training or commercial prediction-product rights.

### Outstanding

Obtain written clarification covering:
1. Private, durable storage of match-level event records.
2. Derived event features and analytics.
3. Model training and evaluation.
4. Commercial prediction outputs.
5. Redistribution limits.
6. Attribution and logo obligations.

### Decision

**HOLD pending express rights clarification.** Do not download or use the records in the commercial product pipeline until the intended use is confirmed. The dataset remains a promising research candidate, not a broad current-season provider.

## 3. schochastics/football-data

Repository: https://github.com/schochastics/football-data

### Published evidence

- README states 1,237,935 matches across 207 top-tier domestic leagues and 20 international tournaments, 1888–2023.
- Main results file: 'data/results/games.parquet'; GitHub displays 15.6 MB.
- Documented fields include home/away, date, goals, competition, team identifiers, country/continent and competition level.
- 'full_time' is documented as 'F' (90 minutes), 'E' (extra time) or 'P' (penalty shoot-out); goal values include extra time and penalties.
- Repository identifies ODC-By as its licence.
- Author warns of older historical errors and inconsistent resolution of team mergers, splits and dissolutions.

### Audit limitation

The Parquet bytes could not be downloaded in this pass. No independent schema inspection, checksum, measured row count, missingness/duplicate profile, competition-year distribution or score sample has been completed. README claims remain unverified.

### Decision

**HOLD — historical benchmark only.** Complete the byte-level Parquet audit before considering a separately governed research use. This is not a current-season or future-fixture source.

Tracked in [Issue #105](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/105).

## 4. Argentina: futbol-argentino-data

Repository: https://github.com/rhinoah/futbol-argentino-data

### Published evidence

- README reports 50,357 matches from February 1985 through 2026 across eight competitions, 220 clubs and 171 tournaments.
- README describes daily updates to the current-year file.
- Data licence file distinguishes MIT-licensed code from CC BY-SA 4.0 data, mostly derived from Spanish Wikipedia.
- README says 40,651/50,357 rows (80.7%) do not name another source; 9,706 rows (19.3%) use other sources.
- Mixed-source rows include RSSSF (author acknowledgement conditions), worldfootball (described by the maintainer as personal/non-commercial), and a blog with no published licence/terms.
- The README explicitly states that the project itself does not pursue commercial use.
- The row-level source column is a useful provenance design, but it does not remove source-specific restrictions.

### Decision

**HOLD / not approved for the commercial pipeline.** A separately scoped research-only assessment could consider rows with clearly compatible provenance, but the full mixed-source dataset must not be treated as covered by a single permissive licence. No ingestion or competition-coverage credit.

## 5. Regional source discovery

### Africa and Asia

- 'openfootball/world' advertises Egypt, Morocco, Algeria and Nigeria, plus China and Japan.
- This repository belongs to the existing OpenFootball/football.db source family. It is not an independent corroborating provider. Regional files can be assessed only as same-family coverage extensions, with their own freshness and completeness measurements.
- Afriskaut Dynasty Scouting League 2024 is a limited pre-professional youth event-data release, not senior professional competition coverage. Existing Issue #107 requires an aggregate-only schema/privacy review; identifiable youth-player records must not enter OpenFooty.

### South America

- 'openfootball/south-america' advertises Brazil, Argentina and Colombia but is also part of the existing OpenFootball family.
- The Argentine dataset above is a separate repository but has mixed upstream conditions and an explicit non-commercial project statement.
- BrazilianFootball/Data remains held on CBF underlying-data rights.

### International national teams

- 'martj42/international_results' remains a separate CC0 historical national-team lead with multi-source lineage, tracked by [Issue #53](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/53).
- It is not a club-league feed or future-fixture source. Actual CSV coverage, record-level provenance and stratified verification remain to be inspected.

## 6. Updated decision matrix

| Candidate | Current decision | What would change the decision |
|---|---|---|
| BrazilianFootball/Data | HOLD | CBF rights/access permission plus file-level quality and completeness audit |
| StatsBomb Open Data | HOLD | Written commercial model-use/storage clarification |
| schochastics Parquet | HOLD, historical only | Byte-level schema/quality audit and rights assessment |
| futbol-argentino-data | HOLD, non-commercial/mixed-source | Source-row segregation and compatible rights for intended use |
| openfootball/world | Same-family extension only | Per-file freshness and quality; not independent corroboration |
| openfootball/south-america | Same-family extension only | Per-file freshness and quality; not independent corroboration |
| Afriskaut | Schema/privacy research only | Aggregate-only audit; no youth personal data ingestion |
| martj42 international_results | Historical national-team candidate | CSV inventory, provenance and stratified validation |

## 7. Next execution order

1. Continue Issue #106 only as a rights-first audit; do not run the scraper or retrieve bulk data before permission is established.
2. Seek written StatsBomb clarification for commercial model use and durable storage.
3. Complete the schochastics Parquet byte-level audit using a permitted, successful download route; record commit, size, SHA-256, schema and measured quality.
4. Audit the actual 'martj42/international_results' CSV files for AFCON and World Cup historical coverage.
5. Screen African and Asian candidates outside the OpenFootball family, prioritising clear licences, named upstream sources and row-level provenance.
6. Keep all new observations quarantined until rights, identity, freshness and quality gates pass.

## 8. Safety and project-state confirmation

This review is documentation/research only. It does not authorise scraping CBF or StatsBomb, does not activate any source, and does not change canonical CSVs, competition readiness, training data, prediction inputs or Layer 7. No claim of commercial permission is made where the public evidence is silent or mixed.
