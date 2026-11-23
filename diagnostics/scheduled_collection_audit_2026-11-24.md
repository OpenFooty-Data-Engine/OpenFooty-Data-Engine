# Scheduled collection audit — 24 November 2026

**Result:** all five daily scheduled workflows completed successfully. This is a collection-success result, **not** a data-readiness or production-use approval.

## Schedule delivery

The intended schedule is 01:40 East Africa Time (22:40 UTC on 23 November). GitHub delivered the runs between **02:25:59 and 02:31:31 EAT**, approximately **46–52 minutes late**.

| Workflow | Run | Result | Artifact |
|---|---:|---|---|
| Saudi Pro League / Sportsevents24 | [45288760322](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45288760322) | Success | 9 fixtures |
| OpenLigaDB quarantine | [45288984305](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45288984305) | Success | 1,276 fixtures |
| ESPN quarantine | [45289134814](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45289134814) | Success | 27 fixtures |
| SPL fantasy mirror quarantine | [45289160486](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45289160486) | Success | 306 fixtures |
| Combined football collection | [45289548764](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45289548764) | Success | OpenFootball and coverage evidence |

All five artifacts were present, unexpired, downloaded and SHA-256 hashed. Exact artifact IDs, sizes and hashes are in the companion JSON report.

## What was collected and what it means

### OpenFootball — broad fixture coverage, weak kickoff precision

- 2,916 rows across eight competitions; 2,916 unique fixture IDs and zero duplicate natural keys.
- 1,959 rows have dates after 23 November.
- **1,462 of those future rows have no kickoff time.**
- The source rows do not identify a timezone. Time values must not be treated as UTC without independent verification.
- This is the first snapshot; no previous baseline exists for change detection.

### OpenLigaDB — useful volume, lifecycle uncertainty

- 1,276 rows across six competitions; 1,276 unique IDs, zero duplicate IDs and zero duplicate natural keys.
- 810 future-kickoff candidates; 852 rows have unknown lifecycle status and 424 are completed.
- The 32-row Champions League response contains no future candidates, so UCL upcoming-fixture coverage remains incomplete.
- `matchIsFinished=false` does not distinguish scheduled, postponed, cancelled or live fixtures.
- No previous snapshot baseline was available.

### ESPN — clean small sample

- 27 rows across the Premier League (11), Ligue 1 (9) and Primeira Liga (7), from 21 requests.
- 26 scheduled and one completed; all have kickoff timestamps.
- No duplicate event IDs or duplicate natural keys.
- This is fixture-only evidence over a seven-day window, not a complete model-feature dataset.

### SPL fantasy mirror — broad schedule with unresolved times/status

- 306 rows; 201 future-date candidates, 104 finished and 202 unknown-status rows.
- No duplicate fixture IDs/natural keys and no missing kickoff fields.
- 99 future rows use 23:00 UTC and 18 use 00:00 UTC. These concentrated times look placeholder-like and require independent reconciliation.
- The manifest was last run about 2.87 days before this retrieval; event-status data was unavailable.

### Sportsevents24 — nine Saudi fixtures, stale source update timestamp

- Nine fixtures collected in one request; zero duplicate IDs/natural keys and no missing kickoff timestamps.
- All use Asia/Riyadh with high timezone confidence, but lifecycle status remains unknown.
- The provider's `updated_at` timestamp is about 13.89 days older than retrieval. Reconcile the nine fixtures against the latest official calendar before relying on them.

## Combined diagnostics limitation

The combined run reports three successful steps, but only one of five expected evidence files was available. Provider request counts and record counts were null. Its current-season matrix shows 22 competitions, 352 dataset cells, 94 present-but-unverified cells, 258 missing cells, zero verified cells and zero normalized rows.

The combined run also used commit `7f6828d1ca1ebcf200b4bb3f23960f0461140c3c`, before PR #573 merged. Its embedded source-control table still contains the superseded operation allowlists; it is historical run metadata, not the current policy.

## Decision

**Collection succeeded; model readiness did not.** Keep these datasets quarantined or in source-observation storage. No canonical production ingestion, training, prediction or redistribution occurred, and no model-readiness flags were enabled.

## Next checks

1. Reconcile OpenLigaDB UCL coverage and lifecycle semantics.
2. Verify SPL placeholder-like kickoff times and obtain a current status signal.
3. Reconcile Sportsevents24's nine fixtures against the latest official Saudi Pro League calendar.
4. Improve the combined collector's request/row counters and missing evidence outputs.
5. Review possible duplicate OpenLigaDB retrieval between the combined collector and its dedicated quarantine workflow.
