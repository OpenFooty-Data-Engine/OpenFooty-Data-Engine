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

Core datasets: competitions, seasons, teams, team aliases, fixtures, results, standings, match statistics, source observations, and collection runs. Optional player availability data is collected only where publicly supported and verified.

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

The first milestone establishes schemas, CSV persistence, validation, and the adapter contract. Website-specific adapters are added only after their pages, access rules, and data coverage are verified.
