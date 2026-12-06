# E2E readiness agent task hub — 2026-12-06

This document is a coordination record for bounded work. Each agent task must target only the named file(s), run focused tests, and report exact evidence. Failed tasks must be diagnosed and retried in smaller chunks; no task is complete without validated output.

## Guardrails
- One valid provider source is enough for fixture consideration; cross-source corroboration is optional.
- Provenance, canonical identity, competition/season, lifecycle, kickoff and freshness still require evidence.
- Never invent source payloads, mappings, feature values, scores or approvals.
- Preserve original model weights and 60/40 form split. No imputation or missing-weight renormalization.
- Keep the app picker read-only until prediction execution is independently validated.

## Task sequence
1. Layer 7 source-only audit/fix: `src/openfooty/layer7_metric_family_coverage.py`.
2. Layer 7 test-only regression additions: `tests/test_layer7_metric_family_coverage.py`.
3. Read-only retained evidence inventory: identify one single-source fixture with retained provenance and canonical identity.
4. Read-only feature-record assembler design: exact existing loaders, record keys, per-component validation and gaps.
5. Implement the smallest fixture-bound assembler only after tasks 3–4 establish sufficient retained evidence.
6. Add focused integration verification for provider record -> canonical fixture -> component evidence -> app readiness -> prediction/storage/result/learning boundaries.

Tasks 1–4 may run independently. Task 5 depends on 3–4. Task 6 depends on 5. Every task must state limitations and must not claim the full E2E milestone unless all stages are demonstrated with one real fixture.
