# OpenFooty Data Engine

An independent, no-API-key football data collection system. It gathers publicly accessible football information from permitted web pages, normalizes it, and stores auditable CSV datasets for downstream analysis and prediction.

## Project governance

- [Project Guidelines](PROJECT_GUIDELINES.md) — mission, target competitions, data requirements, source qualification, architecture, and completion rules.
- [Layer Progress Tracker](docs/PROGRESS_TRACKER.md) — evidence-based status for all 12 development layers and immediate priorities.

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

The catalogue registers eight 2026/27 domestic competitions from the CC0/public-domain OpenFootball project: Premier League, Championship, Bundesliga, La Liga, Serie A, Ligue 1, Eredivisie, and Primeira Liga. Files are retrieved with a shallow public Git clone (Git must be installed); no sports API key or GitHub API token is required. All eight files have passed live retrieval, parser, and integrity checks. The source remains `parser_tested`, not `active`, until repeated freshness monitoring and independent identity/coverage corroboration are completed.

List the configured competitions:

```bash
openfooty catalogue
```

Collect the configured season into CSV files:

```bash
openfooty collect-openfootball
```

By default, the Git cache is stored under `data/cache/sources` and normalized CSV files under `data/processed`. These paths can be changed with `--cache-dir` and `--data-dir`.

A daily GitHub Actions workflow and manual trigger are provided in `Collect Football Data`; resulting CSV files are uploaded as 90-day artifacts. See [Collection Operations](docs/COLLECTION_OPERATIONS.md).

The initial milestone now provides schemas, CSV persistence, validation, live retrieval, and the first adapter. The collector also derives provisional standings and team-performance CSVs from completed results, preserving source provenance and documenting its ranking method. Additional website and API adapters are added only after their access rules, licence, polling requirements and data coverage are verified.

## Additional OpenFootball regional repositories (candidate quarantine)

The same OpenFootball project family publishes Football.TXT datasets in the CC0-dedicated `openfootball/europe` and `openfootball/world` repositories. A separate multi-repository Git retriever and conservative Football.TXT Level 1 parser are available for candidate qualification. The first 2026/27 catalogue contains Ligue 1, Eredivisie, Primeira Liga and Scottish Premiership.

These repositories are **not independent sources** from `openfootball/football.json`. Candidate data is written to `data/candidates/openfootball_text`, separate from canonical `data/processed` datasets. It is not activated, independently verified, or prediction-ready. The first live probe parsed all 1,116 declared fixtures, but all four files failed the 14-day freshness screen (last file updates: 2026-09-21 or 2026-10-01); their 212 parsed results are incomplete for current use.

Run the candidate collector:

```bash
openfooty collect-openfootball-text
```

The run report preserves repository commit, file URL, retrieval time, parser version and fixture/result counts. The parser leaves missing scores empty and kickoff timezones unspecified. It does not provide the match statistics required by Layer 7. See [Football.TXT qualification](docs/OPENFOOTBALL_TEXT_QUALIFICATION.md).

## Second source: OpenLigaDB (quarantined API observations)

The project owner has explicitly expanded the scope to include permitted no-key public APIs. OpenLigaDB is the first API adapter. It currently returns 2026-season Premier League, La Liga and Bundesliga catalogue entries among the seven configured candidate shortcuts. The adapter polls documented group change markers and stores provider-native match payloads in `provider_match_observations.csv`, separately from canonical `fixtures.csv` and `results.csv`.

OpenLigaDB is community-entered and does not guarantee accuracy, completeness or timeliness. Every result remains marked `unverified`; no OpenLigaDB observation is promoted into canonical fixtures/results, derived standings, or predictions. Attribution is recorded, and any redistribution of a modified database must comply with ODbL 1.0 share-alike requirements. Team logos and crests are not covered by that licence.

Run manually:

```bash
openfooty collect-openligadb
```

Use `--force` to refresh every available candidate league. The change-marker state is stored in `data/cache/openligadb_state.json`; retain this cache between scheduled runs so unchanged season payloads are not repeatedly downloaded. See [OpenLigaDB qualification](docs/OPENLIGADB_QUALIFICATION.md) and [Collection Operations](docs/COLLECTION_OPERATIONS.md).
