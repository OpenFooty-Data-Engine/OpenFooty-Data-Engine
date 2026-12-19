# Plan execution — Parts 4–5 (2026-12-19)

## Completed work

Part 5 repairs and approvals are recorded after the Part 4 sections. Where the
two differ, Part 5 supersedes Part 4.

### PR-01 — PitchAPI competition map

- `config/pitchapi_competitions.json`: `eng-premier-league` → `eng-pl`,
  `esp-la-liga` → `es-laliga`.
- Removed the `fr-ligue-2` mapping because no canonical competition row or
  fixture exists. That was the only other mapped competition failing the same
  check.
- Added `validate_pitchapi_competition_map(...)` in
  `src/openfooty/pitchapi_statistics_ingestion.py`.
- Added regression tests in `tests/test_pitchapi_statistics_ingestion.py`:
  Premier League and LaLiga observations pass the competition gate; every
  mapped competition exists and has canonical fixtures; an empty mapping fails.

### PR-02 — statistics visibility in team profiles

- `src/openfooty/team_history_profiles.py` now accepts a statistic whose
  `team_id` is either the fixture-side provider ID or an approved canonical team
  ID for that side.
- Unrelated namespaces are reported as
  `history_statistic_team_identity_not_resolved`, never counted silently.
- Added regression tests in `tests/test_team_history_profiles.py` for canonical
  IDs, provider IDs, and unrelated IDs.

### PR-03 — Cornerflick historical acquisition

- Ran two bounded resumable batches against the retained Cornerflick archive:
  20 matches, then 250 matches.
- Discovery: 1,434 matches across nine competitions.
- Second batch: 250 fetched, 250 with statistics, 2,742 statistic rows, zero
  errors.
- Canonical ingestion: 290 observations, 270 matched, 19 unmatched, 1
  ambiguous, 4,609 rows written, 1,207 already present, 102 statistic
  conflicts. Conflicting values were reported and not overwritten.
- Canonical statistics now total 21,910 rows from 14 sources.

### PR-04 — tactical eligibility and metric completeness

Reports:

- `diagnostics/tactical_coverage_original73_2026-12-19/`
- `diagnostics/tactical_coverage_current_2026-12-19/`

The original 73-fixture scope has 108 distinct teams. 107 have at least three
statistics-bearing matches. Provisional eligibility is not the same as metric
completeness:

| Competition | Teams | Provisional | Defensive | Playing | Attacking | Compatibility |
|---|---:|---:|---:|---:|---:|---:|
| de-bundesliga | 16 | 15 | 0 | 0 | 0 | 0 |
| eng-championship | 12 | 12 | 1 | 2 | 2 | 0 |
| eng-pl | 14 | 14 | 0 | 0 | 0 | 0 |
| es-laliga | 14 | 14 | 0 | 0 | 0 | 0 |
| it-serie-a | 16 | 16 | 10 | 14 | 14 | 0 |
| it-serie-b | 10 | 10 | 0 | 0 | 0 | 0 |
| nl-eredivisie | 12 | 12 | 2 | 3 | 3 | 0 |
| pt-primeira-liga | 14 | 14 | 0 | 0 | 0 | 0 |

`tactical_compatibility` remains unevidenced everywhere: formation and
interaction data are not present.

### PR-07 — source decision gate (updated in Part 5)

Recorded in `config/statistics_source_decisions.v1.json`,
`docs/verification/PITCHAPI_FREE_PLAN_EVIDENCE_2026-12-19.md` and
`docs/PITCHAPI_PRIMARY_STATISTICS_DECISION_2026-12-19.md`.

- Cornerflick remains the verified zero-cost acquisition path.
- PitchAPI free-plan quota is verified from public documentation: €0,
  15,000 requests/day, 600 requests/minute sustained, 60 requests/minute on the
  live snapshot, reset at 00:00 UTC, HTTP 429 with `Retry-After` on either
  limit.
- Free historical depth is verified: current season and previous season
  (2025/2026 and 2026/2027 today), plus next-season fixtures when published.
  The archive back to 2021 is paid.
- All 77 leagues and all 44 data endpoints are on the free plan.
- Upstream lineage is **not disclosed**. PitchAPI says a match is ingested from
  "the competition's event feed" but does not name the feed operator or rights
  holder.
- Free-tier breadth is authorised. No paid upgrade is authorised. PitchAPI must
  not be counted as independent corroboration until lineage is established.

