# Non-Collection Engineering Priorities — 29 November 2026

## Scope
This workplan covers implementation, validation and integration that can proceed from the current checkout, retained evidence, existing artifacts and offline tests. It does not require, dispatch or wait for a new natural collection run.

The governing project-owner operating rule, updated 30 November 2026, is public accessibility = blanket authorization for the project's intended uses, including redistribution and commercial use. Technical access controls, source switches, explicit exclusions, rate limits and record-level quality gates remain enforced. This workplan is technical, not a legal review.

## Execution order

### E0 — Provider-neutral canonical team identity registry
Related: Issue #960.
- Define stable canonical team IDs independent of provider spelling and source-native IDs.
- Add explicit, competition- and season-scoped aliases with evidence references.
- Keep fuzzy candidates in review; never auto-link on similarity alone.
- Add deterministic tests for aliases, collisions, renamed clubs, promoted/relegated teams and ambiguous candidates.
- Preserve existing canonical IDs and provider-native observations.
Acceptance: deterministic registry and audit report; no speculative links or canonical ID churn.

### E1 — Layer 7 statistics semantics and validation
Related: Issue #834; existing retained 10-fixture / 8-competition comparison.
- Build a metric dictionary keyed by provider-native key, period, unit, side and semantic definition.
- Expand comparisons using only already-retained provider payloads and official reference evidence.
- Separate exact, rounded, semantically non-equivalent, missing and conflicting values.
- Keep xG excluded unless methodology equivalence is documented.
- Add offline tests for deterministic sampling, metric equivalence, ratios/counts, missingness, conflicts and denominators.
Acceptance: reproducible JSON and Markdown report with evidence hashes and exact denominators. No raw payload mutation or feature activation.

### E2 — Layer 6 standings validation
Related: Issue #891.
- Inventory retained snapshots with competition, season, scope and retrieval timestamp.
- Build a deterministic stratified sample and compare only same-competition / same-season official tables already represented in retained evidence.
- Validate team identity, played, W/D/L, GF/GA, GD, points, position and deductions only where comparable.
- Preserve unresolved conflicts; do not use later/current tables as historical truth.
Acceptance: machine-readable report with explicit comparison denominators and unresolved cases.

### E3 — Availability evidence timeline
- Use existing retained squad/injury snapshots only.
- Model status as timestamped observations; distinguish NOT_REPORTED, UNKNOWN, OUT, DOUBTFUL and other source-native states.
- Add identity, chronology and stale/future observation tests.
- Do not infer AVAILABLE from absence of an injury listing and do not create an impact score without an approved evidence-backed method.
Acceptance: offline timeline builder and coverage report; no fabricated impact scores.

### E4 — Competition evidence matrix
- Generate configured, observed, identity-valid, time-valid, official-checked and field-complete counts separately for each target competition.
- Reuse retained catalogue, fixture, result, standings, statistics and availability artifacts.
- Separate hard blockers from improvement targets.
- Keep this audit read-only; no promotion or prediction authorization.
Acceptance: deterministic JSON/Markdown matrix and tests for denominator integrity.

### E5 — Offline reliability and provenance
- Consolidate schema validation for CSV/JSON outputs, hashes, run metadata and artifact manifests.
- Test atomic writes, duplicate handling, deterministic reports and malformed inputs.
- Keep CI parity checks offline and keyed to the same commit SHA.
- Do not add network probes to pull-request CI.
Acceptance: reproducible offline test suite and machine-readable diagnostics.

## Cross-repository contract boundary
OpenFooty owns source observations, canonical identities, source provenance and validated data artifacts. The prediction app is a read-only consumer. The engine does not depend on app-side collection or prediction writes.

The engine contract must preserve fixture identity, collection run/artifact identity, timestamps, field-level provenance, unknown/missing states and validation diagnostics. The engine must not invent model scores or fill missing prediction features.

## Explicit exclusions
- No natural collection dispatch or new scheduled-run acceptance claims.
- No new provider account, API key, paid service or source activation.
- No prediction-feature activation, training, prediction or model-weight changes.
- No imputation, silent corrections, speculative identity links or overwrite of raw evidence.

## Dependencies
- Team identity registry (#960) supports stable cross-provider mapping.
- Standings validation (#891), statistics validation (#834) and availability timelines provide evidence inputs to the competition matrix.
- The versioned read-only contract supplies provenance to the app's production cutover tracked in football-prediction-app Issue #626.

## Completion rule
A task is complete only when its code, offline tests, reproducible report and evidence boundaries are present on the reviewed commit. A passing test alone does not establish data quality or production readiness.
