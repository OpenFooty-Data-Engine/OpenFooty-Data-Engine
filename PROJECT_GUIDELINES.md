# OpenFooty Data Engine — Project Guidelines

## 1. Mission and architecture

The complete operating flow is:

**ChatGPT → Neon Official Storage → Prediction App**

- ChatGPT researches and populates football data.
- Neon stores the canonical data, evidence and corrections.
- The Football Prediction App reads the data from Neon through read-only prediction views.

There is no separate collection platform or second canonical store. Keep the implementation simple and do not introduce additional layers.

## 2. Responsibilities

### ChatGPT
Research and prepare:
- competitions, seasons, teams and identities;
- current and historical fixtures within the active season scope;
- final scores and result details;
- team and player statistics;
- standings and team performance;
- tactical assessments and team profiles;
- player availability where factual information is available.

Use reliable public information and preserve source URLs, dates and excerpts where available. Missing facts remain missing. Do not invent or infer unsupported values.

### Neon
Neon is the official source of truth. Store canonical records and their evidence together. Preserve corrections, superseded observations and unresolved conflicts. The existing ingestion and prediction views are sufficient; do not add another approval or orchestration layer.

### Prediction App
The app reads from the existing `openfooty.v_prediction_*` views using a read-only database role. It does not collect, approve, reconcile or write canonical data.

## 3. Data scope

The active season scope is:
- the current season; and
- the immediately preceding season.

Do not expand active collection into older seasons without a direct owner decision. The existing last-ten-match form rule remains: latest five matches carry 60% of the form rating and the preceding five carry 40%.

Target competitions include the major domestic leagues and UEFA competitions already represented in the Neon competition catalogue. Do not create a new competition registry outside Neon.

## 4. Data integrity

1. Never fabricate missing data.
2. Preserve zero as a real value; distinguish it from null or missing.
3. Preserve source evidence and observation context where available.
4. Do not overwrite conflicting observations without retaining the original.
5. Do not automatically resolve ambiguous team or fixture identities.
6. Do not average provider-specific statistics whose definitions or models differ.
7. Keep unresolved result and statistic observations out of prediction inputs.
8. Keep accepted, rejected, provisional and superseded records distinguishable.
9. Confirm that prediction views expose only accepted, non-superseded and otherwise qualified data.

A source URL is provenance. It is not a source-eligibility approval or model-use permission gate.

## 5. Explicitly excluded architecture

Do not create or restore:
- source-model eligibility tables or provider approval frameworks;
- provider allowlists, qualification matrices or model-use switches;
- a separate operational PostgreSQL database;
- collection-run, diagnostic-report or backup-archive registries outside the canonical store;
- CSV as a second canonical data store;
- scheduled provider collection or provider-orchestration systems;
- paid API dependencies or additional autonomous-agent layers.

The retired operational metadata tables and source eligibility table are removed by migration 033.

## 6. Security and delivery

- Never commit credentials, connection strings, API keys or tokens.
- Keep the prediction app's Neon access read-only.
- Inspect the target branch before making changes.
- Do not change the default branch or production connection without explicit direction.
- Keep migrations and tests aligned with the actual Neon schema.
- Report verified database counts and unresolved work honestly.
