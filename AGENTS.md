# OpenFooty agent operating contract

## Non-negotiable architecture

**ChatGPT → Neon Official Storage → Prediction App.**

- ChatGPT researches, prepares and populates football data.
- Neon is the single official store for fixtures, results, statistics, standings, tactics, availability, evidence and corrections.
- The prediction app is a read-only consumer of Neon prediction views.
- Do not create a second database, CSV source of truth, provider collection platform, or extra agent/orchestration layer.

## Do not introduce

- source/provider eligibility, approval, qualification or allowlist frameworks;
- provider-specific model-use gates or source-control policy layers;
- separate collection-run, diagnostic-report or backup-metadata databases;
- scheduled provider collection farms or paid sports API dependencies;
- new staging/approval systems when the existing Neon ingestion path is sufficient.

A source URL and observation context are useful provenance. They are not a separate source-approval process.

## Data integrity

- Research the actual fact before writing it. Never fabricate scores, kickoff times, statistics, identities or tactical claims.
- Preserve source URLs, observation timestamps and original evidence when available.
- Keep missing values missing; never turn unknown into zero.
- Preserve conflicting observations. Do not average conflicting values or select a winner without factual support.
- Preserve superseded/rejected history; do not delete canonical history to hide a correction.
- Only accepted, non-superseded results and prediction-qualified statistics should reach prediction views.
- Verify that the prediction views exclude provisional, rejected, superseded and unresolved conflicting data.

## Neon working branch

- Active project: `red-pond-93820022`
- Active branch: `rebuild-schema-dev`
- Schema: `openfooty`

Inspect the target branch before changing it. Do not switch to `main`, change the default branch, or overwrite another branch without explicit direction. Avoid destructive changes to canonical data. Schema cleanup must be represented by a migration.

## Development commands

- Tests: `python -m pytest -q`
- Compile changed Python files: `python -m py_compile <files>`
- CLI help: `PYTHONPATH=src python -m openfooty.cli --help`

Keep changes narrow. Update tests and documentation when behavior changes. Do not report completion until the database state and relevant tests have been checked.
