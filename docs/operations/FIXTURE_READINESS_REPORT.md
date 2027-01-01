# Fixture Readiness Report

Read-only operational tool that classifies every upcoming fixture (default next
seven days) into `READY`, `READY_WITH_APPROVED_LIMITATIONS`, or `BLOCKED`,
with a per-fixture reason.

## Why

Before a prediction stage is requested or a fixture enters production
processing, operators need to see which fixtures have the inputs the frozen V1
model requires: exact kickoff, accepted recent result history (10 per team),
recent statistics, tactical profiles, player availability, and no unresolved
statistics conflicts.

## Run

```sh
python scripts/operational/fixture_readiness_report.py \
    --database-url "$OPENFOOTY_CANONICAL_DATABASE_URL" \
    --days 7 --output-dir reports
```

Only reads the database. Writes `fixture_readiness_report.json` and
`fixture_readiness_report.csv` into `--output-dir`.

## Output

`classification` counts per status; `blocked_fixture_ids`; per-fixture:
competition, season, teams, kickoff, status, `blocked_reason`,
`approved_limitations`, engine `core_input_status`, and last-10 counts.

`global_caveats` lists environmental facts that apply to every fixture (for
example when no `openfooty` strength-of-schedule relation is materialized, the
frozen V1 15% slice relies on derived data).

## Classification rules

* `BLOCKED`: missing exact kickoff, non-scheduled status, fewer than 10 recent
  accepted results for either team, missing tactical profile for a team, or
  unresolved team-statistics conflicts on the fixture.
* `READY_WITH_APPROVED_LIMITATIONS`: all blocking inputs present but player
  availability is absent for a side (approved neutral 5% treatment) and/or the
  strength-of-schedule store is not materialized.
* `READY`: everything required by the frozen V1 inputs is present.

The classification function `classify()` is pure and unit-tested in
`tests/test_fixture_readiness_classifier.py`. Data source is the engine's live
`v_prediction_data_readiness_diagnostics` view plus accepted-result,
availability-event, and conflict feeds.