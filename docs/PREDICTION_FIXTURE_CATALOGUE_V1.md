# Stored fixture catalogue v1

## Purpose

The prediction app needs to search and select a fixture already present in OpenFooty's stored snapshot before it requests the fixture-specific data envelope. This workflow provides a bounded, read-only catalogue view over the latest successful canonical CSV artifact.

## Request

Dispatch `.github/workflows/prediction-fixture-catalogue.yml` with `request_id` and `request_json`. The JSON object contains exactly:

- `request_id`: 8–80 safe correlation characters.
- `search_term`: optional team-name substring, maximum 100 characters.
- `competition_id`: optional exact canonical competition ID.
- `season_id`: optional exact current-season ID.
- `window_days`: integer 1–14, using the source-calendar date window from today through today + N days.

Only the configured current season is returned. Previous-season rows are excluded from fixture selection.

## Snapshot retrieval

The workflow locates the latest successful main-branch `Collect Football Data` run, requires its run timestamp to be no older than 36 hours, and downloads its exact `openfooty-csv-<run_id>` artifact. It never dispatches the collector or makes football-provider requests. A missing, expired or stale artifact produces a structured `ERROR` response.

## Candidate semantics

Each returned row includes canonical fixture/team IDs, team names, source-calendar date, source clock/timezone values, derived UTC kickoff only when an explicit valid IANA timezone is available, source status value and provenance.

The source-calendar date is not represented as UTC. A future date is not proof that a fixture is currently scheduled. Because the canonical fixture CSV does not provide an independently verified lifecycle field, `lifecycle_status` is always `unknown` and `prediction_ready` is always `false`. Missing timezone or invalid clocks are explicitly listed; no timezone is guessed.

This first catalogue is therefore a search/selection aid, not an authorization to predict. The fixture-specific response workflow and the app's strict component-readiness gate remain separate.

## Limits and safety

- Maximum date horizon: 14 days.
- No fixture-count target or row-count cap. Every matching row in the selected snapshot/window is returned; fixture counts are descriptive, not acceptance thresholds.
- Exact current-season scope only.
- No fuzzy identity matching, canonical writes, provider requests, prediction calculation or model-weight changes.
- Raw source provenance is preserved; normalized row hashes are not relabelled as raw payload hashes.
- Open-matchday remains HELD/OFF and is not accessed.
