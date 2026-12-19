# Plan execution — Part 4 (2026-12-19)

## Completed work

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

### PR-07 — source decision gate

Recorded in `config/statistics_source_decisions.v1.json` and appended to
`docs/PITCHAPI_PRIMARY_STATISTICS_DECISION_2026-12-19.md`.

- Cornerflick remains the verified zero-cost acquisition path.
- PitchAPI remains optional breadth. Quota headers, request ceiling and
  historical depth are not verified.
- Shared lineage is not established for every competition; same-upstream feeds
  must not be counted as independent corroboration.
- **PR-05 is blocked** until quota and lineage evidence is recorded. No paid
  collection is a prerequisite for progress.

### PR-06 — forward readiness

Reports:

- `diagnostics/forward_readiness_original73_2026-12-19/`
- `diagnostics/forward_readiness_current_2026-12-19/`
- Rebuilt corpus: `diagnostics/forward_rebuild_cornerflick250_2026-12-19/`

Original 73-fixture scope:

| Status | Count |
|---|---:|
| LIMITED | 42 |
| BLOCKED | 31 |

Blockers: 19 `INSUFFICIENT_HISTORY`; 12 `missing_results` (7 rows have an empty
`result_status`, 2 have no result row, and the remaining count reflects the
team-side denominator). No threshold moved.

Current 130-fixture window after the canonical refresh: 42 LIMITED, 88 BLOCKED.
The additional 57 fixtures are `FIXTURE_IDENTITY_UNRESOLVED` and sit outside the
approved fixture registry; they were not part of the original 73.

## Tests

- `python -m pytest -q`: **2183 passed, 1 skipped, 93 subtests passed**.
- `ruff check src tests scripts`: **All checks passed**.
- Data consistency audit: **21,910 canonical statistics rows, 14 sources, all
  `CONSISTENT`**.

## Exact remaining blockers

1. **PR-05** — blocked by PR-07 until quota and lineage evidence exists.
2. **12 missing-result blockers** — canonical result-status gaps. They are not
   statistics failures and were not repaired by relaxing a check.
3. **19 insufficient-history fixtures** — cannot be made ready until enough
   completed matches exist.
4. **57 identity-unresolved fixtures** — outside the approved fixture registry;
   owner identity approval is required before they can enter readiness.
5. **Tactical metric breadth** — defensive, playing-style and attacking groups
   are absent in most competitions; `tactical_compatibility` is absent
   everywhere.
6. **No model predictions** — `NO_MODEL_PREDICTIONS`; no accuracy, Brier, log
   loss or calibration is reported.

## Decisions requiring the owner

- Should the canonical result-status gaps be repaired from the existing
  completion evidence, or left as blockers?
- Should the 57 newly visible fixtures receive identity approval, or remain out
  of scope for this milestone?
- Should PitchAPI quota and lineage evidence be obtained before any PR-05
  acquisition?

No readiness threshold was changed. No model skill is claimed.
