# ANDE-001A — Repository-Grounded Architecture Audit

**Status:** Audit complete (read-only). No production data, canonical rows, collectors or prediction code were changed.
**Date:** 2026-12-19
**Auditor:** AI coding assistant (OpenHands)
**Subject:** Proposed "OpenFooty AI-Native Data Engine (ANDE)" blueprint vs. the as-built system.

---

## 1. Scope and method

This audit was performed against the actual repositories, not against the blueprint's description of them.

| Repository | HEAD inspected | Size | Language |
| --- | --- | --- | --- |
| `OpenFooty-Data-Engine/OpenFooty-Data-Engine` | `867e9e2` (2026-12-19) | 46,308 KB | Python |
| `OpenFooty-Data-Engine/OpenFooty-Autonomous-Agents` | `main` (2026-12-19) | 9,500 KB | Python |
| `OpenFooty-Data-Engine/football-prediction-app` | `main` (2026-12-19) | 9,798 KB | Python |

Method:

1. Shallow-cloned all three repositories and inventoried source, schemas, configuration, workflows and tests.
2. Read the authoritative in-repo documents: `AGENTS.md`, `README.md`, `PROJECT_GUIDELINES.md`, `docs/COMPLETION_CAPABILITY.md`, `docs/EVIDENCE_FIRST_COMPLETION.md`, `docs/AI_ASSISTANT_RESPONSIBILITIES.md`, `docs/architecture/ADR-001-postgresql-operational-store.md`.
3. Traced the actual data path from collection → observation → evidence → completion → promotion → readiness.
4. Ran the full test suite locally to establish a real baseline.

**Baseline test result (local, 2026-12-19):** `2189 passed, 2 skipped, 93 subtests passed` in 16.58s.

No claim in this audit is based on an unverified assumption about a table, module or workflow.

---

## 2. Executive finding

The blueprint is **substantially already implemented** — often in a stricter form than proposed.

The central operating principle of ANDE (AI-first acquisition, evidence-backed, no fabrication, provider-independent, zero-cost) is the *existing* operating principle of the engine. The engine already:

- builds a field-level queue of missing/unverified/conflicting values (`completion_queue.py`);
- discovers evidence from registered official sources (`evidence_discovery.py`, `config/evidence_sources.json`);
- constrains an AI model to select only an engine-supplied `evidence_id` — the model may **not** return its own URL or quote (`docs/EVIDENCE_FIRST_COMPLETION.md`);
- validates candidates deterministically as ACCEPT / REJECT / ABSTAIN (`completion_evidence.py`);
- stores accepted candidates in a separate, append-only overlay (`completion_candidates.py`);
- promotes only through a fail-closed gate (`completion_promotion.py`, `completion_promotion_controller.py`, `promotion.py`);
- keeps canonical data in versioned CSV (`csv_store.py`, `schemas.py`, ADR-001);
- derives standings/performance (`derived.py`);
- evaluates readiness in capability tiers, not one universal gate (`prediction_readiness.py`);
- routes AI across free models with a quota ledger (`openfooty_agents/providers/gemini_model_router.py`).

Therefore the blueprint's headline recommendation — **a complete overhaul that replaces the acquisition, completion, evidence and readiness layers** — is **not supported by the repository evidence**. A complete overhaul would delete working, tested, and in places stricter infrastructure, and would re-introduce a fabrication risk the current design explicitly forbids.

**Recommendation: adopt the hybrid AI provider direction (option C), but implement it as an additive extension of the existing evidence pipeline, not as a rewrite.** See `ADR-002-ande-direction.md`.

---

## 3. What the system actually is today

### 3.1 Engine (`OpenFooty-Data-Engine`)

Scale (verified by file counts, excluding `.git`):

- 229 Python source files, 79,485 lines under `src/`.
- 309 test files.
- 24 canonical CSV schemas (`SCHEMA_VERSION = "12"`), including the canonical `availability` contract added in Phase 5a and the canonical `players` contract added in Phase 5b.
- 70 GitHub Actions workflows.
- 37 configuration files.
- 20 configured target competitions (`config/target_competitions.toml`).
- 28 registered evidence sources (`config/evidence_sources.json`).

Canonical datasets (`src/openfooty/schemas.py`): `competitions`, `seasons`, `teams`, `team_aliases`, `fixtures`, `results`, `standings`, `team_performance`, `match_statistics`, `source_observations`, `fixture_field_provenance`, `collection_runs`, `provider_match_observations`, `provider_roster_audits`, `provider_fixture_identity_audits`, `model_feature_fixture_additions`, `model_feature_match_observations`, `completion_candidates`, `data_evidence`, `chatgpt_data_batches`, `chatgpt_data_audit`.

### 3.2 Agents (`OpenFooty-Autonomous-Agents`)

Provides the model/provider plane the blueprint proposes:

