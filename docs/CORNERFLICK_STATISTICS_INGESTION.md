# Cornerflick statistics ingestion

Cornerflick is an enabled, scheduled statistics source. The collector discovers
finished matches through each configured competition's public season CSV, then
retrieves the match's `data.json` and `stats.csv` files. It needs no API key.

## Collection

The daily GitHub Actions workflow is
`.github/workflows/collect-cornerflick-statistics.yml`. It runs at 21:41 UTC, before the daily canonical collection
and can also be started manually. The default competition set covers the
Premier League, La Liga, Serie A, Bundesliga, Ligue 1, Championship, Primeira
Liga, Eredivisie and Champions League. The workflow fetches up to 250 new
matches per run by default; the limit and competition list can be overridden
manually. A limit of `0` fetches every pending match.

Before collection the workflow restores the newest archived `observations.jsonl`
and `state.json` from the `cornerflick-statistics-archive` branch. The collector
then skips any match URL already present, so repeated runs make progress through
the discovered season rather than re-fetching the same newest matches. Each run
also writes `state.json` and a metric-level `coverage` block. A run with no new
matches reports `COMPLETED_NO_NEW_MATCHES` instead of failing.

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
  --max-matches 250
```

Use `--max-matches 0` to fetch all pending matches, `--no-resume` to replace the
local observations, and `--state-file` to put the resume state elsewhere. The
report includes `matches_pending`, `matches_skipped_existing`, per-competition
`coverage.by_competition`, and expected-metric totals. Coverage is measured from
actual observation rows; it is not inferred from provider row counts.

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

## Live verification (19 December 2026)

Cornerflick collection run
[`50469399258`](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/50469399258)
completed with 9 season indexes, 1,427 matches discovered, 20 matches fetched,
220 statistic rows and 0 errors. All 20 fetched matches had 11 metrics:
possession, shots, shots on target, xG, corners, offsides, saves, passes,
fouls, yellow cards and red cards.

The daily canonical run
[`50469492602`](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/50469492602)
downloaded that artifact and ingested it automatically:

| Measure | Result |
|---|---:|
| Export observations | 20 |
| Matched canonical fixtures | 20 |
| Canonical statistic rows written | 440 |
| Unmatched | 0 |
| Ambiguous | 0 |
| Score conflicts | 0 |
| Statistic conflicts | 0 |

The resulting `match_statistics.csv` artifact contains 440 Cornerflick rows
across 20 fixtures and 11 metrics per fixture. Model readiness remains false
until competition coverage and shared-lineage double-count review are complete.
