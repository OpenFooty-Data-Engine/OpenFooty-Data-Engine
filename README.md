# OpenFooty Data Engine

An independent, no-API-key football data collection system. It gathers publicly accessible football information from permitted web pages, normalizes it, and stores auditable CSV datasets for downstream analysis and prediction.

## Project governance

- [Project Guidelines](PROJECT_GUIDELINES.md) — mission, target competitions, data requirements, source qualification, architecture, and completion rules.
- [Layer Progress Tracker](docs/PROGRESS_TRACKER.md) — evidence-based status for all 12 development layers and immediate priorities.

## Binding data scope

OpenFooty actively collects and uses only the current season and immediately preceding season. The current season supplies future/completed fixtures, results, standings and available statistics; the previous season supplies completed results and performance baselines. The model's last-10 form window remains latest five weighted 60% and preceding five weighted 40%. Older retained records are preserved for audit but are not expanded or included in active scope. See [the binding project scope](config/project_scope.json) and [Project Guidelines](PROJECT_GUIDELINES.md).

## Operating principles

- No paid or key-based sports APIs; permitted public website and documented no-key API adapters.
- Both scheduled background collection and user-triggered on-demand collection.
- Broad top-competition coverage, enabled only when a source is validated.
- Preserve source URL, retrieval time, source name, parser version, and source record identity.
- Missing values remain empty; never silently impute.
- Respect robots.txt, terms, access rules, rate limits, and attribution. No login-wall bypass, CAPTCHA circumvention, anti-bot evasion, or access-control circumvention.
- CSV as the portable data layer: stable schemas, UTF-8, ISO-8601 timestamps, atomic writes, deduplication, and validation.

## Architecture

Public football websites and documented no-key APIs → source adapters → source-specific fetch policy/rate limiter/cache/raw evidence → parsers → validation/entity resolution → CSV repository.

Core datasets: competitions, seasons, teams, team aliases, fixtures, results, standings, team performance, match statistics, source observations, and collection runs. Standings and team performance are currently derived from completed, validated results; they are provisional calculations, not official league tables. Optional player availability data is collected only where publicly supported and verified.

The collector is separate from the existing prediction application. It produces clean, traceable datasets; prediction-app integration is a later read-only consumer layer.

## Collection modes

1. Scheduled: frequent fixture refreshes and slower-changing historical/competition data on configurable schedules.
2. On demand: refresh a selected competition, team, match, or date range.

Schedules are conservative and configurable. A scheduler never overrides a source adapter's stricter rate limit.

## Development

Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python -m openfooty --help
pytest
```

## First source: OpenFootball

The catalogue registers eight 2026/27 domestic competitions from the CC0/public-domain OpenFootball project: Premier League, Championship, Bundesliga, La Liga, Serie A, Ligue 1, Eredivisie, and Primeira Liga. Files are retrieved from public Git repositories without a sports API key or GitHub API token. All eight JSON files have passed live retrieval, parser, and integrity checks. The source remains `parser_tested`, not `active`, until repeated freshness monitoring and independent identity/coverage corroboration are completed.

List the configured competitions:

```bash
openfooty catalogue
```

Collect the configured season into source-specific quarantine:

```bash
openfooty collect-openfootball
```

By default, the Git cache is stored under `data/cache/sources`; exact source bytes and normalized observation envelopes are retained under `data/quarantine/openfootball`. This command does not write canonical CSV datasets or derive standings/performance.

Canonical promotion is a separate command:

```bash
openfooty promote-staged-openfootball
```

It verifies retained raw-payload hashes, explicit source identity, batch-level canonical-ingestion permission and natural-key conflicts before writing. OpenFootball currently has collection permission only, so promotion is expected to fail closed with zero canonical writes. No source permission is implied by technical collection. See [OpenFootball staging and promotion](docs/OPENFOOTBALL_STAGING_AND_PROMOTION.md) and [Collection Operations](docs/COLLECTION_OPERATIONS.md).

The CSV repository continues to support canonical datasets and derived calculations, but those are no longer written directly by the OpenFootball collector.

## Additional OpenFootball regional repositories (candidate quarantine)

The same OpenFootball project family publishes Football.TXT datasets in the CC0-dedicated `openfootball/europe` and `openfootball/world` repositories. A separate multi-repository Git retriever and conservative Football.TXT Level 1 parser are available for candidate qualification. The 2026/27 candidate catalogue contains Ligue 1, Eredivisie, Primeira Liga, Scottish Premiership and Türkiye Süper Lig. The first three duplicate competitions already present in the JSON catalogue; only Scotland and Türkiye add unique target coverage.

These repositories are **not independent sources** from `openfootball/football.json`. Candidate data is written to `data/candidates/openfootball_text`, separate from canonical `data/processed` datasets. It is not activated, independently verified, or prediction-ready. The five-file live probe parsed 1,422/1,422 declared fixtures and 248 results. Full Git history shows file updates on 2026-09-21 (France/Netherlands/Portugal), 2026-10-01 (Scotland) and 2026-10-06 (Türkiye); latest results are 2026-09-20 for the first four and 2026-09-07 for Türkiye. All five fail the 14-day freshness screen.

Run the candidate collector:

```bash
openfooty collect-openfootball-text
```

The run report preserves repository commit, file URL, retrieval time, parser version and fixture/result counts. The parser leaves missing scores empty and kickoff timezones unspecified. It does not provide the match statistics required by Layer 7. See [Football.TXT qualification](docs/OPENFOOTBALL_TEXT_QUALIFICATION.md).

## Second source: OpenLigaDB (quarantined API observations)

The project owner has explicitly expanded the scope to include permitted no-key public APIs. OpenLigaDB is the first API adapter. The original observation adapter remains limited to its seven configured candidate shortcuts. A separate read-only qualification probe now discovers eight available target shortcuts: Premier League, La Liga, Bundesliga, 2. Bundesliga, Champions League, Europa League, Conference League and World Cup 2026. The five new unique target candidates require independent reconciliation before any adapter expansion. The adapter polls documented group change markers and stores provider-native match payloads in `provider_match_observations.csv`, separately from canonical `fixtures.csv` and `results.csv`.

OpenLigaDB is community-entered and does not guarantee accuracy, completeness or timeliness. Every result remains marked `unverified`; no OpenLigaDB observation is promoted into canonical fixtures/results, derived standings, or predictions. Attribution is recorded, and any redistribution of a modified database must comply with ODbL 1.0 share-alike requirements. Team logos and crests are not covered by that licence.

The latest probe uses the provider's `resultTypeKind` mapping (HalfTime, After90Minutes, Unknown, AfterExtraTime, AfterPenalties) and records duplicate/conflicting score rows. It found a conflicting Europa League full-time record and unresolved World Cup `Unknown` results; all observations remain probe-only. The combined source matrix currently identifies 15/20 target competitions, not 15 prediction-ready competitions. See [combined target-source coverage](docs/TARGET_SOURCE_COVERAGE_MATRIX_2026-11-18.md) and [OpenLigaDB qualification](docs/OPENLIGADB_QUALIFICATION.md).

Run manually:

```bash
openfooty collect-openligadb
```

Use `--force` to refresh every available candidate league. The change-marker state is stored in `data/cache/openligadb_state.json`; retain this cache between scheduled runs so unchanged season payloads are not repeatedly downloaded. See [OpenLigaDB qualification](docs/OPENLIGADB_QUALIFICATION.md) and [Collection Operations](docs/COLLECTION_OPERATIONS.md).
