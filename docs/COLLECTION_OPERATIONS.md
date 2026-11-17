# Collection Operations

## Scheduled collection

GitHub Actions workflow: `.github/workflows/collect-football-data.yml`

- Runs daily at 06:15 UTC.
- Uses the configured OpenFootball 2026/27 candidate catalogue.
- Performs a shallow public Git clone; no sports API key or GitHub API token is required.
- Writes normalized CSV files under `data/processed/`.
- Derives provisional standings and team-performance snapshots from completed results.
- Uploads the normalized CSV files and `collection_audit.json` as a workflow artifact retained for 90 days.
- Runs an integrity audit for expected fixture counts, duplicate identifiers, fixture/team/result relationships, derived-stat consistency, required provenance, and timezone preservation. The collector exits unsuccessfully when audit errors are detected.
- Uses a concurrency group so scheduled and manually triggered runs do not overlap.
- CI also performs a live OpenFootball source smoke test after unit tests and lint pass; the smoke-test CSV files and audit report are uploaded as a 90-day artifact.

## On-demand collection

From a local checkout:

```bash
pip install -e .
openfooty collect-openfootball
```

To rebuild the derived tables from already stored fixtures and results without retrieving the source again:

```bash
openfooty derive-performance
```

Or trigger **Collect Football Data** manually from the repository's GitHub Actions tab. The manual workflow uses the same collection, derivation, and audit code path as the scheduled run.

## Output

The collector writes:
- `competitions.csv`
- `seasons.csv`
- `teams.csv`
- `fixtures.csv`
- `results.csv`
- `standings.csv` — calculated table from completed results
- `team_performance.csv` — overall/home/away records, goals, clean sheets, failed-to-score counts, and last-five/last-ten form

The `data/` directory is git-ignored. Use the workflow artifact for remote CSV access; do not commit frequently changing generated datasets into the source-code repository.

## Derived-table interpretation

The standings and performance files are calculated from completed, validated result rows. They are not copied from an official league table. The provisional ranking order is points, goal difference, goals scored, wins, then team name as a deterministic fallback. Competition-specific tie-break rules such as head-to-head are not inferred; `is_official=false` and `ranking_method` make this explicit.

Form strings are ordered oldest-to-newest within the selected last five or last ten completed matches. Missing or invalid scores are never imputed. A team with fixtures but no completed results appears in `standings.csv` with zero played; it does not receive a `team_performance.csv` row until it has a completed result.

## Verified live collection

On 2026-11-17, the live-source CI smoke test retrieved all five configured 2026/27 files and produced:
- 8 competitions
- 8 seasons
- 156 teams
- 2,916 fixtures
- 441 completed results
- 0 integrity-audit errors
- 0 integrity-audit warnings

The source smoke test verifies retrieval and normalized dataset integrity. It does not establish a freshness trend or cross-provider identity corroboration; the source remains `parser_tested`, not `active`.

## Current limitation

The eight configured 2026/27 domestic league files are the Premier League, Championship, Bundesliga, La Liga, Serie A, Ligue 1, Eredivisie, and Primeira Liga. The OpenFootball adapter does not provide official standings, match statistics, injuries, or other competitions. Derived standings/team-performance are limited to completed scores available in the fixture/result CSVs. Further match statistics and other competitions require separately reviewed, permitted sources.
