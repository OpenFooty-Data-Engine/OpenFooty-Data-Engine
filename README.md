# OpenFooty Data Engine

An independent, no-API-key football data collection system. It gathers publicly accessible football information from permitted web pages, normalizes it, and stores auditable CSV datasets for downstream analysis and prediction.

## Operating principles

- No paid or key-based sports APIs; website adapters only.
- Both scheduled background collection and user-triggered on-demand collection.
- Broad top-competition coverage, enabled only when a source is validated.
- Preserve source URL, retrieval time, source name, parser version, and source record identity.
- Missing values remain empty; never silently impute.
- Respect robots.txt, terms, access rules, rate limits, and attribution. No login-wall bypass, CAPTCHA circumvention, anti-bot evasion, or access-control circumvention.
- CSV as the portable data layer: stable schemas, UTF-8, ISO-8601 timestamps, atomic writes, deduplication, and validation.

## Architecture

Public football websites → source adapters → fetch policy/rate limiter/raw evidence → parsers → validation/entity resolution → CSV repository.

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

The initial milestone now provides schemas, CSV persistence, validation, live retrieval, and the first adapter. The collector also derives provisional standings and team-performance CSVs from completed results, preserving source provenance and documenting its ranking method. Additional website-specific adapters are added only after their access rules and data coverage are verified.