### Part 5 — result repair

- Added `src/openfooty/result_repair.py`, `tests/test_result_repair.py` and the
  `openfooty repair-results` CLI command.
- Repaired 7 canonical result rows that had a score but an empty
  `result_status`, using retained completion evidence.
- Inserted 2 missing ESPN result rows from retained full-time scoreboard
  observations.
- Verified: **0 completed fixtures are missing a final result**.
- 17 result rows still have an empty `result_status`. Their canonical fixtures
  have `status=unknown`, so they are not completed and were not promoted to
  `final`. They remain explicit unknowns rather than being presented as
  complete.

### Part 5 — identity and schedule approval

- Added `scripts/approve_forward_identity_2026_12_19.py`.
- Approved the 57 newly visible fixtures. The approval was extended to 159
  records so the 29 fixtures that rolled into the horizon at 16:00 UTC were also
  covered.
- Resolved 29 duplicate canonical-team aliases (for example Liverpool →
  Liverpool FC, Barcelona → FC Barcelona, Köln and Hamburg variants).
- Resulting registries:
  - `data/identity/forward_owner_approved_expanded_2026-12-19/`
  - 246 canonical teams, 759 source links, 159 fixture records, 159 schedule
    records.
- 21 provider fixtures overlap an existing openfootball fixture on the same
  team and date. They are marked `SCHEDULE_UNCONFIRMED` rather than counted as
  separate matches. Existing openfootball schedule evidence is not downgraded.

### PR-06 — forward readiness (Part 5)

Reports:

- `diagnostics/forward_readiness_original73_2026-12-19/`
- `diagnostics/forward_readiness_current_2026-12-19/`
- `diagnostics/forward_rebuild_expanded_identity_all_2026-12-19/`
- `diagnostics/forward_readiness_expanded_identity_all_2026-12-19/`

Original 73-fixture scope at 12:00 UTC:

| Status | Count |
|---|---:|
| LIMITED | 42 |
| BLOCKED | 31 |

Current 108-fixture window at 16:00 UTC after repair and approval:

| Status | Count |
|---|---:|
| LIMITED | 47 |
| BLOCKED | 61 |

Blockers in the current window:

| Blocker | Count |
|---|---:|
| `INSUFFICIENT_HISTORY` | 54 |
| `SCHEDULE_UNCONFIRMED` | 7 |
| `FIXTURE_IDENTITY_UNRESOLVED` | 0 |
| `missing_results` | 0 |

No threshold moved. No model skill is claimed.

### Review follow-up

- `created_team_count` now counts only teams created by the current ingestion
  run. Re-running the same export reports zero created teams.
- Standing duplicate comparison now includes `goal_difference`.
- Empty-string scores are treated as missing, consistently with `None`.
- StatsBomb accurate-pass logic is unchanged. StatsBomb omits `pass.outcome`
  on completed passes; any present outcome marks an unsuccessful pass. A code
  comment records that contract.

## Tests

- `python -m pytest -q`: **2190 passed, 1 skipped, 93 subtests passed**.
- `ruff check src tests scripts`: **All checks passed**.
- Data consistency audit: **21,910 canonical statistics rows, 14 sources, all
  `CONSISTENT`**.

## Exact remaining blockers

1. **54 insufficient-history fixtures** — cannot be made ready until enough
   completed matches exist. This is a data-depth limit, not a pipeline defect.
2. **7 schedule-unconfirmed fixtures** — provider fixtures that overlap an
   existing fixture on the same team and date, plus in-progress rows. They are
   blocked rather than double-counted.
3. **17 unknown-status result rows** — canonical fixtures are `unknown`, not
   completed. They remain explicit unknowns and are not promoted to `final`.
4. **Tactical metric breadth** — defensive, playing-style and attacking groups
   are absent in most competitions; `tactical_compatibility` is absent
   everywhere.
5. **No model predictions** — `NO_MODEL_PREDICTIONS`; no accuracy, Brier, log
   loss or calibration is reported.
6. **PitchAPI independent corroboration** — blocked on upstream lineage, not on
   quota or historical depth.

## Decisions requiring the owner

- No paid PitchAPI upgrade is authorised. Free-tier breadth is authorised within
  15,000 requests/day and 600 requests/minute.
- The 17 unknown-status result rows should stay unknown unless a retained source
  establishes that the fixture was completed.
- No readiness threshold was changed. No model skill is claimed.
