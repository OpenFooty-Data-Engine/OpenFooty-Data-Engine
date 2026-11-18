# OpenFootball Football.TXT candidate qualification

Last reviewed: 2026-11-18

## Source family and rights

The `openfootball/europe` and `openfootball/world` repositories describe their football.db schema, datasets and scripts as public-domain / CC0. The regional repositories belong to the same OpenFootball source family as `openfootball/football.json`; they are not independent providers and must not be counted as independent corroboration.

- Europe: https://github.com/openfootball/europe
- World: https://github.com/openfootball/world
- Format specification: https://openfootball.github.io/spec/
- CC0 text: https://creativecommons.org/publicdomain/zero/1.0/

CC0 is the repository's stated dedication. The project still preserves source URL, repository, commit SHA, retrieval timestamp and parser version for traceability. Repository contents are offered as-is; rights in third-party material, if any, are not automatically cleared by the dataset dedication.

## Initial 2026/27 candidate catalogue

| Competition | Repository | File | Catalogue status |
|---|---|---|---|
| Ligue 1 | `openfootball/europe` | `france/2026-27_fr1.txt` | candidate |
| Eredivisie | `openfootball/europe` | `netherlands/2026-27_nl1.txt` | candidate |
| Primeira Liga | `openfootball/europe` | `portugal/2026-27_pt1.txt` | candidate |
| Scottish Premiership | `openfootball/europe` | `scotland/2026-27_sco1.txt` | candidate |

These are additional Football.TXT files beyond the existing eight JSON catalogue entries. The new catalogue intentionally does not register older Kenya/Nigeria/MLS files as current 2026/27 seasons. They may be evaluated separately for historical use.

## Implementation

The new `openfootball_text_git` source:
- retrieves public Git repositories without sports API keys or GitHub API tokens;
- restricts repository names to the `openfootball/*` namespace;
- validates relative `.txt` paths and refs;
- uses shallow sparse Git checkouts and records the checked-out commit SHA;
- does not scrape GitHub HTML or bypass access controls.

The `openfootball_text` parser supports the Level 1 match schedule/result subset present in the candidate files:
- matchday/round headings;
- weekday/month/day dates, with optional year;
- explicit local kickoff times;
- home/away team names separated by `v`, or completed-match scores placed between the home and away team names;
- full-time scores and optional half-time scores;
- optional venue text following `@`.

For date lines without a year, the parser infers the season year and rolls forward when the month decreases (for example December to January). This is a documented convention, not a source-provided timezone or UTC kickoff. Kickoff timezone remains blank. Unsupported lines are ignored; the parser fails if it cannot identify any fixtures. Missing scores remain missing and never become 0–0.

## Quarantine and run command

The new command writes to a separate candidate store by default, not the existing canonical `data/processed` store:

```bash
openfooty collect-openfootball-text
```

Optional paths:

```bash
openfooty collect-openfootball-text \
  --config config/openfootball_text_candidates.toml \
  --cache-dir data/cache/sources \
  --data-dir data/candidates/openfootball_text
```

Outputs include candidate `competitions.csv`, `seasons.csv`, `teams.csv`, `fixtures.csv`, `results.csv`, and `openfootball_text_collection_report.json`. The report records per-competition source commit, URL, retrieval time, row counts, scheduled-fixture count and `candidate_quarantine` status.

## Corrected five-file live parser and freshness probe (2026-11-17)

The live candidate run parsed all declared fixtures from the five files:

| Competition | Expected fixtures | Parsed fixtures | Parsed results | Source file last changed (UTC) | Latest result date | Freshness |
|---|---:|---:|---:|---|---|---|
| Ligue 1 | 306 | 306 | 45 | 2026-09-21 10:36 | 2026-09-20 | stale |
| Eredivisie | 306 | 306 | 63 | 2026-09-21 10:36 | 2026-09-20 | stale |
| Primeira Liga | 306 | 306 | 62 | 2026-09-21 10:36 | 2026-09-20 | stale |
| Scottish Premiership | 198 | 198 | 42 | 2026-10-01 15:06 | 2026-09-20 | stale |
| Türkiye Süper Lig | 306 | 306 | 36 | 2026-10-06 10:55 | 2026-09-07 | stale |
| **Total** | **1,422** | **1,422** | **248** | — | — | **stale** |

