# Execution report — 2026-12-19

This report records what was implemented and what remains blocked. It does not
claim that statistics or a prediction-ready corpus were produced.

> Status update: the later BT-04 run built a 241-row T-7 Bundesliga corpus
> (`docs/verification/BT04_BACKTEST_CORPUS_2026-12-19.md`). The earlier
> zero-evaluable statements below describe the state before the 2025/26
> Bundesliga collection and identity approval.

## What changed

### ESPN canonical statistics path

- `adapters/espn_summaries.py`
  - keeps both in-scope seasons (`2025/26`, `2026/27`);
  - reports `BLOCKED_BY_POLICY`, `NO_CANDIDATES`, `RATE_LIMITED`, `FAILED`,
    `PARTIAL` and `OBSERVED` instead of a successful-looking empty run;
  - fixes zero-score parsing (`0` was previously treated as missing).
- `espn_match_statistics.py`
  - verifies the archive hash chain;
  - selects the latest valid revision per event;
  - keeps zero metrics;
  - maps native ESPN names to the canonical metric registry;
  - quarantines unmapped metrics, non-full-match periods, invalid integers,
    out-of-range percentages and conflicting metrics.
- `espn_statistics_scope.py`
  - validates the scope schema, known competitions, known metrics and exact
    pair shape;
  - rejects a proposed scope whose status is not `APPROVED`;
  - requires an immutable approval whose canonical scope hash matches;
  - can build and write an explicit owner approval, but refuses an empty scope.
- `espn_statistics_ingestion.py`
  - binds ESPN team IDs through approved identity links to canonical UUIDs and
    then to exactly one canonical fixture;
  - requires full-match, hash-valid observations;
  - blocks on canonical score disagreement;
  - refuses to overwrite a different canonical value;
  - reports every rejection with a reason.
- `promotion.py` now uses `(fixture_id, team_id, statistic)` as the
  `match_statistics` natural key.
- `completeness.py` now reports statistics priority, unit, conflicts,
  full-match confirmation, scope status, out-of-scope rows and an ESPN
  qualification matrix.

### Provider boundaries

- DataSportsAPI remains `collection_enabled: false`, `ENTITLEMENT_BLOCKED` and
  `REPLACED_BY_ESPN`; its workflows remain manual-only.
- Cornerflick is `HELD_PENDING_WRITTEN_PERMISSION`; no new collection is
  scheduled.
- LiveScoreFootball / worldcup26 is `ESPN_MIRROR_HOLD`; it is not an independent
  source and gets no corroboration credit.
- API Ninjas is `OPERATOR_SWITCH_OFF`; a skipped run is not a successful empty
  collection.
- GOAL API is `BLOCKED_SOURCE_REGISTRY_UNREGISTERED`; collection and upload must
  fail while its authoritative registry entry is missing or disabled.

### Backtest measurement

- `backtest_universe.py` measures the leakage-safe universe read-only.
- BT-01 result: `BLOCKED_INSUFFICIENT_HISTORY`.
  - `de-bundesliga:2026-27`: 33 completed fixtures, 33 provenanced results,
    18 approved exact-scope links, 0 evaluable fixtures.
  - `de-bundesliga:2025-26`: 0 canonical fixtures, 0 approved links.
- BT-02 is a `HOLD` proposal with zero approvals. No identity link was
  approved and no corpus was built.

## Verification

```text
2372 passed, 1 skipped, 93 subtests passed
```

The suite includes:

- approved scope and identity writes canonical metrics;
- empty scope, hash mismatch, unknown metric and proposed scope all fail closed;
- unapproved metrics, missing identity, fixture mismatch, score conflict,
  existing-value conflict, period-specific records and mutated archive records
  are all rejected with reasons;
- collector zero-candidate, disabled-source and rate-limit runs are not passes;
- zero metrics and archive revisions are preserved;
- `match_statistics` promotion uses the fixture/team/metric key;
- BT-01 returns a blocked verdict for zero evaluable fixtures.

## Gates still closed

### Canonical ESPN statistics

The approved scope file is empty:

`config/espn_statistics_canonical_scope.v1.json`

The approval file is empty:

`config/espn_statistics_canonical_scope.approval.v1.json`

No canonical statistics row can be written until the owner records an explicit
approval. The proposed pairs are in:

`config/espn_statistics_canonical_scope.proposed.v1.json`

That file is not loaded by ingestion and is rejected by `load_scope`.

### Backtest and prediction-ready corpora

BT-01 found zero evaluable Bundesliga fixtures. The 2025-26 season has no
canonical fixtures at all. Building a corpus now would be a zero-row success
claim, so BT-03 onward is stopped.

## Commands

Approve a non-empty scope only after an explicit owner decision:

```bash
openfooty approve-espn-statistics-scope \
  --scope config/espn_statistics_canonical_scope.v1.json \
  --approval config/espn_statistics_canonical_scope.approval.v1.json \
  --approver owner:<id>
```

Ingest a validated ESPN export:

```bash
openfooty ingest-espn-statistics \
  --artifact diagnostics/espn_statistics.json \
  --data-dir data/processed \
  --output data/processed
```

Measure the backtest universe:

```bash
openfooty backtest-universe \
  --data-dir data/processed \
  --output diagnostics
```

## Honest status

| Gate | Status |
|---|---|
| ESPN collection code | Implemented |
| ESPN normalisation | Implemented |
| ESPN canonical identity gate | Implemented |
| ESPN canonical scope | Empty, fail-closed |
| ESPN canonical statistics rows | Zero |
| Statistics completeness measurement | Implemented |
| Cornerflick independent corroboration | Not available |
| Bundesliga backtest universe | Pilot evaluable: 216 + 25 fixtures |
| 2025/26 canonical fixtures | Present: 306 completed fixtures |
| T-7 backtest corpus | Built: 241 rows, 98 explicit exclusions |
| Prediction-ready corpus | Not built; statistics and tactical coverage remain incomplete |
| Model skill claim | None |
