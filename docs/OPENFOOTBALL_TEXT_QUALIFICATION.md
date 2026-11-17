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

## First live parser and freshness probe (2026-11-18)

The first successful live candidate run parsed all declared fixtures from the four files:

| Competition | Expected fixtures | Parsed fixtures | Parsed results | Source file last changed (UTC) | Latest result date | Freshness |
|---|---:|---:|---:|---|---|---|
| Ligue 1 | 306 | 306 | 45 | 2026-10-15 14:36 | 2026-09-20 | stale |
| Eredivisie | 306 | 306 | 63 | 2026-10-15 14:36 | 2026-09-20 | stale |
| Primeira Liga | 306 | 306 | 62 | 2026-10-15 14:36 | 2026-09-20 | stale |
| Scottish Premiership | 198 | 198 | 42 | 2026-10-15 14:36 | 2026-09-20 | stale |
| **Total** | **1,116** | **1,116** | **212** | — | **2026-09-20** | **stale** |

The first probe initially under-counted Scottish fixtures because the file uses the completed-match layout `Home Team 1-0 Away Team`, rather than `Home Team v Away Team 1-0`. That format variant was added to the parser and a regression test; the corrected live run now returns 198 fixtures and 42 results for Scotland.

The file-history metadata in the shallow checkout reports a common latest file change of 2026-10-15 14:36 UTC (33 days before the 2026-11-17 live run). More importantly, the latest completed result in all four files is dated 2026-09-20 (58 days before that run). The configured freshness threshold is 14 days and now checks both source-file modification age and latest-result age. All four files therefore fail freshness. Fixture counts match the files' declared season totals, but only 212 of 1,116 fixtures have completed results in the snapshot, and the result history is stale. These datasets are structurally useful candidate schedule/result history, but **not a current live-results feed and not prediction-ready**. Keep the source held pending a fresher update and repeated freshness monitoring.

## Limitations and promotion gates

- This is one source family. It cannot independently verify the existing JSON files.
- Football.TXT provides match schedules/results in these files; it does not supply the broad match-statistics fields required by Layer 7.
- Kickoff times are local source times without a timezone. Do not convert to UTC without separate timezone evidence.
- The parser is a conservative subset, not a complete implementation of every Football.TXT level/extension. It does not parse lineups, player events, referee, attendance, or detailed statistics.
- A successful parse proves structural compatibility only. It does not prove completeness, correctness, freshness, or prediction readiness.
- Before any promotion: run the parser and integrity tests, inspect per-file counts/date ranges, reconcile selected teams/fixtures/scores against an independent permitted source, measure update cadence over repeated runs, and document missing/duplicate/conflicting records.
- Do not merge candidate-store files into canonical data, train the prediction model on them, or mark competitions active until those gates pass.