- `providers/gemini_model_router.py` — Gemini routing with quota ledger and free-model fallback.
- `providers/routing.py`, `model_allocation.py`, `provider_quota.py`, `cooldowns.py`, `cost_report.py`, `investigation_budget.py` — quota-aware routing and cost control.
- `execution/evidence_extraction.py` — evidence extraction.
- `execution/completion_worker.py`, `completion_scheduler.py`, `completion_kpi.py`, `completion_live_cli.py` — completion execution.
- `recon/scanner.py` — mandatory pre-task repository reconnaissance.
- `coordinator/autonomous_auditor.py`, `merge_gate.py`, `github_evidence.py` — independent audit and evidence-gated merge.
- `policies/access_policy.py` — access boundaries.

### 3.3 Orchestration

`.github/workflows/complete-football-data.yml` runs the whole loop:

1. Download the latest canonical snapshot.
2. Ingest quarantine observations.
3. Build the field-level completion queue.
4. Discover independent evidence.
5. Preflight Gemini (free-model allowlist, zero-cost confirmation).
6. Investigate with `gemini_model_router` (free fallbacks: Cloudflare Workers AI, Kilo, OpenRouter).
7. Validate candidates.
8. Publish the completeness report.

This is the blueprint's "AI research → extract → evidence → validate → promote" flow, already in production.

---

## 4. Capability-by-capability mapping

Legend: **EXISTS** = implemented and tested; **PARTIAL** = mechanism exists but scope/coverage is incomplete; **ABSENT** = no implementation; **DIVERGENT** = implemented differently from the blueprint, deliberately.

| Blueprint capability | As-built implementation | Status |
| --- | --- | --- |
| `ai_football_data_provider` (single package) | Split across `completion_*` (engine), `openfooty_agents` (model plane), `complete-football-data.yml` (orchestration) | EXISTS (split, not one package) |
| AI Research Agent | `evidence_discovery.py`, `evidence_sources.json`, `openfooty discover-evidence` | EXISTS |
| AI Extraction Agent | `openfooty_agents/execution/evidence_extraction.py`, `completion_evidence.py` | EXISTS |
| AI Statistics Agent | `espn_statistics_ingestion.py`, `pitchapi_statistics_ingestion.py`, `cornerflick_statistics_ingestion.py` | PARTIAL (statistics canonical coverage remains zero per `AGENTS.md`) |
| AI Tactical Agent | `tactical_features.py`, `espn_tactical_features.py`, `tactical_rule_score.py`, `tactical_coverage_report.py` | PARTIAL |
| CSV ingestion of AI-filled templates | `csv_store.py` + `schemas.py` (18 schemas); **no empty template/ZIP package exchange** | PARTIAL |
| Evidence & verification engine | `observation_contract.py`, `field_provenance.py`, `source_lineage.py`, `completion_evidence.py`, `quarantine.py`, `promotion.py` | EXISTS (stricter than blueprint) |
| Canonical football database | Versioned CSV datasets; ADR-001 keeps canonical in CSV | EXISTS (CSV, not SQL canonical) |
| Prediction-ready gate | `prediction_readiness.py` capability tiers + v3 coverage blocks + app gates | EXISTS (tiered, not per-model registry) |
| `data_evidence.csv` | `source_observations` + `completion_candidates.quoted_evidence` + `fixture_field_provenance` | EXISTS (different shape) |
| Universal observation schema | `observation_contract.py` (`provider-observation-v1`) + `source_observations` | EXISTS |
| `ande_*` database tables | No such tables. Canonical stays CSV; PostgreSQL is an operational store only (ADR-001, pending) | DIVERGENT |
| Completion task queue | `completion_queue.py` (content-addressed JSON, not CSV) | EXISTS |
| Derived data engine | `derived.py` (standings + team performance) | EXISTS |
| Model router (Gemini / Cloudflare / Kilo / OpenRouter) | `gemini_model_router.py`; free fallbacks in `EVIDENCE_FIRST_COMPLETION.md` | EXISTS |
| Batch lifecycle | No `batch_id` / submission manifest / lifecycle | ABSENT |
| Manual CSV upload → fill → re-import | No export/import package cycle | ABSENT |
| Phone-first control centre | Not in the engine; the prediction app has Streamlit pages | ABSENT (engine) |

---

## 5. The evidence-safety comparison (critical)

The blueprint proposes that AI "fills CSVs" with `source_url` and `quoted_evidence` values of its own choosing. The current system **forbids** that.

`docs/EVIDENCE_FIRST_COMPLETION.md` states the rule:

> "The model is never allowed to return its own URL or quote. A returned `source_url` or `quoted_evidence` that differs from the supplied evidence is rejected."

Instead, `discover-evidence` fetches pages from registered official sources, extracts quotable passages, and assigns each an `evidence_id`. The model may only return an `evidence_id` from that supplied list plus a value. Deterministic code then checks the evidence ID, URL, quote, field domain, lifecycle vocabulary and conflict adjudication.

`completion_evidence.py` enforces: HTTPS + allowlisted host, non-empty quote that contains the proposed value, timezone-aware `retrieved_at_utc`, and ACCEPT / REJECT / ABSTAIN classification without calling a provider.

