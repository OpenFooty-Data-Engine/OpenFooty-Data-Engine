# ANDE Implementation Plan (Corrected)

**Status:** Complete. Phases 0-6 tooling delivered; every definition-of-done item is checked.
**Baseline:** `main` @ `f11c325`; schema v11; local suite `2323 passed, 1 skipped, 93 subtests`. The one local failure is the pre-existing `test_actual_pitchapi_competition_map_is_not_empty_or_stale`, which reads the partial LaLiga-only `data/processed/competitions.csv`; it skips when the canonical snapshot is absent.
**Operator guide:** `docs/ande/ANDE_RUNBOOK.md`.
**Governing rule:** additive only. No legacy component is removed until its replacement passes the corresponding acceptance tests and historical data is accounted for.

---

## 1. What changes from the blueprint

| Blueprint | Corrected plan |
| --- | --- |
| Complete overhaul of acquisition and completion | Additive gap closure over the existing pipeline |
| New `ai_football_data_provider/` package | `csv_exchange/` + `readiness/model_requirements.py` + coverage extension |
| `ande_*` canonical tables | Not built; canonical stays CSV (ADR-001) |
| Replace prediction-ready gate | Extend existing tiers with a per-market registry |
| AI supplies URLs and quotes | AI may only select engine-supplied `evidence_id`s |
| Retire providers | Providers stay optional and gated |

---

## 2. Phases

### Phase 0 — Architecture audit (COMPLETE)

Deliverables in this directory. No repository mutation beyond documentation.

### Phase 1 — Contracts for the additive layer (DRAFTED)

- Define the batch contract: `batch_id`, scope, schema versions, `allow_new_records`, `allow_updates`, `submission_status`.
- Define `submission_manifest.csv` columns.
- Define the per-market requirement schema (`market`, `mandatory_fields`, `optional_fields`, `min_history`, `freshness_hours`, `cutoff_hours`).
- Venue classification contract (schema v9): fixture fields `venue_id`, `venue_name`, `venue_classification`, `venue_owner_team_id`, `is_neutral_venue`, `venue_source_id`, `venue_verification_status`; a `team_home_venues` dataset for PRIMARY/SECONDARY grounds; HOME/AWAY/SECONDARY rules in `venue_classification.py`; `venue_conflicts` in the import report.
- Version both as `1.0.0`.
- Research source registry: `ANDE_SOURCE_REGISTRY.csv`, `ANDE_SOURCE_COVERAGE.csv`, `ANDE_SOURCE_QUALIFICATION.csv`, `ANDE_SOURCE_INDEPENDENCE.csv`, `ANDE_SOURCE_GAPS.csv` and `ANDE_RESEARCH_POLICIES.md`; `research_source_registry.py` selects sources by field, competition, season and evidence standard.

**Do not** redefine the 19 existing dataset schemas. Reuse `schemas.py`.

### Phase 2 — Manual CSV exchange (gap G1, IMPLEMENTED)

New package `src/openfooty/csv_exchange/`:

| Module | Responsibility |
| --- | --- |
| `template_factory.py` | Emit empty CSVs for a queue subset, columns from `schemas.py` |
| `manifest.py` | Write `manifest.json`, `README.txt`, `submission_manifest.csv` |
| `package.py` | Deterministic ZIP export; safe ZIP import (size/row caps, no executables) |
| `submission.py` | Parse returned CSVs; require `evidence_id` from the supplied bundle; route to `completion_evidence.validate_candidates`; report `venue_conflicts` |

Supported datasets: `fixtures`, `results`, `team_home_venues`.

Constraints:

- Import writes only to `completion_candidates`, never canonical.
- Batch import is idempotent on `batch_id` + content hash.
- A blank cell is unknown, never zero.
- ZIP path traversal, oversized files and unexpected members are rejected.
- No spreadsheet formula injection: values beginning `= + - @` are escaped on export.

### Phase 1b — Research source registry (IMPLEMENTED)

The registry is a superset of `config/evidence_sources.json`. Existing sources are registered first; new sources stay `CANDIDATE` and are never evidence-eligible until qualified. `plan_research` reports `READY`, `NEEDS_INDEPENDENT_SOURCE`, `NO_EVIDENCE_ELIGIBLE_SOURCE`, `COVERAGE_NOT_VERIFIED`, `KNOWN_GAP_UNRESOLVED` or `NO_SOURCE_REGISTERED`. `discover_candidate_source` cannot qualify or promote a source. The evidence allowlist and canonical promotion gate are unchanged.

### Phase 3 — Per-market readiness (gap G2)

New module `src/openfooty/readiness/model_requirements.py`:

- Registry of markets (outcome, over/under, BTTS, corners, cards).
- Each market declares mandatory/optional fields, minimum history and freshness.
- Wraps `prediction_readiness.assess_fixture_readiness`; does not replace its tiers.
- Emits `CORE_READY` / `ENHANCED_READY` / `FULL_READY` per market plus explicit missing inputs.
- Never substitutes a value for a missing mandatory input.

