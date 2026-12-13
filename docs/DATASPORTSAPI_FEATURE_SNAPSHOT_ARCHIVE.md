# DataSportsAPI feature snapshot archive

The scheduled DataSportsAPI standings/squad and fixture-statistics workflows retain their normal 90-day GitHub Actions artifacts and also append each run to the private `datasportsapi-feature-snapshot-archive` branch.

## Layout

- `standings-squad/YYYY-MM-DD/<run_id>/`: standings, squad/player snapshots, raw response bodies, report and SHA-256 manifest.
- `match-statistics/YYYY-MM-DD/<run_id>/`: fixture statistics, raw response bodies, report and SHA-256 manifest.

Each run uses its own date/run-ID path. The workflow refuses to overwrite an existing path. Both workflows share one concurrency group so archive commits cannot race. The archive branch is created as an orphan branch containing only the snapshot archive; it does not duplicate the production source tree and is not consumed by the prediction engine.

The first append-only archive commit will occur on the next successful scheduled/manual collection after this change merges. Previous 27 November artifacts remain available through their Actions artifact IDs until expiry; they are not backfilled by this workflow change.

The archive contains provider observations for private internal research only. It does not authorize public redistribution, source promotion, canonical ingestion, model training or prediction. Raw response hashes and request URLs remain in each report manifest.
