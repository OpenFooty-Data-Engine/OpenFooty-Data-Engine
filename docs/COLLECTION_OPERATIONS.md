# Collection Operations

## Current source and schedule decision — 9 December 2026

- OpenLigaDB is **retired for new collection**. The source switch is OFF. Both the combined collector and the dedicated OpenLigaDB workflow must skip all new OpenLigaDB requests. Preserve the existing provider observations, hashes and correction overlays unchanged.
- ESPN's quarantine workflow is schedule-only once every seven days at `30 20 * * 0` UTC (Sunday 23:30 EAT). Seven competitions × seven calendar dates = 49 planned requests, below the 50-request rolling seven-day hard cap. Manual dispatch is removed; a non-cancelling concurrency group and job-level `schedule`/first-attempt guard block manual and GitHub rerun attempts. The adapter rejects windows longer than seven days and reports the budget policy. Before any ESPN network request, the workflow appends a 49-request reservation to `diagnostics/espn/request_budget_ledger.json` on `diagnostics-reports`; reservations remain charged for the full rolling seven days even if collection fails or is partial. The ledger push must succeed or collection fails closed. On 9 December 2026 the ledger was pre-seeded with five confirmed natural runs from 5–9 December (49 requests each; 245 historical requests) so the migration does not reset consumed quota. The next weekly attempt may therefore fail closed until the remaining historical reservations expire; do not rerun it. The job is serialized and only the first scheduled attempt may reserve or collect. Verify each natural weekly run and do not manually dispatch or rerun. Inspect only natural artifacts; do not manually dispatch or use an empty/partial run as proof of coverage.
- ESPN snapshot restore discovers the actual unexpired artifact name for the previous successful run, including the `-attempt-N` suffix. Compare only when season, ordered competition-slug list and window length match; otherwise establish a new baseline. The first seven-competition run's diff used a five-competition predecessor and is not accepted as a same-scope comparison.
- ESPN's normalized JSON, Markdown and run metadata are retained as a 90-day Actions artifact and are being added to append-only `diagnostics-reports` publication for natural scheduled runs. Raw HTTP response bodies are not currently retained by this adapter; do not describe the normalized fixture artifact as raw payload retention.
- The combined daily workflow still collects OpenFootball and builds the coverage/run reports. Other narrow Saudi quarantine collectors retain their individual source gates and must be assessed on freshness and status quality.
- The combined daily collection is scheduled at 22:40 UTC / 01:40 EAT. Inspect it 46–52 minutes after the scheduled start; do not declare a missed run without checking the actual run history. If the private run list is inaccessible, report the run as unverified. Never manually dispatch or rerun it for acceptance evidence.
- Blacksmith managed GitHub Actions runners are the selected CI path. The actual runner has been observed on a natural ESPN job; the Free quota balance still requires dashboard confirmation. Keep GitHub fallbacks and all schedules until natural collection and durable diagnostics are verified. CircleCI configuration remains inert and is not the migration target.

## Scheduled collection

GitHub Actions workflow: `.github/workflows/collect-football-data.yml`

- All scheduled collection and source-retrieval jobs are aligned to **01:40 East Africa Time (EAT, UTC+3)**. GitHub Actions cron is expressed in UTC, so the daily schedule is `40 22 * * *` (22:40 UTC on the previous calendar day).
- Open-matchday's existing Monday/Thursday schedule entries remain gated by its owner-directed HELD/OFF source switch. They must skip before any fixture CSV request; do not dispatch them.
- The Football.TXT candidate capture and Wyscout metadata audit remain Monday EAT; the OpenLigaDB collector and qualification probe are now manual-only and source-switch gated (switch OFF).
- GitHub may delay scheduled workflow delivery; the configured cron time is not proof that a run started or completed.
- Uses the configured OpenFootball 2026/27 candidate catalogue.
- Performs a shallow public Git clone; no sports API key or GitHub API token is required.
- Retries transient Git transport/process failures up to three total attempts per Git command, with bounded 1- and 2-second delays; permanent validation/parser failures are not retried.
- Uses a shared concurrency group so scheduled and manually triggered runs do not overlap. OpenLigaDB retrieval is currently disabled by the source-control switch; its historical cache and observations remain available but no new requests should be made.
- Collects OpenFootball payloads and normalized observations into source-specific quarantine; the collector itself does not write canonical CSV datasets.
- After successful collection, runs the explicit raw-hash, source-identity, batch-integrity and natural-key-checked promotion command to publish canonical competitions, seasons, teams, fixtures and results under `data/processed/`.
- Ensures `results.csv` and `match_statistics.csv` exist as schema-only files when a source has no observations for those datasets; empty files do not represent imputed statistics.
- Uploads canonical CSV datasets, the promotion decision report, retained quarantine evidence and run diagnostics as a workflow artifact retained for 90 days.
- Runs an integrity audit for expected fixture counts, duplicate identifiers, fixture/team/result relationships, derived-stat consistency, required provenance, and timezone preservation. The collector exits unsuccessfully when audit errors are detected.
- The freshness audit reports the latest completed-result date and past-dated fixtures without results per competition. It emits a warning when the latest result is more than 21 days old; this warning does not fail collection, but it prevents source promotion to `validated` or `active` without review.
- Uses a concurrency group so scheduled and manually triggered runs do not overlap. The daily natural schedule remains 22:40 UTC / 01:40 EAT; the ESPN quarantine workflow has its own 20:30 UTC / 23:30 EAT schedule.
- CI also performs a live OpenFootball source smoke test after unit tests and lint pass; the smoke-test CSV files and audit report are uploaded as a 90-day artifact. Fork PRs stay on GitHub-hosted `ubuntu-latest`; same-repository test/lint jobs use the configured `OPENFOOTY_RUNNER_LABELS` runner when available.