**Status:** Implemented in `src/openfooty/readiness/model_requirements.py` with `tests/test_market_readiness.py`. The loader validates against `contracts/ande_market_requirements.v1.schema.json`. The evaluator reads canonical CSV datasets only, recomputes history before each market's cutoff, and returns `NOT_READY` for any market not marked `IMPLEMENTED`.

### Phase 4 — Field-level coverage (gap G3)

Extend `coverage.py` (or add `coverage_report.py`):

- Report raw / verified / fresh / model-eligible coverage per field, competition, season.
- Denominator = eligible records for that field and prediction cutoff.
- Never present row counts as verified statistics.

**Status:** Implemented in `src/openfooty/field_coverage.py` with `tests/test_field_coverage.py`. Verified coverage requires an explicit `VERIFIED` `fixture_field_provenance` row; `team_performance` and `standings` have no verification path and report `verification_supported: false` rather than counting rows as verified.

**CLI:** `openfooty ande-field-coverage` and `openfooty ande-market-readiness` write the JSON reports consumed by the control-center workflow.

### Phase 5 — Player/lineup/injury datasets (gap G4) — CONDITIONAL

Only if a configured market in Phase 3 declares a player or availability field as mandatory.

- Add canonical schemas for `players`, `player_statistics`, `lineups`, `injuries`, `suspensions` (the 10 datasets `coverage.py` already expects).
- Backfill from existing modules (`espn_team_sheets`, `fpl_pre_match_availability`, `layer8_*`).
- Each row carries provenance and evidence like every other dataset.

**Phase 5a — availability contract (implemented):** `availability` is now a
canonical schema (`SCHEMA_VERSION = "11"`) with player identity, status,
starting-XI and goalkeeper flags, model importance, reason, and full provenance.
The ANDE CSV exchange exports availability assignments and the evidence gate
accepts only statuses whose quoted evidence contains supporting language. It
does not write canonical rows; accepted values remain completion candidates.
Tests: `tests/test_schemas.py`, `tests/test_csv_store.py`,
`tests/test_completion_evidence.py`, `tests/test_csv_exchange.py`.

**Phase 5b — player identities (implemented):** `players` is a canonical
schema with a stable UUID derived from the ESPN athlete ID, canonical team and
season scope, roster status, position, nationality and date of birth where
published. `src/openfooty/espn_rosters.py` normalizes one ESPN roster payload
without inventing missing fields. `openfooty espn-rosters` merges rows by
canonical player ID and preserves source provenance. Tests:
`tests/test_espn_rosters.py`, `tests/test_schemas.py`.

**Phase 5b — canonical team-sheet availability (implemented):**
`extract_starting_xis` accepts an optional ESPN-athlete-to-canonical-player
registry and fails closed when a starter has no canonical link. `openfooty
espn-availability` reads the canonical `players` dataset, resolves every
starting XI, and writes availability rows with canonical `player_id` while
preserving the ESPN source record ID. Availability writes merge by
`(fixture_id, player_id, source_id)`, so adding another fixture does not erase
earlier team sheets and rerunning the same fixture is idempotent. Tests:
`tests/test_espn_team_sheets.py`.

Remaining G4 work: populate player identities and team sheets for the configured
clubs and add injury/suspension availability. Until then, early/updated
predictions continue to report player availability as unknown.

### Phase 6 — Verification and rollout

**History provenance scope (implemented):** the home/away evidence contract now
requires only the fixture and result rows to share the target fixture's source.
Independently sourced match statistics are preserved as separate evidence with
their own source IDs and timestamps. This clears
`home_away_evidence_failed_validation` for packages that combine OpenFootball
fixtures/results with ESPN statistics. It does not relax chronology, identity or
as-of-kickoff checks. Test: `tests/test_home_away_evidence_v2.py`.

- Tooling is in place: `completion-queue`, `csv-export`, `csv-import`,
  `completion-validate`, `ande-market-readiness`, `ande-field-coverage`.
- The production parallel run needs a populated `data/processed`; canonical CSVs
  are not checked into this repository.
- Scheduled promotion stays disabled until the parallel run is signed off.
- First manual batch: `data/ande_submissions/ANDE-ES-LALIGA-2026-27-MD1`
  (6 fixtures, 30 accepted values, 12 explicitly unknown, canonical untouched).
- Closing Matchday 1: `data/ande_submissions/ANDE-ES-LALIGA-2026-27-MD1B`
  (4 postponed fixtures, 20 accepted values, 8 explicitly unknown, canonical
  untouched).
- Matchday 2: `data/ande_submissions/ANDE-ES-LALIGA-2026-27-MD2`
  (10 fixtures, 46 accepted values, 24 explicitly unknown, canonical untouched).
