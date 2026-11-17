# OpenFooty Data Engine — Progress Tracker

Last reconciled: 2026-11-17 (UTC; M1/M2 continuation review)  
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
| 9 | Identity and data verification | IN PROGRESS | Source-native IDs, provenance, hashes, structural integrity checks, and held/unverified observations are present. A preliminary 10-row-per-league fixture comparison aligned PL 10/10, Bundesliga 10/10, and La Liga 8/10; two La Liga team-pair discrepancies were confirmed against official league schedules. Broader fixture/score reconciliation and a complete unresolved-identity workflow remain outstanding. |
| 10 | Automated collection | IMPLEMENTED | Daily scheduled and manual GitHub Actions workflows are present. The combined workflow that includes OpenLigaDB had not yet produced its first collection artifact as of the latest recorded check. Verify both scheduled and manual execution and artifact persistence. |
| 11 | Diagnostics and reporting | IN PROGRESS | Collection integrity and freshness audits exist; workflow artifacts preserve CSVs and audit output. Expand/verify run-level source/competition outcome reporting, missing-data metrics, and repeat-run reliability. |
| 12 | Production readiness | IN PROGRESS | Unit tests, lint, and live OpenFootball smoke checks have passed in recorded runs. Full combined collection, recovery/repeatability, independent source reconciliation, coverage acceptance, and end-to-end operational verification remain open. |

## Current source status

| Source | Data observed | Status | Permitted use now |
|---|---|---|---|
| OpenFootball (CC0/public-domain dataset family) | 2026/27 fixtures and completed results for 8 domestic competitions | `parser_tested`; freshness warning | Parser/structure testing and historical/fixture observations with explicit freshness caveats. Not validated/active for current predictions. |
| OpenLigaDB (ODbL 1.0 documented public API) | 2026 season catalogue and PL/La Liga/Bundesliga match payloads; provider-native IDs, result metadata, future kickoffs | `probe_only` / observations quarantined | Store provider-native observations separately. No canonical promotion, derived standings, training, or prediction use until independent reconciliation and repeated freshness checks pass. |
| Other candidate sources | Candidate screening only | `discovered`, `held`, or `excluded` as recorded in [docs/SOURCE_REGISTER.md](SOURCE_REGISTER.md) | No ingestion unless source-specific rights, lineage, access, and coverage gates pass. |

### OpenFootball freshness finding

The 2026-11-17 inspected collection contained 2,916 fixtures and 441 completed results across eight competitions. The latest completed result in every competition was 2026-09-20, and 447 past-dated fixtures had no result row. The source's successful retrieval and zero structural integrity errors do not establish freshness. Keep the source at `parser_tested`, not `validated` or `active`.

### OpenLigaDB preliminary fixture reconciliation

The qualification artifact (Actions run `44053171617`) provides ten sample match records per available target league. Comparing dates and ordered home/away identities against the OpenFootball smoke artifact (run `44070147138`), with common club-name variants normalized, aligned 10/10 Premier League, 8/10 La Liga, and 10/10 Bundesliga sample rows. The two unmatched La Liga rows are:
- OpenLigaDB match `85341`: AZ Alkmaar vs FC Malaga; official La Liga Matchday 1 lists Atlético de Madrid vs Málaga CF on 2026-08-19.
- OpenLigaDB match `85347`: AFC Ajax vs FC Sevilla; official La Liga Matchday 2 lists Athletic Club vs Sevilla FC on 2026-08-22.

The official references are https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-1 and https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-2. This is a small first-record sample, not a full audit; OpenFootball is not ground truth because it remains only parser-tested. The qualification artifact contains no sample score values, so result-score reconciliation remains open. No OpenLigaDB records are promoted.

### OpenLigaDB coverage finding

The corrected qualification artifact from Actions run `44053171617` parsed all four catalogue fields for all 88 catalogue rows and found 88 distinct shortcuts. For the configured target competitions it observed:
- Premier League: 380 match rows; 100 finished/result rows; 280 future rows with explicit UTC kickoff; latest finished match 2026-11-08 16:30 UTC.
- La Liga: 380 match rows; 109 finished/result rows; 261 future rows with explicit UTC kickoff; latest finished match 2026-11-02 20:00 UTC.
- Bundesliga: 306 match rows; 81 finished/result rows; 225 future rows with explicit UTC kickoff; latest finished match 2026-11-08 18:30 UTC.
- The configured Serie A, Ligue 1, Eredivisie, and Primeira Liga shortcuts were absent from that 2026 catalogue response.

These are provider-returned observations, not independently verified facts. OpenLigaDB is community-entered and does not guarantee accuracy, completeness, or timeliness. OpenLigaDB's 2026-08-10 announcement confirms that per-match `resultTypeKind`, not numeric `resultTypeID` alone, carries score semantics. The adapter preserves raw result JSON and the global catalogue; no score is selected or promoted.

## Immediate priorities

1. **M1 — first combined collection artifact (BLOCKED ON MANUAL DISPATCH):** the combined `Collect Football Data` workflow was inspected on `main` and is configured to run OpenFootball collection followed by quarantined OpenLigaDB observations, preserving the OpenLigaDB cache and uploading `data/processed/*` as a 90-day artifact. The available GitHub connection cannot dispatch Actions for this private repository or enumerate its runs. A repository owner must trigger the workflow once; then inspect the artifact for all expected CSVs, `provider_match_observations.csv`, `collection_audit.json` (if emitted by the collector), row counts, provenance, and cache persistence. Do not record M1 acceptance until the actual run and artifact are inspected.
2. **M2 — independent source qualification (NO NEW SOURCE PASSED):** the 2026-11-17 continuation review reconfirmed that OpenFootball mirrors/footballcsv are not independent, open-matchday is excluded due non-commercial terms and restricted upstream lineage, and StatsBomb remains research-only/held. Sporting Events advertises commercial use with attribution, but its football dataset page reported 171 events and a last update of 2026-08-04; match-level coverage, upstream lineage, automated-access permission, and current freshness are unverified. It is held as an event-calendar lead, not an eligible match-data source. Continue screening without relaxing the source gates.
3. **OpenLigaDB verification:** resolve the two sampled La Liga fixture/team-pair discrepancies, expand cross-source fixture and UTC-kickoff reconciliation, then compare regulation-time scores using per-match `resultTypeKind=After90Minutes` (never `resultTypeID` alone); repeat collection on separate days to measure freshness and corrections. Keep observations quarantined until all gates pass.
4. **Competition expansion:** build a per-competition coverage matrix for all 20 targets. Do not label a competition supported based on catalogue presence alone.
5. **Match-statistics source discovery:** keep the dataset empty until upstream rights and access conditions are verified.

## Milestone issues

- [Issue #3 — M1: Validate first live OpenFootball collection and CSV artifacts](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/3)
- [Issue #11 — M2: Qualify a genuinely independent, permitted no-key football data source](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/11)

## Status-change rule

For every layer status change, record the evidence: commit/PR, test or workflow run, artifact/report, source review, and remaining caveats. A layer becomes `COMPLETE` only after all acceptance criteria in [PROJECT_GUIDELINES.md](../PROJECT_GUIDELINES.md) and the original project specification are satisfied.
