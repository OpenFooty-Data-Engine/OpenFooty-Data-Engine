# Current-season-only collection and source-switch coverage — 2026-11-20

## Binding season rule

The active collection season is **2026/27** (season start year 2026). The engine must not download, normalize, append, or promote match/statistical payloads from earlier seasons into active datasets. Historical catalogue metadata may be inspected only to establish whether a provider has a current-season offering; historical match, event, lineup, 360, result, and statistics payloads are out of scope.

If a provider has no 2026/27 dataset, record that gap. Do not substitute 2025/26 or an older season. Missing values stay missing. Stale, disputed, or rights-held current-season observations remain held.

The machine-readable policy is `config/season_scope.json`.

## Provider-by-provider scope

| Provider | Current-season target | Present evidence and decision |
|---|---|---|
| OpenFootball JSON | 2026-27 paths in `config/openfootball_competitions.toml` | Parser and collector exist. Freshness/completeness still need rechecking before downstream acceptance. |
| OpenFootball Football.TXT | 2026-27 paths in `config/openfootball_text_candidates.toml` | Separate quarantine dataset. Prior audit found some files stale against the 14-day gate; no automatic promotion. |
| OpenLigaDB | Provider season parameter 2026 | 2026 observations only; general collection is enabled. Fixture and result fields are also written into the shared source_observations dataset. Existing La Liga contamination, stale statuses and UEFA result conflicts remain visible as collected observations. |
| OpenMatchday | `fixtures_2627.csv` Premier League sample | Current-season sample only. Aggregated upstream lineage and rights remain unresolved; qualification is not ingestion permission. |
| 11footy | Release label 2026/27 | EPL archive has been structurally audited, but upstream lineage, signer identity and intended-use rights remain unresolved. No ingestion/training/prediction. |
| StatsBomb Open Data | 2026/27 only | The pinned catalogue contains 80 competition-season rows and **zero 2026/27 rows**. No historical match/event/lineup/360 payloads will be downloaded. |
| OpenFootAPI | Current-season feed not approved | Public demo remains qualification-only; no production ingestion. Do not use Developer-tier paid features. |
| openplay | Current-season offering not established | Last bounded probe returned HTTP 404 for both documentation URLs. No import. |
| WorldCup26 | 2026 tournament | Latest fixtures and standings probes returned HTTP 500. No import until source recovers and lineage/rights are qualified. |
| Football-Data.co.uk | 2026/27 only if explicitly identified | Local CSV structural audit only; no automated download. Written permission remains required for automation/model training. |

The StatsBomb catalogue check was performed against pinned commit `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`; a direct filter for 2026/2027 season labels returned zero rows. The catalogue is not itself a reason to download historical payloads.

## Switch contract

The global master switch now governs the previously separate OpenFootball collector as well as the eight candidate sources. OpenFootball has its own independent source switch in `config/source_controls.json`:

- `collection` controls the current-season OpenFootball JSON collector.
- `quarantine_collection` controls the separate Football.TXT candidate collector. OpenLigaDB uses the general `collection` operation.
- Turning OpenLigaDB OFF must not disable OpenFootball if OpenFootball is ON.
- Turning OpenFootball OFF must not disable OpenLigaDB if OpenLigaDB is ON.
- Global OFF blocks both, regardless of individual switches.
- The CLI checks the runtime switch before starting Git retrieval and emits a machine-readable skipped/blocked result with zero provider requests.
- The daily collection workflow checks the OpenFootball switch before its collection step and writes an explicit skip to the Actions summary.

The existing eight-candidate switch suite already covers global OFF/no transport, per-source OFF/no transport, ON/mock transport, operation allowlists and source isolation. This change adds OpenFootball runtime OFF/ON coverage and workflow gate checks. CI must pass before the switch expansion is considered verified.

## Acceptance boundary

This change enforces source gating for OpenFootball and records the season policy. It does **not** qualify held sources, refresh stale files, resolve identity conflicts, or make any provider prediction-ready. No live provider collection is part of this PR. The current-season data coverage report must count only 2026/27 observations and must separately report unavailable, stale, held, and verified coverage.


