# OpenFooty Data Engine — Progress Tracker

Last reconciled: 2026-11-17 (UTC; first combined collection artifact inspected)  
Repository: [Cyber-Ghorst/OpenFooty-Data-Engine](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine)

This tracker records implementation separately from verification. Statuses are evidence-based and must not be upgraded merely because code has been committed.

## Layer status

| Layer | Scope | Status | Current evidence / remaining acceptance work |
|---:|---|---|---|
| 1 | Project foundation | IMPLEMENTED | Python package, CLI, versioned CSV schemas, configuration, tests, and documentation exist. Confirm a clean install and manual CLI operation as part of production acceptance. |
| 2 | Public-source extraction and adapters | IN PROGRESS | OpenFootball public Git dataset adapter is parser-tested. OpenLigaDB documented no-key API adapter writes quarantined provider observations. Need independent-source qualification and repeated source validation; do not treat the two adapters as independent corroboration without evidence. |
| 3 | Competition discovery and coverage | IN PROGRESS | Eight OpenFootball 2026/27 domestic competitions are configured and parser-tested. OpenLigaDB's corrected 2026 catalogue showed target Premier League, La Liga, and Bundesliga coverage only; Serie A, Ligue 1, Eredivisie, and Primeira Liga shortcuts were absent in that probe. The 20-competition target is not met. |
| 4 | Fixture collection | IN PROGRESS | OpenFootball returned 2,916 fixture rows across eight competitions. OpenLigaDB probe observed 280 Premier League, 261 La Liga, and 225 Bundesliga future rows with explicit UTC kickoffs, but those remain provider observations, not canonical verified fixtures. Verify freshness and fixture changes. |
| 5 | Historical results | IN PROGRESS | OpenFootball returned 441 completed results, but all eight competitions' latest completed result was 2026-09-20 in the inspected 2026-11-17 snapshot; 447 past-dated fixtures lacked result rows. OpenLigaDB reported 100/109/81 finished-result rows for PL/La Liga/Bundesliga, but score semantics and accuracy remain unverified. |
| 6 | Standings and team performance | IMPLEMENTED | Provisional standings and team-performance CSVs are derived from completed results and audited. They are explicitly non-official and are only as current/reliable as their result inputs; do not use stale inputs as current prediction data. |
| 7 | Match statistics | BLOCKED | No eligible, provider-cleared broad current-season match-statistics source has passed rights and access review. Keep match-statistics datasets empty rather than importing restricted, estimated, or unclear-lineage data. |
| 8 | Player information | NOT STARTED | No player, squad, injury, suspension, or availability adapter has passed source qualification. |
| 9 | Identity and data verification | IN PROGRESS | Source-native IDs, provenance, hashes, structural integrity checks, and held/unverified observations are present. Cross-source team/fixture/score reconciliation and a complete unresolved-identity workflow remain outstanding. |
| 10 | Automated collection | IMPLEMENTED | Daily scheduled and manual GitHub Actions workflows are present. Combined manual run #1 (`44060793385`) completed successfully and uploaded artifact `14316714630`; all nine steps passed. Cache key `openligadb-state-44060793385` was saved. Repeat-run cache restoration and scheduled execution remain unverified. |
| 11 | Diagnostics and reporting | IN PROGRESS | Combined run #1 artifact includes `collection_audit.json` and `openligadb_collection_report.json`; independent artifact inspection found no duplicate primary keys, missing provenance fields, or orphan fixture/result/team/competition/season references. Freshness warnings and 447 past-dated fixtures without results remain. Verify repeat-run reporting and reliability. |
| 12 | Production readiness | IN PROGRESS | Unit tests, lint, live OpenFootball smoke checks, and the first combined OpenFootball + quarantined OpenLigaDB collection passed. Artifact `openfooty-csv-44060793385` (Actions run `44060793385`, artifact ID `14316714630`, SHA-256 `7ff6d456a13eb116bcdd68816eb79f7593f420851b4c9b1a85b7154953df6703`) was inspected: 8 competitions, 156 teams, 2,916 fixtures, 441 results, and 1,066 OpenLigaDB observations. Structural checks passed; OpenFootball results are stale and OpenLigaDB observations remain unverified. Repeat-run cache restore, independent reconciliation, coverage expansion, and end-to-end operational verification remain open. |

## Current source status