**Consequence:** a manual CSV exchange where ChatGPT writes arbitrary URLs and quotes would be a *regression* in evidence integrity relative to the current pipeline. Any manual path must reuse the `evidence_id`-selection rule.

---

## 6. Genuine gaps (the only things worth building)

These are the places where the blueprint adds real value the repository does not already have.

### G1 — Manual CSV batch exchange (ABSENT)

There is no empty-template package, no `manifest.json`, no `submission_manifest.csv`, no ZIP round-trip, and no batch lifecycle. The completion queue is JSON; candidates are a CSV overlay plus a JSON artifact.

Evidence: `grep -rniE 'batch_id|submission_manifest|zipfile' src/` finds only provider-archive readers (`three_source_fixture_reconciliation.py`, `xgtables_understat_file_audit.py`), not an AI exchange.

This is the blueprint's most useful new idea, because it lets a human-operated AI (ChatGPT) work without CI credentials.

### G2 — Per-model readiness requirement registry (PARTIAL)

Readiness is already tiered (`prediction_readiness.py`): `BLOCKED` → `SCHEDULE_CONFIRMED` → `OUTCOME_PREDICTION_READY` → `EXACT_TIME_READY`, with `DEFAULT_MIN_HISTORICAL_MATCHES = 10` and 24-hour freshness. The v3 contract adds per-block coverage (`recent_matches`, `venue_matches`, `rated_opponents`, `availability`, `tactics`) as `full` / `limited` / `insufficient`. The app has `standard_prediction_gate.py` and `model_component_readiness`.

What is missing is a single declared contract mapping each prediction market (outcome, over/under, BTTS, corners, cards) to mandatory vs optional fields, so readiness can be evaluated per model rather than per capability tier.

### G3 — Field-level coverage split (PARTIAL)

`coverage.py` reports dataset presence and a 21-day freshness window, but not the blueprint's four-way split: raw / verified / fresh / model-eligible. `target_coverage.py` reports configured vs observed coverage per competition.

### G4 — Player / lineup / injury canonical datasets (PARTIAL)

`coverage.py` expects 16 datasets. Ten of them have **no canonical CSV schema**:

`goalgetters`, `goals`, `group_standings`, `injuries`, `lineups`, `match_details`, `matchdays`, `player_statistics`, `result_types`, `suspensions`.

`players` and `availability` are now canonical schemas. Roster normalization is implemented in `espn_rosters.py`; availability evidence validation is implemented in `completion_evidence.py`. The ten datasets listed above are still absent. This remains a *coverage* problem, not an architecture problem.

### G5 — Relational evidence store (PARTIAL)

Evidence lives in CSV overlays and JSON artifacts. ADR-001 defines a PostgreSQL **operational** store that explicitly must **not** hold canonical fixtures/results/statistics. The blueprint's `ande_observations`/`ande_evidence`/`ande_conflicts` tables therefore conflict with an accepted decision and should not be built without a new ADR.

### G6 — Documentation consolidation (ABSENT as a single source of truth)

The repository has 443 Markdown files and overlapping concepts (`completion_candidates`, `source_observations`, `fixture_field_provenance`, `completion_evidence`). The ANDE naming in the blueprint duplicates existing names. A glossary and a single architecture map are warranted; a rename is not.

---

## 7. Risks of the proposed complete overhaul

| Risk | Evidence |
| --- | --- |
| Deletes 2,189 passing tests and working evidence gates | Full suite run locally |
| Weakens evidence integrity (AI-supplied URLs/quotes) | `docs/EVIDENCE_FIRST_COMPLETION.md` forbids this today |
| Violates ADR-001 (canonical must stay CSV) | `docs/architecture/ADR-001-postgresql-operational-store.md` |
| Risks scope creep beyond the 2-season window | `config/project_scope.json` (`maximum_active_seasons: 2`) |
| Duplicates existing systems, which the project explicitly prohibits | `docs/AI_ASSISTANT_RESPONSIBILITIES.md` ("prevent ... duplicated systems") |
| Re-introduces paid routes the zero-cost policy excludes | `EVIDENCE_FIRST_COMPLETION.md` zero-cost section |

---

## 8. Verdict

- **Option C (hybrid AI provider):** correct, and already partly live.
- **"Complete overhaul of the acquisition and completion architecture":** not justified. It would remove stricter, tested safeguards.
- **Corrected direction:** keep the database and evidence infrastructure; add the manual CSV exchange (G1) as an adapter over the existing queue/evidence/promotion pipeline; add a per-model readiness registry (G2) over the existing tiers; add the field-level coverage split (G3); treat player/lineup/injury datasets (G4) as coverage work gated on a model requirement; do not build `ande_*` canonical tables (G5) without a new ADR.

If the owner still wants the full overhaul after reading this audit, the audit remains valid as the migration baseline, but the evidence-integrity and ADR-001 conflicts must be resolved first.