## First combined collection run — 2026-11-17

The first manual combined run succeeded: [Actions run 44060793385](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44060793385). Both the OpenFootball and OpenLigaDB collection steps completed, and artifact `openfooty-csv-44060793385` (ID `14316714630`) was uploaded with eight CSV datasets and two JSON reports. The artifact was inspected; detailed row counts and data-quality findings are in [the combined collection audit](COMBINED_COLLECTION_AUDIT_2026-11-17.md).

M1's first-run execution and artifact delivery are verified. Repeatability is not yet accepted: inspect a second run to confirm that the OpenLigaDB change-marker cache and observation CSV are restored, unchanged markers skip full-season retrieval, and all existing observations remain present. The first run alone cannot prove persistence.

The OpenLigaDB artifact exposed a material La Liga roster contamination: four Dutch clubs appear in the `la1` data and four official 2026/27 clubs are absent. Do not promote or use those observations. OpenFootball's latest completed result was 58 days old, with 447 past-dated fixtures missing results; do not use the stale result snapshot for current predictions.

## Retry and idempotency behavior

OpenFootball retrieval retries are bounded per Git command. Raw payloads are addressed by SHA-256 in quarantine; normalized envelopes are stored separately. The collector does not upsert canonical keys. OpenLigaDB separately polls current-group change markers and skips full-season match retrieval when the marker and supplemental schema version are unchanged; its state file and provider-observation CSV must both be restored together. If the observation CSV is absent, the adapter deliberately forces a refresh rather than trusting a marker-only cache.

A failed workflow still uploads any available processed files and source-switch skip records with `if: always()`. Inspect the run summary and artifact before retrying a failed run; do not blindly rerun a source that may have partially completed. A workflow's configured schedule or a successful push-triggered CI job is not proof that the daily `schedule` event has executed. Verify a natural scheduled run before claiming the Layer 10 scheduled-execution acceptance criterion.

## On-demand collection

From a local checkout:

```bash
pip install -e .
openfooty collect-openfootball
```

To rebuild the derived tables from already stored fixtures and results without retrieving the source again:

```bash
openfooty derive-performance
```

Or trigger **Collect Football Data** manually from the repository's GitHub Actions tab. The manual workflow uses the same collection, derivation, and audit code path as the scheduled run.

## Output

The collector writes:
- `competitions.csv`
- `seasons.csv`
- `teams.csv`
- `fixtures.csv`
- `results.csv`
- `standings.csv` — calculated table from completed results
- `team_performance.csv` — overall/home/away records, goals, clean sheets, failed-to-score counts, and last-five/last-ten form

The `data/` directory is git-ignored. Use the workflow artifact for remote CSV access; do not commit frequently changing generated datasets into the source-code repository.

## Derived-table interpretation

The standings and performance files are calculated from completed, validated result rows. They are not copied from an official league table. The provisional ranking order is points, goal difference, goals scored, wins, then team name as a deterministic fallback. Competition-specific tie-break rules such as head-to-head are not inferred; `is_official=false` and `ranking_method` make this explicit.

Form strings are ordered oldest-to-newest within the selected last five or last ten completed matches. Missing or invalid scores are never imputed. A team with fixtures but no completed results appears in `standings.csv` with zero played; it does not receive a `team_performance.csv` row until it has a completed result.

## Verified live collection

On 2026-11-17, GitHub Actions test run #111 completed the live-source smoke-test job successfully on main commit `7425d06b03acf5c7d701601f009fa4d5579ca223`. The artifact contained all seven normalized CSV datasets and `collection_audit.json`:

