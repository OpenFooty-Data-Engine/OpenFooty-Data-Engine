# Scheduled collection audit — 24 November 2026

**Result:** all five daily scheduled workflows completed successfully. Under the current project rule, publicly accessible sources are available for private collection, analysis, training and prediction regardless of HELD/REJECTED labels. Collection success does not make every individual row accurate or complete; missing and ambiguous fields remain unknown.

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
- Its nine fixtures for 26–28 November match all nine Sportsevents24 ordered pairings and UTC kickoffs after normalizing three team-name aliases.

### Sportsevents24 — nine Saudi fixtures, stale source update timestamp

- Nine fixtures collected in one request; zero duplicate IDs/natural keys and no missing kickoff timestamps.
- All use Asia/Riyadh with high timezone confidence, but lifecycle status remains unknown.
- The provider's `updated_at` timestamp is about 13.89 days older than retrieval. The nine pairings and UTC kickoffs agree with the SPL fantasy mirror, but official-calendar reconciliation should still be refreshed.

## Combined diagnostics limitation

The combined run reports three successful steps, but only one of five expected evidence files was available. Provider request counts and record counts were null. Its current-season matrix shows 22 competitions, 352 dataset cells, 94 present-but-unverified cells, 258 missing cells, zero verified cells and zero normalized rows.

The combined run used commit `7f6828d1ca1ebcf200b4bb3f23960f0461140c3c`, before PR #573 and PR #577. Its embedded source-control table contains superseded operation allowlists and status labels; it is historical run metadata, not the current policy. PR #577 (merged at 2026-11-24 00:03:30 UTC) removes HELD/REJECTED as private-use blockers and enables the four previously held public sources.

## Decision

**The five collection runs succeeded.** Publicly accessible observations are available for private analysis, model training and prediction under the blanket permission policy; HELD/REJECTED lifecycle labels do not block their use. No canonical ingestion, training or prediction occurred during these collection runs.

Use data-quality checks at record/field level rather than a source-level permission hold. Missing kickoff times, unresolved timezones and ambiguous lifecycle states must remain explicitly unknown and must not be promoted as confirmed facts. A source can be used while individual incomplete records are excluded from a particular model feature or prediction.

## Next checks

1. Use the publicly accessible observations in private analysis/training/prediction, preserving unknown fields and excluding only records that fail the specific feature's minimum data requirements.
2. Reconcile OpenLigaDB UCL coverage and lifecycle semantics.
3. Verify SPL placeholder-like kickoff times and obtain a current status signal.
4. Refresh Sportsevents24's nine fixtures against the latest official Saudi Pro League calendar.
5. Improve the combined collector's request/row counters and missing evidence outputs.
6. Review possible duplicate OpenLigaDB retrieval between the combined collector and its dedicated quarantine workflow.
