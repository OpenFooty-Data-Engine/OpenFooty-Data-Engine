# Collection Operations

## Scheduled collection

GitHub Actions workflow: `.github/workflows/collect-football-data.yml`

- Runs daily at 06:15 UTC.
- Uses the configured OpenFootball 2026/27 candidate catalogue.
- Performs a shallow public Git clone; no sports API key or GitHub API token is required.
- Writes normalized CSV files under `data/processed/`.
- Uploads the normalized CSV files and `collection_audit.json` as a workflow artifact retained for 90 days.
- Runs an integrity audit for expected fixture counts, duplicate identifiers, fixture/team/result relationships, required provenance, and timezone preservation. The collector exits unsuccessfully when audit errors are found.
- Uses a concurrency group so scheduled and manually triggered runs do not overlap.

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

## Current limitation

Only the five configured 2026/27 top domestic league files are registered. Standings, match statistics, injuries, and other competitions are not populated by this first adapter. Source retrieval and freshness must be validated in an actual workflow run before the source can be promoted to active.
