> **Superseded 24 November 2026:** This activation record is historical. Under the revised rights guideline, public accessibility and a compilation's non-commercial notice do not authorize collection or retention of every upstream row. The open-matchday source switch is now OFF, status is TECHNICAL_TEST_ONLY, and quarantine/collection/canonical/model permissions are false. The 3. Liga work remains bounded technical qualification only; no production ingestion is enabled.

# Open-matchday quarantine activation — 23 November 2026

## Decision

The source is activated as QUARANTINE_ONLY for three allowlisted 2026/27 fixture CSVs only:

- Spanish Segunda División — ESPN is listed as upstream
- Italian Serie B — ESPN is listed as upstream
- French Ligue 2 — fixturedownload and ESPN are listed as upstream

The publisher permits informational non-commercial use with attribution. Its disclaimer expressly says that upstream provider terms continue to apply. Because row-level upstream lineage and provider-specific reuse rights are unresolved, this activation does not authorize production collection, canonical ingestion, redistribution, analytics, training or prediction.

## Runtime controls

- Source switch: enabled, independently switchable in config/source_controls.json
- Permitted operations: qualification and quarantine_collection
- Maximum collection frequency: two runs per ISO week, enforced by a persisted GitHub Actions cache budget
- Source endpoints: exactly the three raw GitHub fixture CSV URLs in src/openfooty/open_matchday_quarantine.py
- Direct requests to ESPN, fixturedownload, Football-Data.co.uk, OpenLigaDB or Soccerway: none
- Storage: raw CSVs and normalized observations in private GitHub Actions artifacts, 30-day retention
- No writes to canonical data stores

## Data semantics

The fixture CSV schema is gw,date,time,home,away. It contains no provider-native fixture ID, explicit match status or timezone identifier. The collector:

- leaves source_record_id null and marks it not_provided_by_source
- generates a stable fixture identity from competition, season and ordered teams, and labels it as generated
- hashes each normalized source row and the raw payload
- records all fixture statuses as unknown; a future date is only a date candidate, not a confirmed scheduled status
- leaves UTC kickoff null and does not infer a timezone
- preserves 00:00 as an unverified source value and does not treat it as a verified kickoff time
- preserves the publisher's fixed CET-1 warning; summer times may be one hour off local time

## Promotion requirements

Do not promote this source beyond quarantine until:

1. row-level upstream provider lineage is mapped;
2. provider terms are assessed for the exact collection, retention and downstream activities;
3. fixtures are reconciled against official competition schedules;
4. kickoff timezone and placeholder limitations are resolved; and
5. a second live snapshot demonstrates that the change detector reports added, removed and changed rows accurately.

The first live run is triggered by the merge (push event); subsequent scheduled runs are Monday and Thursday at 05:17 UTC. Its artifact and hashes must be inspected before claiming live collection is healthy.
