# Cornerflick statistics ingestion

Cornerflick is an enabled, scheduled statistics source. The collector discovers
finished matches through each configured competition's public season CSV, then
retrieves the match's `data.json` and `stats.csv` files. It needs no API key.

## Collection

The daily GitHub Actions workflow is
`.github/workflows/collect-cornerflick-statistics.yml`. It runs at 21:41 UTC, before the daily canonical collection
and can also be started manually. The default competition set covers the
Premier League, La Liga, Serie A, Bundesliga, Ligue 1, Championship, Primeira
Liga, Eredivisie and Champions League. The workflow fetches a bounded 50 matches
per run by default; the limit and competition list can be overridden manually.

Raw responses, hashes, source-native IDs, last-updated timestamps, metric units
and periods, source URLs, retrieval timestamps and upstream provider lineage
are retained in an append-only run artifact and the
`cornerflick-statistics-archive` branch. The archive is separate from the
application repository's canonical tables.

## Data boundaries

- Team match statistics are collected from `stats.csv`.
- The complete per-match `data.json` is retained as raw evidence.
- Missing fields remain missing, never zero-filled.
- Each row retains Cornerflick's attribution: **Data by Cornerflick — cornerflick.com**.
- Upstream provider lineage is preserved. A Cornerflick row that identifies
  API-Football or another upstream provider is not counted as independent
  corroboration of that provider.
- Cornerflick statistics are promoted only through the canonical ingestion
  step. Collection itself never writes canonical rows.
- Canonical promotion requires exactly one fixture match by competition,
  season, date and team pair, a reviewed alias or normalized team identity, and
  score agreement when a canonical result exists.
- Conflicting existing statistics are never overwritten. Missing values remain
  missing. Only full-time metrics are promoted.
- The ingestion step creates no fixtures, teams, results or predictions.

## Run locally

```bash
PYTHONPATH=src python -m openfooty.adapters.cornerflick \
  --output-dir data/feature_snapshots/cornerflick_statistics \
  --max-matches 50
```

The source switch is enabled in `config/source_controls.json`. Turn it off
through the existing Manual source switch workflow if collection should stop.

## Canonical ingestion

The collector writes `cornerflick_statistics.json` alongside the raw files.
`openfooty ingest-cornerflick-statistics` reads that export and promotes
full-time team statistics into canonical `match_statistics`:

```bash
openfooty ingest-cornerflick-statistics \
  --artifact data/feature_snapshots/cornerflick_statistics/cornerflick_statistics.json \
  --data-dir data/processed \
  --output data/processed
```

The daily `collect-football-data.yml` workflow downloads the newest successful
Cornerflick artifact and runs this step automatically. The ingestion report
records matched, unmatched, ambiguous, score-conflict and statistic-conflict
counts. A dry run is available with `--dry-run`.

Competition and season mapping lives in `config/cornerflick_competitions.json`.
Reviewed short-name aliases live in `config/cornerflick_team_aliases.json`.
