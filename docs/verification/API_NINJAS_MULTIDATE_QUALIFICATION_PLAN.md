# API Ninjas multi-date fixture qualification

**Status:** implementation ready; live run pending manual workflow dispatch  
**Purpose:** determine whether API Ninjas is a reliable future-fixture candidate across consecutive calendar dates without promoting it into canonical storage.

## Query design

- Query the same 21 OpenFooty target competition codes on one, two, or three consecutive dates.
- Maximum live request count: 63 (21 competitions × 3 dates).
- Use the provider's `date` parameter as a league-home-timezone calendar date. Do not treat it as UTC.
- Preserve provider `date`, `start_time`, `original_date`, and `updated_at` independently.
- The provider documentation describes `start_time` as UTC and `game_id` as a permanent identifier that does not change when a fixture is moved.
- Record status counts, provider fixture IDs, team IDs, date mismatches, malformed/non-UTC kickoff timestamps, and repeated fixture IDs across date queries.
- Stop immediately on HTTP 429; do not retry.

## What the run can establish

1. Whether the source returns scheduled fixture rows on more than one date.
2. The number of unique provider fixture IDs in the sampled window.
3. Whether returned rows contain stable provider IDs and both provider team IDs.
4. Whether kickoff timestamps parse as timezone-aware UTC values.
5. Whether query-date and provider-date values are consistent.
6. Whether the same provider fixture ID appears in multiple date queries (a useful moved-fixture or duplicate-observation signal).

## What the run cannot establish alone

- Daily 90-fixture coverage across all 20 target competitions.
- Independent corroboration or canonical team identity matches.
- Lifecycle change history. That requires repeated snapshots collected at different times and comparison of `status`, `date`, `original_date`, `start_time`, and `updated_at`.
- Production suitability or prediction readiness.

## Promotion gates

Keep `canonical_ingestion=false`, `production_provider_priority_changed=false`, and `prediction_use_enabled=false` until:
- multi-date observations are reconciled to canonical teams and fixtures;
- another independent provider corroborates a meaningful sample;
- timezone and reschedule cases are manually verified;
- repeated snapshots demonstrate lifecycle updates;
- daily coverage is measured against the 90-fixture target.

## Execution

Run the GitHub Actions workflow **API provider technical trial** manually. Select one to three dates; the default is three. The live step uses only `API_NINJAS_API_KEY`. The sanitized JSON report is uploaded as a workflow artifact and is not written to canonical tables.

## Provider documentation

API Ninjas' official football API reference: https://api-ninjas.com/api/football
