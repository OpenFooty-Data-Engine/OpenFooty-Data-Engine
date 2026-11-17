# Collection Operations

## Scheduled collection

GitHub Actions workflow: `.github/workflows/collect-football-data.yml`

- Runs daily at 06:15 UTC.
- Uses the configured OpenFootball 2026/27 candidate catalogue.
- Performs a shallow public Git clone; no sports API key or GitHub API token is required.
- Writes normalized CSV files under `data/processed/`.
- Uploads the normalized CSV files and `collection_audit.json` as a workflow artifact retained for 90 days.
- Runs an integrity audit for expected fixture counts, duplicate identifiers, fixture/team/result relationships, required provenance, and timezone preservation. The collector exits unsuccessfully when audit errors are detected.
- Uses a concurrency group so scheduled and manually triggered runs do not overlap.
- CI also performs a live OpenFootball source smoke test after unit tests and lint pass; the smoke-test CSV files and audit report are uploaded as a 90-day artifact.

## On-demand collection

From a local checkout:

```bash
pip install -e .
openfooty collect-openfootball
```

Or trigger **Collect Football Data** manually from the repository's GitHub Actions tab. The manual workflow uses the same code path and CSV output as the scheduled run.

## Output

The current first-source run writes:
- `competitions.csv`
- `seasons.csv`
- `teams.csv`
- `fixtures.csv`
- `results.csv`

The `data/` directory is git-ignored. Use the workflow artifact for remote CSV access; do not commit frequently changing generated datasets into the source-code repository.

## Verified live collection

On 2026-11-17, the live-source CI smoke test retrieved all five configured 2026/27 files and produced:
- 5 competitions
- 5 seasons
- 96 teams
- 1,752 fixtures
- 233 completed results
- 0 integrity-audit errors
- 0 integrity-audit warnings

The source smoke test verifies retrieval and normalized dataset integrity. It does not establish a freshness trend or cross-provider identity corroboration; the source remains `parser_tested`, not `active`.

## Current limitation

Only the five configured 2026/27 top domestic league files are registered. Standings, match statistics, injuries, and other competitions are not populated by this first adapter. The next data milestone is to derive transparent team-performance and standings datasets from verified completed results, while preserving the underlying source provenance.