The first probe initially under-counted Scottish fixtures because the file uses the completed-match layout `Home Team 1-0 Away Team`, rather than `Home Team v Away Team 1-0`. That format variant was added to the parser and a regression test; the corrected live run returns 198 Scottish fixtures and 42 results. The Türkiye file adds 306 fixtures and 36 results.

**Freshness timestamp correction:** the first shallow clone reported the repository HEAD timestamp as if it were each file's last modification time. That was not valid path-specific evidence. The collector now fetches full Git history before calling `git log -- <file>`, and a regression test verifies this behavior. The corrected file-history dates are 2026-09-21 for Ligue 1/Eredivisie/Primeira Liga, 2026-10-01 for Scotland and 2026-10-06 for Türkiye. The latest completed result is 2026-09-20 in the first four files (58 days old at the 2026-11-17 run) and 2026-09-07 in Türkiye (71 days old). All five fail the configured 14-day file-age and result-age thresholds. Fixture counts match declared season totals, but only 248 of 1,422 fixtures have completed result rows in this snapshot. These datasets are structurally useful candidate schedules/results, but **not a current live-results feed and not prediction-ready**. Keep all five held pending fresher updates and repeated freshness monitoring.

## Limitations and promotion gates

- This is one source family. It cannot independently verify the existing JSON files.
- Football.TXT provides match schedules/results in these files; it does not supply the broad match-statistics fields required by Layer 7.
- Kickoff times are local source times without a timezone. Do not convert to UTC without separate timezone evidence.
- The parser is a conservative subset, not a complete implementation of every Football.TXT level/extension. It does not parse lineups, player events, referee, attendance, or detailed statistics.
- A successful parse proves structural compatibility only. It does not prove completeness, correctness, freshness, or prediction readiness.
- Before any promotion: run the parser and integrity tests, inspect per-file counts/date ranges, reconcile selected teams/fixtures/scores against an independent permitted source, measure update cadence over repeated runs, and document missing/duplicate/conflicting records.
- Do not merge candidate-store files into canonical data, train the prediction model on them, or mark competitions active until those gates pass.


## Automated freshness monitoring — 18 November 2026

The candidate-only qualification workflow is configured to run on:
- manual `workflow_dispatch`;
- a weekly Monday schedule at 05:17 UTC;
- pushes to `main` that change the candidate catalogue, parser, Git retrieval adapter, or this workflow;
- pull requests touching those same paths.

Each run retrieves the current candidate files from the OpenFootball repositories, records commit and per-file modification evidence, parses into the separate candidate store, and uploads the collection report and candidate CSVs as a GitHub Actions artifact. The workflow is a freshness/structure monitor, not a promotion mechanism.

The 17 November and 18 November runs found all five candidate files structurally parseable (1,422/1,422 expected fixtures) but stale against the configured 14-day thresholds; only 248 completed result rows were present. The first post-merge run is now retained below. Until repeated runs demonstrate timely updates and permitted independent reconciliation is complete, all Football.TXT candidates remain quarantined and must not be counted as prediction-ready coverage.


## Automated candidate recheck — 18 November 2026

The PR qualification run and the post-merge main run both completed successfully. The post-merge run is the durable baseline:

- Main workflow run: [44364604077](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44364604077)
- Main artifact: [14455493330](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44364604077/artifacts/14455493330)
- Main artifact SHA-256: `2e49df1b759df149ed385984df2b7e06edd26564c0c82d2d43034f59b24f48fa`
- PR qualification run: [44364260199](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44364260199), artifact 14455238524.
- Collection window: `2026-11-18T17:57:02Z` to `2026-11-18T17:57:07Z`
- All five files parsed successfully; 1,422/1,422 expected fixtures and 248 results were retained.
- All five candidates still fail the 14-day freshness threshold.

| Competition | Fixtures | Results | Source file age | Latest result age |
|---|---:|---:|---:|---:|
| Ligue 1 | 306 | 45 | 58 days | 59 days |
| Eredivisie | 306 | 63 | 58 days | 59 days |
| Primeira Liga | 306 | 62 | 58 days | 59 days |
| Scottish Premiership | 198 | 42 | 48 days | 59 days |
| Türkiye Süper Lig | 306 | 36 | 43 days | 72 days |
| **Total** | **1,422** | **248** | — | — |

The same OpenFootball Europe commit (`63df627f3c87ce71708f016522ea236cf74332c3`) supplied all five candidate files. This is one source family and one repository snapshot, not five independent providers. Fixture-count agreement and successful parsing establish structural coverage only. The long gap between the latest results and the observation date makes the candidate files unsuitable as a live or current-results feed.

**Decision unchanged:** all five remain `candidate_quarantine`; no source activation, canonical promotion, training, prediction use, or independent-corroboration credit. Repeated weekly runs will measure whether the source resumes timely updates, but cannot substitute for independent score/fixture reconciliation.


## Post-merge execution checkpoint — 18 November 2026

PR #182 was merged to `main` as `3f3fa520b0b9528375d7d15f8e99525606010d51`. Post-merge Tests run [44364604091](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44364604091) passed, including unit tests/lint and the live OpenFootball source smoke test; the Football.TXT test in the Tests workflow was skipped by its existing condition. The dedicated post-merge candidate workflow [44364604077](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44364604077) also succeeded and its artifact [14455493330](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44364604077/artifacts/14455493330) was downloaded and inspected.

The post-merge run reproduced the PR result: all 1,422 expected fixtures parse, 248 results are present, and all five candidate files remain stale (43–58 days since source-file modification; latest results 59–72 days old). All five stay quarantined. The durable machine-readable report is `diagnostics/OPENFOOTBALL_TEXT_FRESHNESS_RECHECK_2026-11-18.json`.

The official DFL/DFB scheduling update published 5 November 2026 confirms exact 2. Bundesliga kickoff times only through Matchday 18 and says the next round of exact scheduling will be announced no later than the week beginning 21 December 2026. Therefore the remaining 144 Matchday 19–34 kickoff checks are not presently closable from the official exact-time schedule; do not infer exact UTC kickoffs from the provisional fixture list. See https://www.bundesliga.com/en/bundesliga/news/confirmed-kick-off-times-dates-2026-27-fixtures-23955.

### Current queue after this checkpoint
1. 11footy #139: use only independent key-authentication and rights/provenance evidence; no unapproved external contact; source remains quarantined.
2. OpenLigaDB #77/#115: preserve all unresolved La Liga/UEFA anomalies and continue permitted non-rights-blocked audits. 2. Bundesliga has 306/306 pairings and 99/99 completed scores checked; exact kickoff evidence is 162/306, with 144 pending until DFL scheduling is published.
3. OpenLigaDB #88/#174: LALIGA and UEFA bulk-reference work remains rights-held; seek permission or licensed alternatives, not scraping.
4. Independent no-key candidates #11: continue read-only rights/provenance/coverage screens; no adapters until gates pass.
5. OpenFootball #111: freshness automation is active, but five monitored candidates remain stale; additional world-repository files naming RSSSF as upstream are held pending rights review.
6. Historical event datasets: StatsBomb, Wyscout and IMPECT remain separate scoped qualification tasks.
7. Production consolidation and Layer 12 remain downstream of source gates.

No canonical observations, production mappings, training data, predictions, or model weights were changed.