- 8 competitions
- 8 seasons
- 156 teams
- 2,916 fixtures
- 441 completed results
- 156 provisional standings rows
- 156 team-performance rows

The original integrity audit reported 0 errors and 0 warnings. Independent inspection confirmed no duplicate fixture/result/team keys, no orphan result rows, and no fixture references to missing teams. Unknown kickoff times and timezones remained blank rather than being inferred. All rows carried source URL, retrieval time, parser version, and record hash; the source does not supply source-native record IDs.

## Freshness finding and audit policy

The 2026-11-17 artifact was retrieved successfully, but all eight competitions' latest completed result was dated 2026-09-20. There were 447 past-dated fixtures without result rows across the eight competitions. GitHub commit history for all eight configured JSON files shows their latest update at 2026-09-22 09:33:49 UTC. This is a stale source snapshot, despite successful retrieval and structural integrity.

The original audit version did not measure result freshness or report past-dated fixtures without results. The audit report now distinguishes fixture catalogue coverage from result completeness (audit version 4). `coverage_percent` remains only as a backwards-compatible alias for `fixture_catalogue_coverage_percent`; it must never be interpreted as result coverage. The explicit result fields are:
- `fixture_catalogue_coverage_percent`: normalized fixture rows divided by expected source rows
- `result_coverage_percent`: fixtures with result rows divided by all normalized fixtures
- `past_fixture_count`, `past_fixtures_with_results`, and `past_fixtures_without_results`
- `past_result_coverage_percent`: past fixtures with results divided by all past-dated fixtures
- `future_fixture_count` and `future_fixtures_without_results`

The freshness-audit change adds:
- `latest_completed_result_date` and `latest_result_age_days` per competition
- `past_fixtures_without_results` and `future_fixtures_without_results` per competition
- a 21-day result-age warning threshold (warning-only; no automatic imputation or source promotion)

A successful integrity audit is not evidence that the data is current. The source remains `parser_tested`, not `validated` or `active`, until repeated fresh collections and independent identity/coverage corroboration are established. A source that continues to publish stale results must not feed current prediction inputs.

## Current limitation

The eight configured 2026/27 domestic league files are the Premier League, Championship, Bundesliga, La Liga, Serie A, Ligue 1, Eredivisie, and Primeira Liga. The OpenFootball adapter does not provide official standings, match statistics, injuries, or other competitions. Derived standings/team-performance are limited to completed scores available in the fixture/result CSVs. Further match statistics and other competitions require separately reviewed, permitted sources.


## OpenLigaDB public API observations

Historical note (superseded 25 November 2026): the scheduled **Collect Football Data** workflow previously ran the OpenLigaDB no-key API adapter after OpenFootball. OpenLigaDB is now retired for new collection and its source switch is OFF. Historical provider observations and cache files remain preserved; do not request new OpenLigaDB records.

The OpenLigaDB output is deliberately separate from canonical `fixtures.csv` and `results.csv`. Its raw result payloads, provider-native team IDs and match IDs, result-type catalogue, source URL, retrieval time and hash are retained in `provider_match_observations.csv`. All rows are marked `result_verification_status=unverified`; they do not feed derived standings/team performance or predictions.

Historical note (superseded 25 November 2026): after the OpenLigaDB collection step, the scheduled and manual workflow previously ran `openfooty audit-openligadb`. This creates `openligadb_cross_source_audit.json` and `openligadb_cross_source_audit.csv` beside the provider observations, and both files are included in the same 90-day workflow artifact. The audit matches only the three configured OpenLigaDB competitions to OpenFootball by exact competition, calendar date and ordered home/away identity using explicit season-specific aliases. It compares only an unambiguous `After90Minutes` score when both sources have a final score. Unknown team identities and duplicate fixture keys are held rather than fuzzy-matched. Because the OpenFootball timezone is blank in the inspected artifact, exact kickoff instants are not compared. The report includes its UTC generation timestamp and a stable CSV header even when there are no matches. It is diagnostic only: `source_status=probe_only`, `prediction_ready=false`; it does not update canonical fixtures/results or alter provider observations.

Manual collection:

```bash
openfooty collect-openligadb
```

Force a refresh even when no group change markers have changed:

```bash
openfooty collect-openligadb --force
```

Provider terms require change-marker polling, caching, staggered requests, a descriptive User-Agent and exponential backoff. The provider asks for no more than one request every 30–60 seconds per league during live matches and only a few requests per day outside live matches. Keep the workflow cadence conservative. Public use must attribute OpenLigaDB; redistribution of a modified database is subject to ODbL 1.0 share-alike obligations.