## Main-branch live current-season smoke — 2026-11-20

After PR #220 merged as 4096ff51281dda95a6dd864b29ccff3f64421f81, main workflow run [44742796446](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44742796446) completed the automated tests, Ruff and bounded source qualification jobs.

The OpenFootball JSON smoke collector fetched only the eight configured 2026-27 files:

| Dataset | Rows |
|---|---:|
| Competitions | 8 |
| Seasons | 8 |
| Teams | 156 |
| Fixtures | 2,916 |
| Completed results | 441 |
| Derived standings | 156 |
| Derived team-performance rows | 156 |

The audit reported passed: true, errors: 0, and 16 warnings. The run is evidence that the configured current-season files can be collected and parsed; it is not independent verification of every result or proof that every statistic category exists. The CSV and audit report are in artifact [openfooty-live-source-smoke-44742796446](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44742796446/artifacts/14632170894).

Other current-season qualification outcomes in the same run:

- StatsBomb: one catalogue request succeeded. The pinned catalogue still has zero 2026/27 entries; no historical match/event/lineup/360 payloads were downloaded.
- OpenMatchday: two bounded requests succeeded, including the current-season fixtures_2627.csv sample. It remains qualification-only because upstream lineage/rights are unresolved; no rows were promoted.
- openplay: two requests; QUALIFICATION_INCOMPLETE (the last observed URLs returned HTTP 404); no data promoted.
- WorldCup26: two requests; QUALIFICATION_INCOMPLETE (the latest endpoint recheck returned HTTP 500); no data promoted.
- Football.TXT: its live smoke job was skipped in this run; the previous freshness holds remain.

Important statistics limitation: the 156 team-performance rows are derived from current-season scores/results. This smoke run did not produce verified possession, shots, shots on target, corners, fouls, cards, xG, player statistics, lineups, injuries or suspensions. Those fields must remain missing until a permitted current-season source and adapter are qualified. OpenLigaDB is enabled for general collection and its provider-native observations are also flattened into the shared ledger; this adapter still does not map those observations into canonical fixtures/results.


## Shared observation integration — PR #227 (2026-11-20)

OpenFootball JSON now writes source-provided competition, season, team, fixture and result fields into the shared `source_observations.csv` ledger. This is alongside the existing OpenLigaDB fixture/result observation flattening. Observations retain source ID, URL, retrieval time and parser version; deterministic IDs are upserted to avoid duplicate observations on repeated collection. Derived standings and team-performance values are not represented as provider observations.

PR #227 merged as `1332e015c5f2ff8d06accf4cb4f5527134117bb7`; PR check run [44766567719](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44766567719) passed tests and Ruff. The PR workflow skipped live collection jobs. No new live collection totals are established by this integration.


## Current-season coverage report — PR #229 (2026-11-20)

The new `openfooty coverage-report` command builds `current_season_coverage.json` from the local 2026/27 collection snapshot. It reports competition × dataset counts and provider × competition × dataset inventories, including current retrieval timestamps and explicit verification state where available. It reads normalized fixtures/results/derived datasets, shared source observations and the OpenLigaDB provider-native compatibility export. Where a source record appears in both normalized/shared representations, the report counts one source/entity rather than double-counting the storage views.

Statuses are deliberately conservative: `MISSING` means no matching row is present in this local snapshot; `STALE` reflects the report's retrieval-age threshold; `HELD` requires an explicit held/conflict/failed status; `VERIFIED` requires an explicit verified field; `PRESENT_UNVERIFIED` means data exists without explicit verification; `FRESHNESS_UNKNOWN` means timestamps are unavailable. Absence does not prove that a provider offers or should offer a category.

The scheduled/manual collection workflow now runs the report command and includes the JSON file in the existing `data/processed/*` artifact. PR #229 merged as `9b8c5d2191136019b7a14123481061fe2c893bf5`; test/Ruff run [44769758449](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44769758449) passed. The PR workflow skipped live-source jobs; the first actual report output awaits a main-branch collection run.


