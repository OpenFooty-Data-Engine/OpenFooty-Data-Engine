# ANDE Implementation Plan (Corrected)

**Status:** Approved. Phase 0 complete; Phase 1 contracts delivered; evidence-integrity guard implemented; Phase 2 G1 adapter implemented.
**Baseline:** `main` @ `867e9e2`; local suite `2208 passed, 2 skipped, 93 subtests` (2,189 baseline + 7 guard + 12 exchange tests).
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
- Version both as `1.0.0`.

**Do not** redefine the 18 existing dataset schemas. Reuse `schemas.py`.

### Phase 2 — Manual CSV exchange (gap G1, IMPLEMENTED)

New package `src/openfooty/csv_exchange/`:

| Module | Responsibility |
| --- | --- |
| `template_factory.py` | Emit empty CSVs for a queue subset, columns from `schemas.py` |
| `manifest.py` | Write `manifest.json`, `README.txt`, `submission_manifest.csv` |
| `package.py` | Deterministic ZIP export; safe ZIP import (size/row caps, no executables) |
| `submission.py` | Parse returned CSVs; require `evidence_id` from the supplied bundle; route to `completion_evidence.validate_candidates` |

Constraints:

- Import writes only to `completion_candidates`, never canonical.
- Batch import is idempotent on `batch_id` + content hash.
- A blank cell is unknown, never zero.
- ZIP path traversal, oversized files and unexpected members are rejected.
- No spreadsheet formula injection: values beginning `= + - @` are escaped on export.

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

### Phase 6 — Verification and rollout

- Run the new layer in parallel against one competition (Premier League).
- Compare accepted observations against the existing canonical snapshot.
- Only then enable scheduled promotion.

---

## 3. Acceptance tests

Status reflects what exists today. "NEW" means the test must be written in this plan.

| ID | Test | Existing coverage | Status |
| --- | --- | --- | --- |
| AT-01 | CSV generation | `test_csv_exchange.py::test_export_creates_contract_package` | PASS |
| AT-02 | Empty CSV handling | `test_csv_exchange.py::test_blank_value_is_unknown_not_zero` | PASS |
| AT-03 | AI submission import | `test_csv_exchange.py::test_import_accepts_supported_rows_without_touching_canonical` | PASS |
| AT-04 | Duplicate submissions | `test_csv_exchange.py::test_reimport_is_idempotent` | PASS |
| AT-05 | Unsupported factual claims | `test_completion_evidence.py`, `test_completion_external_submission_guard.py` | PASS |
| AT-06 | Conflicting kickoff times | `test_completion_queue.py`, `test_date_conflict_investigation.py` | PASS |
| AT-07 | Derived statistics | `test_derived.py` | PASS |
| AT-08 | Identity resolution | `test_identity_resolution.py`, `test_canonical_fixture_identity.py` | PASS |
| AT-09 | Timezone validation | `test_completion_evidence.py`, `test_observation_contract.py` | PASS |
| AT-10 | Historical data preservation | `test_quarantine_promotion.py`, `test_csv_store.py` | PASS; migration test still pending |
| AT-11 | Prediction-specific readiness | `test_prediction_readiness.py` (tiers), `test_market_readiness.py` (per market) | PASS |
| AT-12 | Future information leakage | `test_backtest_corpus.py`, `test_availability_reconstruction.py`, `test_horizon_sensitivity.py` | PASS |
| AT-13 | Partial batch recovery | `test_csv_exchange.py` (accept/reject/abstain/unresolved) | PASS |
| AT-14 | Provider outage independence | `test_csv_exchange.py` (offline adapter) | PASS |
| AT-15 | Manual workflow end-to-end | `test_csv_exchange_cli.py::test_cli_export_import_round_trip` | PASS |

A test is not "PASS" unless it runs in CI and the failure mode is demonstrated, not just the happy path.

---

## 4. Definition of done

- [ ] Batch contract and per-market schema versioned and reviewed.
- [ ] CSV export produces a valid ZIP with manifest, README and submission manifest.
- [ ] Returned package imports idempotently and cannot reach canonical data directly.
- [ ] Every imported factual value carries an engine-supplied `evidence_id`.
- [x] Per-market readiness reports mandatory/optional inputs separately.
- [x] Coverage reports raw / verified / fresh / model-eligible.
- [ ] All 15 acceptance tests pass, including the provider-outage test.
- [ ] Full suite remains green (baseline 2,232).
- [ ] No canonical schema column removed or reordered.
- [ ] No `ande_*` canonical table created.
- [ ] Historical data preserved; rollback tested.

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