| Source | Data observed | Status | Permitted use now |
|---|---|---|---|
| OpenFootball (CC0/public-domain dataset family) | 2026/27 fixtures and completed results for 8 domestic competitions | `parser_tested`; freshness warning | Parser/structure testing and historical/fixture observations with explicit freshness caveats. Not validated/active for current predictions. |
| OpenLigaDB (ODbL 1.0 documented public API) | 2026 season catalogue and PL/La Liga/Bundesliga match payloads; provider-native IDs, result metadata, future kickoffs | `probe_only` / observations quarantined | Store provider-native observations separately. No canonical promotion, derived standings, training, or prediction use until independent reconciliation and repeated freshness checks pass. |
| Other candidate sources | Candidate screening only | `discovered`, `held`, or `excluded` as recorded in [docs/SOURCE_REGISTER.md](SOURCE_REGISTER.md) | No ingestion unless source-specific rights, lineage, access, and coverage gates pass. |

### OpenFootball freshness finding

The 2026-11-17 inspected collection contained 2,916 fixtures and 441 completed results across eight competitions. The latest completed result in every competition was 2026-09-20, and 447 past-dated fixtures had no result row. The source's successful retrieval and zero structural integrity errors do not establish freshness. Keep the source at `parser_tested`, not `validated` or `active`.

### OpenLigaDB coverage finding

The corrected qualification artifact from Actions run `44053171617` parsed all four catalogue fields for all 88 catalogue rows and found 88 distinct shortcuts. For the configured target competitions it observed:
- Premier League: 380 match rows; 100 finished/result rows; 280 future rows with explicit UTC kickoff; latest finished match 2026-11-08 16:30 UTC.
- La Liga: 380 match rows; 109 finished/result rows; 261 future rows with explicit UTC kickoff; latest finished match 2026-11-02 20:00 UTC.
- Bundesliga: 306 match rows; 81 finished/result rows; 225 future rows with explicit UTC kickoff; latest finished match 2026-11-08 18:30 UTC.
- The configured Serie A, Ligue 1, Eredivisie, and Primeira Liga shortcuts were absent from that 2026 catalogue response.

These are provider-returned observations, not independently verified facts. OpenLigaDB is community-entered and does not guarantee accuracy, completeness, or timeliness. Result-type IDs still require semantic verification before score promotion.

## Immediate priorities

1. **M1 — first combined collection artifact (FIRST-RUN ACCEPTANCE PASSED; REPEAT-RUN CHECK PENDING):** manual Actions run `44060793385` completed successfully on `main` at `f3274b2a49d591dd4abc2e7e3f3263111d56e816`. Artifact `openfooty-csv-44060793385` (ID `14316714630`, SHA-256 `7ff6d456a13eb116bcdd68816eb79f7593f420851b4c9b1a85b7154953df6703`) contains nine expected CSV/JSON files. Independent inspection found 8 competitions, 156 teams, 2,916 fixtures, 441 results, 156 standings, 156 team-performance rows, and 1,066 quarantined OpenLigaDB observations; no duplicate primary keys, missing provenance fields, or orphan relationships were found. The workflow saved cache key `openligadb-state-44060793385`. The first-run collection/artifact acceptance is satisfied. Still require a subsequent run to prove cache restoration, unchanged-marker behavior, and repeat-run consistency; do not call Layer 10 or M1 fully complete until then.
2. **M2 — independent source qualification (NO NEW SOURCE PASSED):** the 2026-11-17 continuation review reconfirmed that OpenFootball mirrors/footballcsv are not independent, open-matchday is excluded due non-commercial terms and restricted upstream lineage, and StatsBomb remains research-only/held. Sporting Events advertises commercial use with attribution, but its football dataset page reported 171 events and a last update of 2026-08-04; match-level coverage, upstream lineage, automated-access permission, and current freshness are unverified. It is held as an event-calendar lead, not an eligible match-data source. Continue screening without relaxing the source gates.
3. **OpenLigaDB verification:** independently reconcile representative teams, fixtures, UTC kickoffs, and final-score semantics; repeat collection on separate days to measure freshness and corrections. Keep observations quarantined until all gates pass.
4. **Competition expansion:** build a per-competition coverage matrix for all 20 targets. Do not label a competition supported based on catalogue presence alone.
5. **Match-statistics source discovery:** keep the dataset empty until upstream rights and access conditions are verified.

## Milestone issues

- [Issue #3 — M1: Validate first live OpenFootball collection and CSV artifacts](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/3)
- [Issue #11 — M2: Qualify a genuinely independent, permitted no-key football data source](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/11)

## Status-change rule

For every layer status change, record the evidence: commit/PR, test or workflow run, artifact/report, source review, and remaining caveats. A layer becomes `COMPLETE` only after all acceptance criteria in [PROJECT_GUIDELINES.md](../PROJECT_GUIDELINES.md) and the original project specification are satisfied.