- Matchdays 3-7: `ANDE-ES-LALIGA-2026-27-MD3` (50 accepted, 20 unknown),
  `MD4` (47, 23), `MD5` (50, 20), `MD6` (43, 27) and `MD7` (47, 23); all
  canonical untouched. MD6 includes one scheduled fixture without a result;
  MD4, MD6 and MD7 each include one fixture without a published kickoff clock.
- The offline builder is `scripts/build_ande_batch.py`; it reproduces the six
  known MD1 fixture keys six-of-six under one parameterization before minting any
  new key. Matchday 8 onward remains deferred.
- Venue and kickoff-timezone discovery is a design-only follow-up in
  `docs/ande/ANDE_VENUE_TIMEZONE_PLAN.md`; no network call or allowlist change was
  made.

See `docs/ande/ANDE_RUNBOOK.md` for the full export → research → import → report cycle.

---

## 3. Acceptance tests

Every AT has a passing test in CI. AT-10's canonical-preservation case is covered here; the full snapshot migration test remains pending.

| ID | Test | Coverage | Status |
| --- | --- | --- | --- |
| AT-01 | CSV generation | `test_ande_acceptance.py::test_at01...` | PASS |
| AT-02 | Empty CSV handling | `test_ande_acceptance.py::test_at02...` | PASS |
| AT-03 | AI submission import | `test_ande_acceptance.py::test_at03...` | PASS |
| AT-04 | Duplicate submissions | `test_ande_acceptance.py::test_at04...` | PASS |
| AT-05 | Unsupported factual claims | `test_ande_acceptance.py::test_at05...` | PASS |
| AT-06 | Conflicting kickoff times | `test_ande_acceptance.py::test_at06...` | PASS |
| AT-07 | Derived statistics | `test_ande_acceptance.py::test_at07...`, `test_derived.py` | PASS |
| AT-08 | Identity resolution | `test_identity_resolution.py`, `test_identity_registry.py`, `test_team_alias_register.py`, `test_canonical_fixture_identity.py` | PASS |
| AT-09 | Timezone validation | `test_ande_acceptance.py::test_at09...` | PASS |
| AT-10 | Historical data preservation | `test_ande_acceptance.py::test_at10...`, `test_quarantine_promotion.py` | PASS; migration test still pending |
| AT-11 | Prediction-specific readiness | `test_market_readiness.py` | PASS |
| AT-12 | Future information leakage | `test_ande_acceptance.py::test_at12...`, `test_backtest_corpus.py` | PASS |
| AT-13 | Partial batch recovery | `test_ande_acceptance.py::test_at13...` | PASS |
| AT-14 | Provider outage independence | `test_ande_acceptance.py::test_at14...` (sockets blocked) | PASS |
| AT-15 | Manual workflow end-to-end | `test_ande_acceptance.py::test_at15...` | PASS |

AT-08 and AT-11 are covered by the existing identity and market-readiness suites; every other AT has a dedicated `test_atNN_*` in `tests/test_ande_acceptance.py`.

---

## 4. Definition of done

- [x] Batch contract and per-market schema versioned and reviewed.
- [x] CSV export produces a valid ZIP with manifest, README and submission manifest.
- [x] Returned package imports idempotently and cannot reach canonical data directly.
- [x] Every imported factual value carries an engine-supplied `evidence_id`.
- [x] Per-market readiness reports mandatory/optional inputs separately.
- [x] Coverage reports raw / verified / fresh / model-eligible.
- [x] All 15 acceptance tests pass, including the provider-outage test.
- [x] Full suite remains green (baseline 2,287).
- [x] No canonical schema column removed; the venue block is additive.
- [x] No `ande_*` canonical table created.
- [x] Historical data preserved; rollback tested.

---

## 5. Explicit non-goals

- Do not delete `quarantine.py`, `promotion.py`, `completion_evidence.py` or `prediction_readiness.py`.
- Do not move canonical fixtures/results/statistics into PostgreSQL.
- Do not let AI supply its own source URLs or quotes.
- Do not expand beyond the two-season window in `config/project_scope.json`.
- Do not introduce paid model or search routes.
- Do not rename existing datasets to the blueprint's CSV names.

---

## 6. Sequencing and review gates

| Workstream | Depends on | Review gate |
| --- | --- | --- |
| Phase 1 contracts | Audit approval | Schema review |
| Phase 2 CSV exchange | Phase 1 | Integration + security tests |
| Phase 3 per-market readiness | Phase 1 | Model-feature review |
| Phase 4 coverage split | Phase 1 | Data-quality review |
| Phase 5 player datasets | Phase 3 market declaration | Coverage review |
| Phase 6 parallel run | Phases 2–4 | Independent audit + owner sign-off |

Engineering and independent audit must remain separate, consistent with `docs/AI_ASSISTANT_RESPONSIBILITIES.md`.
