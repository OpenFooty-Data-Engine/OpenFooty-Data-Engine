# Layer 4 — OpenLigaDB fixture snapshot change detection

## Purpose

The OpenLigaDB quarantine collector previously produced independent full-season snapshots but did not compare consecutive runs. This offline comparator detects source-observation changes without treating missing records as cancellations or kickoff edits as confirmed reschedules.

## Snapshot comparison

The comparator uses the provider-native `source_event_id` (OpenLigaDB `matchID`) as the event key. It validates the source, season, unique event IDs, team IDs, timezone-aware UTC kickoffs, retrieval timestamps and raw payload hashes.

It reports:
- `new_in_latest_snapshot`: event appears only in the current snapshot; this does not prove it was newly scheduled.
- `missing_from_latest_snapshot`: event appears only in the previous snapshot; absence does not prove postponement or cancellation.
- `fixture_identity_changed`: competition, season or ordered team IDs changed.
- `kickoff_changed`: exact UTC kickoff changed; human review is required and no automatic reschedule is inferred.
- `matchday_changed`: provider matchday metadata changed.
- `match_finished_flag_changed`: provider's boolean changed; this does not infer postponed/live/cancelled.
- `source_record_updated`: provider last-update timestamp changed.

Raw endpoint SHA-256 changes are reported separately from event-level changes. A formatting-only payload change is not automatically treated as a fixture change. The report never writes canonical fixtures, changes provider observations, authorizes training or authorizes prediction use.

The first run has no baseline and reports `baseline_available=false` with null change counters, not zero changes.

## Scheduled workflow

The quarantine collector now runs once daily at 04:37 UTC (07:37 EAT), rather than hourly. It restores the previous normalized snapshot from a GitHub Actions cache, collects the current source snapshot using the existing five endpoints, compares the two offline, then saves the current snapshot under a run-attempt-specific cache key. The artifact contains both `fixtures.json` and `fixture_change_report.json` plus the five raw endpoint payloads.

No additional provider requests are made by the diff step. The daily schedule is more conservative than the former hourly full-season collection and is aligned with the provider's published guidance to avoid frequent full-data requests outside live periods.

## Safety

- Collection remains `QUARANTINE_ONLY`.
- No canonical ingestion, training, prediction or redistribution is authorized.
- A missing event is not labelled cancelled.
- A changed kickoff is not automatically labelled rescheduled.
- A future kickoff candidate is not a confirmed scheduled fixture.
- Source-native IDs, raw endpoint hashes and both snapshots' retrieval timestamps remain inspectable.