## Coverage JSON validation and current live snapshot — PR #231 (2026-11-20)

The first report artifact exposed a CLI serialization defect: the output ended in a literal backslash-n, so it was not valid JSON even though report generation succeeded. PR #231 corrected the newline and added a CLI regression test that parses the output with `json.loads`. Main-branch run [44770645420](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44770645420) uploaded a valid JSON report as artifact [14648325024](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44770645420/artifacts/14648325024).

## OpenLigaDB supplemental current-season datasets — PR #232 (2026-11-20)

OpenLigaDB's documented API includes endpoints for season teams, league tables, group tables, goal-getters and available groups, in addition to match data and global result types. PR #232 implements collection of these endpoints when the existing matchday change marker indicates an update. It also preserves per-match goal events and the full raw match payload. Every supplemental record is flattened into the shared observation ledger with source URL, timestamp, parser version, source-native identity and deterministic observation ID. Endpoint failures and unexpected response shapes are recorded separately; they do not discard other successful supplemental datasets from the same competition.

The current-season coverage matrix now includes teams, match details, goals, goal-getters, matchdays, result types and group standings. The normalized team count is derived from teams actually participating in current-season fixtures; no cross-provider team identity matching is inferred.

PR #232 merged as `07b90e8cd7b24ec3530308de29d32a7db97c8c77`; PR tests and Ruff passed. Main-branch run [44771359020](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44771359020) passed and generated valid report artifact [14648185931](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44771359020/artifacts/14648185931).

The latest inspected snapshot is from the OpenFootball live-smoke job only. It covers 8 competitions and 128 matrix cells: 40 present, 88 missing, 0 verified, 0 held and 0 stale. Row counts: 2,916 fixtures, 441 results, 156 teams, 156 derived standings and 156 derived team-performance rows, plus 27,427 current-season shared observations. The 40 present cells are unverified. No match statistics were collected; team-performance is derived from scores/results. OpenLigaDB's newly implemented supplemental endpoints have not yet been exercised by a live full collection after PR #232, so their coverage remains unconfirmed until the scheduled daily collection artifact is inspected.

## Next data-source qualification focus

Prioritize current-season sources that can actually add shots, possession, passing, cards, xG, lineups and player statistics. SportScore publicly documents no-key endpoints for fixtures, standings, top scorers, player data and match detail, but requires visible attribution; its documented endpoint list does not establish full possession/shots coverage. TheSportsDB documents event statistics and lineups but free endpoint results are capped, so completeness must be tested before use. ESPN's public site API is undocumented and may block automated clients; it is a candidate for bounded access qualification only, not a production dependency. These sources are candidates, not approved or collected feeds.


## Live collection and candidate qualification refresh — 2026-11-20

Main run [44780602638](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44780602638) passed tests, Ruff, OpenFootball collection/coverage generation and the executed candidate qualification jobs.

OpenFootball current-season snapshot: 8 competitions, 2,916 fixtures, 441 results, 156 teams, 156 standings and 156 derived team-performance rows. The latest completed result date remained 2026-09-20 (61 days old at retrieval) for every competition; 447 past-dated fixtures had no results. The 128-cell coverage matrix contained 40 present cells and 88 missing cells; zero cells were verified. The 27,427 shared observations in the smoke artifact were all OpenFootball-family observations; OpenLigaDB was not run in this smoke job.

Candidate probes: StatsBomb catalogue HTTP 200 with 80 competition-season rows and no 2026/27 entries; Open-matchday index and EPL sample HTTP 200 with 280 current-season fixtures but unresolved aggregator lineage/rights; openplay two HTTP 404 responses; WorldCup26 fixtures and standings two HTTP 500 responses. Football.TXT smoke was skipped.

OpenLigaDB's scheduled run [44762481174](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44762481174) predates the supplemental adapter expansion and migration fix. PR #235 ensures the next run performs the missing supplemental backfill even when cached matchday markers are unchanged. Live verification remains pending.
