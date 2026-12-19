# ANDE Migration Map

**Status:** Derived from `ANDE_ARCHITECTURE_AUDIT.md` (2026-12-19). Read-only plan; no code changed.
**Rule:** No legacy component is deleted until its replacement passes the corresponding acceptance tests and historical data is accounted for.

This map replaces the blueprint's "delete/replace" table with decisions grounded in the actual repositories.

---

## 1. Component decisions

| Existing component | File(s) | Blueprint decision | Audit decision | Reason |
| --- | --- | --- | --- | --- |
| Provider-neutral observation contract | `observation_contract.py` (`provider-observation-v1`) | Rebuild universal observation model | **Reuse** | Already the universal observation model; 794 lines; tested (`test_observation_contract.py`). |
| Quarantine staging | `quarantine.py`, `quarantine_provider_ingestion.py` | Keep | **Reuse** | Immutable source-specific staging with source-control permission checks. |
| Canonical promotion | `promotion.py`, `completion_promotion.py`, `completion_promotion_controller.py` | Redesign | **Reuse + extend** | Fail-closed gates already prevent unverified promotion. Extend only for batch metadata. |
| Completion queue | `completion_queue.py` | Retain and expand | **Reuse** | Field-level, offline, content-addressed. Add CSV projection (G1). |
| AI completion candidates | `completion_candidates.py` | Keep | **Reuse** | Append-only overlay; refuses content rewrite; idempotent by `candidate_id`. |
| Evidence envelope / validation | `completion_evidence.py` | Build evidence engine | **Reuse (authoritative)** | ACCEPT/REJECT/ABSTAIN; stricter than blueprint. |
| Evidence discovery | `evidence_discovery.py`, `evidence_retrieval.py`, `evidence_sources.py`, `config/evidence_sources.json` | Expand source discovery | **Reuse + expand** | 28 registered sources; add sources via config, not code. |
| Field provenance | `field_provenance.py` | New provenance module | **Reuse** | `VERIFIED`/`PROVISIONAL`/`SUPERSEDED`/`LEGACY_UNRESOLVED`, `OFFICIAL`/`QUALIFIED_PROVIDER`. |
| Source lineage / independence | `source_lineage.py` | Conflict resolution | **Reuse** | Validates field-scoped source relationships; independence groups. |
| Derived data | `derived.py` | New `derived_data_engine` | **Reuse** | Standings + team performance already derived; transparent `PARSER_VERSION`. |
| CSV persistence | `csv_store.py`, `schemas.py` | CSV templates | **Reuse + extend** | 18 schemas, atomic writes, transactions. Add empty-template export (G1). |
| Prediction readiness | `prediction_readiness.py` | Replace universal gate | **Reuse + extend** | Already tiered; add per-model registry (G2). |
| Forward corpus / readiness classification | `forward_corpus.py`, `forward_readiness_classification.py` | New | **Reuse** | Produces explicit block reasons and recovery paths. |
| Availability reconstruction | `availability_reconstruction.py` | Time-aware readiness | **Reuse** | `observed_retrieval` vs `reconstructed_kickoff_plus_lag`; as-of filter. |
| Backtest corpora / horizon sensitivity | `backtest_corpus.py`, `backtest_universe.py`, `horizon_sensitivity.py` | Backtesting | **Reuse** | T-7 and T-1 corpora; no look-ahead. |
| Model router | `openfooty_agents/providers/gemini_model_router.py` + free fallbacks | New provider-independent router | **Reuse** | Quota ledger, free-model allowlist, Cloudflare/Kilo/OpenRouter fallbacks. |
| Completion worker / scheduler | `openfooty_agents/execution/completion_*.py` | New AI provider | **Reuse** | Already scheduled in CI. |
| Provider adapters | `adapters/`, `provider_fixture_ingestion.py`, `espn_*`, `pitchapi_*`, `cornerflick_*` | Optional supporting sources | **Reuse as optional** | Already qualified/optional; source controls gate activation. |
| PostgreSQL operational store | `metadata_db.py`, `migrations/001_operational_metadata.sql`, ADR-001 | New `ande_*` tables | **Do not build `ande_*` canonical tables** | ADR-001 forbids canonical in SQL. Operational store stays additive and pending. |
| Manual CSV batch exchange | — | New | **Add (G1)** | Genuine gap. |
| Per-model requirement registry | — | New readiness | **Add (G2)** | Genuine gap. |
| Field-level coverage split | `coverage.py`, `target_coverage.py` | New | **Extend (G3)** | Add raw/verified/fresh/model-eligible split. |
| Player/lineup/injury datasets | modules exist, no canonical schema | New CSVs | **Add only if a model requires it (G4)** | Coverage gap, not architecture gap. |

---

## 2. Blueprint's original decision table, corrected

| Blueprint row | Blueprint decision | Corrected decision |
| --- | --- | --- |
| Provider-dependent completion | Replace | **Retain and keep optional.** It is already optional and gated; removing it reduces evidence diversity. |
| Existing API collectors | Retain selectively | **Retain.** They are already qualified/optional. |
| Provider reconciliation | Remodel | **Retain.** Field-level reconciliation already exists (`fixture_field_provenance`, `source_lineage`). |
| Completion candidates | Retain and expand | **Retain; add CSV projection.** |
| Model feature observations | Retain | **Retain.** |
| Canonical promotion | Retain | **Retain.** |
| Existing prediction-ready gate | Replace | **Extend to per-model.** The gate is already tiered, not universal. |
| Source discovery | Expand | **Expand via `evidence_sources.json`.** |
| Existing validation | Retain and expand | **Retain.** |
| Provider-specific scheduling | Replace | **Retain; add task-driven queue projection.** |
| Existing database | Retain initially | **Retain.** ADR-001 governs. |

---

## 3. Naming and layout

The blueprint proposes a new `ai_football_data_provider/` tree. That would duplicate existing modules. The additive layout should instead be:

```
src/openfooty/
  csv_exchange/            # NEW (G1)
    template_factory.py    #   empty CSV templates from schemas.py
    manifest.py            #   manifest.json + README + submission_manifest.csv
    package.py             #   deterministic ZIP export/import
    submission.py          #   import -> completion_candidates + evidence_id check
  readiness/
    model_requirements.py  # NEW (G2) per-market requirement registry
  coverage_report.py       # EXTEND (G3) raw/verified/fresh/model-eligible
```

Everything else is reuse. No existing module is renamed or deleted in the first release.

---

## 4. Historical data handling

Per ADR-001 and `config/project_scope.json`:

- Existing CSV datasets are preserved unchanged.
- Older-than-two-season records are retained for audit but not expanded or used in active scope.
- No destructive migration, no silent canonical rewrite, no deletion of provider observations.
- New batch metadata is additive and references existing `candidate_id` / `observation_id` values; it never rewrites them.

---

## 5. Rollback

Because the change is additive:

- Remove the new `csv_exchange/` and `readiness/` packages and the coverage extension.
- Existing queue, evidence, promotion, readiness tiers and canonical CSV continue to work unchanged.
- No data rollback is required because no canonical dataset is mutated by the new modules until an explicit promotion decision is applied.
