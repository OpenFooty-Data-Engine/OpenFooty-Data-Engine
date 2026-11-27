# OpenFooty-Data-Engine — revised priorities, 27 November 2026

## ESPN source replacement and collection reliability

- The seven-competition ESPN quarantine adapter already includes Bundesliga `ger.1` and UEFA Champions League `uefa.champions`. Official published-sample checks total 57/57 ordered pairings and 57/57 kickoff instants; Bundesliga 8/8 and UCL 9/9. These are bounded samples, not full-season or lifecycle qualification.
- Natural ESPN run [#45704665610](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45704665610) succeeded on Blacksmith with 49 requests, 72 fixtures and 72 unique event IDs. Its previous snapshot was five competitions, so the reported diff is cross-scope and is not accepted as a seven-competition baseline. The next natural run after the scope-aware fix must compare like-for-like seven-competition snapshots.
- The workflow artifact is retained for 90 days. Append-only publication to `diagnostics-reports` and robust lookup of the previous attempt-suffixed artifact are pending PR review/merge and later natural-run verification.
- Open-matchday is owner-directed `HELD` / switch `OFF`; no fixture CSV calls. Preserve retained snapshots and overlays; do not revisit Issue #115.
- Blacksmith has been observed on the natural ESPN runner, but the remaining Free quota is not visible from GitHub and requires dashboard confirmation. No paid CI plan, overage, upgrade or GitHub billing-zero claim is made.

## Latest verified snapshot

Scheduled qualification run: [#45939359065](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45939359065), artifact `15172465291`, retrieved 27 November 2026.

- DataSportsAPI: 45 requests, 8,274 provider records, 64 future target observations.
- Highlightly: 40 requests, 3,650 provider records, 150 future target observations; the run stopped at HTTP 429 without retry.
- football-data.org: 3 requests, 189 provider records, 90 future target observations.
- Total future target observations: **304**. These are provider observations, not unique fixtures.
- Strict reconciliation: 277 identity/time groups; 25 cross-provider groups; 252 source-only groups; zero kickoff conflicts.
- Competition activity: 14/20 target competitions had target observations; four had no target observations in this run window (UEFA Champions League, Europa League, Conference League and Türkiye Süper Lig); FIFA World Cup had no upcoming fixtures in the window; AFCON awaited the final draw/match schedule.

## Completed evidence milestones

### 1. Official fixture identity review — merged PR #784

- Official fixture register: **122** season-scoped event contexts, **255** provider observations and **363** provider-team aliases.
- Candidate review: **93** unique pairs across **68** official event contexts.
- The latest run contained 81 pair rows: 56 overlapped the previous review; 25 were new. All 25 new pairs received official context checks.
- Zero pending candidate pairs; zero automatic links; zero canonical team IDs assigned.
- This is evidence-only identity work, not automatic entity linking.

### 2. Official completed-result validation — merged PR #786

- Stratified sample: **30 completed fixtures for DataSportsAPI** and **30 for Highlightly**, across nine competitions.
- Official score agreement: 30/30 for each provider; 60 provider observations; zero score conflicts.
- The original 24-fixture audit is retained in run artifact 15172465291; the six-fixture expansion is stored in `data/verification/official_result_audit_expansion_datasports_highlightly_2026-11-27.json`.
- This is a sample, not a full provider accuracy audit and not evidence of upstream independence or data-use rights.

### 3. Activity-specific rights and lineage — merged PR #788

- Merged PR #788 adds the source activity matrix separating discovery, technical testing, existing quarantined observations, new collection/retention, canonical ingestion, analytics, redistribution and model use.
- DataSportsAPI: explicit public data-use terms not located in the reviewed official material.
- Highlightly: terms permit storage/transfer/distribution for applications but restrict API-access resale/proxying and systematic extraction of a substantial database to create a competing service; free/Basic plan terms need confirmation.
- football-data.org: published terms limit an API key to one application, require attribution and describe deletion/restrictions after cancellation; long-term archival and model-use rights remain unclear.
- Per-record/per-field upstream lineage remains NOT_ESTABLISHED for all three.
- Existing observations remain quarantined. The rights review does not alter the already-configured daily scheduled workflow; no additional manual/ad hoc calls were made.

## Next priorities

1. **Resolve source rights and policy ambiguity.** Complete PR #788 checks; clarify the revised guideline's incomplete status definitions, redistribution scope, prediction/model-use gate and contradictory approval sentence. Do not promote any provider on score agreement alone.
2. **Specify and implement Layers 6–8 data contracts.** The new feature data quality specification defines standings/team performance, match statistics, player availability, freshness, provenance and missingness rules. It is not yet implementation or collection approval.
3. **Assess official sources for each feature type.** Verify access terms, update cadence, exact metric definitions, source timestamps, coverage and upstream lineage before collection.
4. **Measure 20-competition coverage using unique reconciled fixtures and field-level completeness.** Do not use provider row counts or an arbitrary minimum fixtures-per-day target as coverage evidence.
5. **Keep prediction gated.** No prediction-ready feature record is established by this work. Preserve all agreed weights; no missing-value imputation, silent window extension or weight renormalization.

## Layer status relevant to this update

| Layer | Current status |
|---|---|
| 6 — Standings and team performance | Not complete; data contract specified, implementation and rights-cleared validation pending |
| 7 — Match statistics | Not complete; field-level definitions and coverage controls specified, collection pending |
| 8 — Player information | Not complete; official status and identity requirements specified, collection pending |
| 9 — Identity and verification | Partial; 122 official event contexts, no automatic canonical links |
| 10 — Automated collection | Daily scheduled qualification exists; source rights remain an open gate |
| 11 — Diagnostics and reporting | Active; scheduled reports and provenance artifacts are generated |
| 12 — Production readiness | Not complete; rights, lineage, coverage and feature-readiness gates remain |

No source promotion, canonical ingestion, model training, prediction activation or model-weight changes are authorized by these milestones.
