# Engine Result Matching and Learning Boundary Audit

**Audit date:** 2026-12-05  
**Scope:** Engine-side result retention and canonical fixture identity, plus the boundary to the app's forecast ledger, result verification and learning pipeline.  
**Decision:** BLOCKED — provider-native result observations can be retained, but the Engine has not assigned canonical fixture IDs or approved source-to-canonical links for the current candidate set. The app has downstream ledger/evaluation/learning code, but it cannot yet consume an OpenFooty canonical fixture end-to-end.

## Executive summary

The earlier draft incorrectly treated prediction storage, evaluation and learning as missing Engine features. They are app responsibilities by design. The Engine is the upstream fixture/result evidence producer; it should not own the app's forecast ledger or production model training.

The actual Engine-side blocker is canonical identity: the current fixture catalogue has candidate rows but no approved canonical fixture IDs or provider-to-canonical mappings. The app has a generic forecast ledger, provider-specific final-result verification, evaluation and offline learning dataset code. However, the current app ledger/result path does not yet preserve a validated link between the Engine canonical fixture ID and the provider-native fixture ID used to retrieve the final result.

## 1. Engine result-retention scope

- `config/project_scope.json` includes completed fixtures and results in the current-season and immediately preceding-season collection rules. This defines intended retention scope; it is not evidence that every candidate has complete result data.
- `PROJECT_GUIDELINES.md` requires collection of completed results and historical match data where available, retaining source-native identifiers and original evidence.
- `PROGRESS_TRACKER.md` (2 December 2026 entry) records a retained-artifact review of 2,916 fixture rows across eight competitions. These are fixture-catalogue rows, not 2,916 verified historical results.
- The retained Layer 9/fixture review evidence records 380 cross-source fixture candidates, 329 exact-UTC candidate pairs and 51 kickoff conflicts. Exact-time pairing is candidate evidence only; it does not assign a canonical fixture ID or prove source identity.

## 2. Canonical fixture and result identity are not yet established

The current retained readiness evidence reports:

- Eight competition-season catalogue rows, with zero prediction-ready rows.
- 156 canonical team profile records, 138 review-complete and 18 pending review.
- Zero approved provider API links in the Engine identity registry readiness report.
- Zero canonical fixture IDs assigned to the current candidate fixture set.
- The candidate rows remain `selection_ready=false`; source-native team/fixture identities and kickoff evidence have not all passed the canonical approval gates.

Relevant evidence includes:

- `diagnostics/competition_season_scope_catalogue_2026-12-01.json`
- `diagnostics/identity_review_progress_2026-12-02.json`
- `docs/verification/ENGINE_IDENTITY_REGISTRY_READINESS.json`
- `PROGRESS_TRACKER.md`, 2 December 2026 entry
- The retained fixture-history and exact-UTC candidate reports referenced by that tracker

The 329 exact-UTC candidate pairs are not 329 approved canonical fixtures. The 51 kickoff conflicts remain unresolved. A provider-native result cannot be safely linked to an app forecast until the fixture's competition, season, home team, away team, kickoff and source identities have been reconciled and approved.

## 3. Engine/app responsibility boundary

### 3.1 Engine responsibility

The Engine owns upstream fixture and result observations, source provenance, canonical competition/season/team/fixture identity, and the versioned read-only consumer response. It does not own the app's prediction ledger, prediction evaluation or production model training.

- `src/openfooty/prediction_response_v2.py` builds the versioned fixture/data response and keeps model readiness separate from fixture identity/readiness.
- `src/openfooty/prediction_contract_v2.py` validates the Engine response contract.
- `src/openfooty/model_feature_record.py` builds pre-match evidence/features without scoring or predicting.
- The current Engine v2 producer remains fail-closed: model readiness is blocked, `approved_evidence_ref` is null and `prediction_action_ready` is false. It does not create app forecast records.

No Engine prediction-ledger or training path is missing; those are intentionally outside the Engine's upstream-producer role.

### 3.2 App responsibility and existing implementation

The app repository already contains downstream code:

- `prediction_storage.py`: PostgreSQL-compatible forecast-ledger persistence using a stable record ID and JSONB payload.
- `prediction_evaluation.py`: prediction-record construction, exact result verification and evaluation metrics.
- `prediction_results.py` and `sync_prediction_results.py`: Sportmonks completed-fixture result verification and updates.
- `free_fixture_result_sync.py`: provider-native final-result verification for OpenLigaDB, OpenFootball, Open Matchday, LiveScoreFootball, Bzzoiro, Highlightly and API Ninjas, with source metadata and entity-crosswalk checks.
- `engine.py::build_prediction_feature_snapshot`: versioned `prediction-features-v2` snapshots with target-fixture identity, team histories, observations and source provenance.
- `learning_dataset.py`: leakage-safe, chronological offline dataset construction.
- `learning_governance.py`: sample, performance, human-approval and rollback/monitoring gates.

These app modules implement generic downstream functions. Their existence does not prove that an OpenFooty canonical fixture can currently be stored, result-matched and admitted to learning.

## 4. Exact cross-repository result-identity gap

The app's current provider-native result verifiers expect a provider-scoped fixture identity, such as `openfootball:<provider_fixture_id>`, and source metadata that can be checked against the saved prediction.

The current OpenFooty integration has two concrete mismatches:

1. In `app.py`, the OpenFooty readiness gate can inspect `prediction_fixture.source_provider`, but the later `build_prediction_record` call sets `fixture_provider=(selected_fixture_provider or "sportmonks")`. The selected-provider variable is populated in the Sportmonks staging path; the ledger call does not use the same `prediction_fixture.source_provider` fallback.
2. The same record-construction call populates top-level `league_id`, `season_id`, `home_team_id` and `away_team_id` only in `sportmonks_mode`. The free-source result verifier uses those canonical IDs and provider entity crosswalks when they are present. The Engine canonical fixture ID and provider-native result fixture ID are not currently persisted as a validated, separate pair.

Additional downstream constraints:

- `free_fixture_result_sync.py` supports provider-native result providers, not `fixture_provider="openfooty"`.
- `prediction_evaluation.py::_verified_actual_score` accepts Sportmonks or the supported provider-native free sources, not an Engine-level `openfooty` fixture provider.
- `learning_dataset.py::SUPPORTED_LEARNING_FIXTURE_PROVIDERS` also excludes `openfooty`.

Do not simply add `openfooty` to a provider allow-list. The safe mapping must retain both the Engine canonical fixture identity and the exact source-provider fixture identity, then prove they refer to the same competition, season, teams and timezone-aware kickoff.

## 5. Current downstream learning evidence

The latest retained app learning-readiness report located in the repository is `football-prediction-app/reports/learning_readiness/archive/20261127T082907Z.json`, generated 2026-11-27. It reports 74 ledger records received, zero eligible records and zero unique verified fixtures. Exclusions include 33 missing feature snapshots, 33 missing or invalid result-verification timestamps, four predictions not captured before kickoff and four unsupported fixture providers.

This is a historical retained report, not a fresh live database query. It shows that the app's generic learning code exists but had no eligible verified sample in that audit.

## 6. Minimum safe end-to-end path

1. Complete Engine source-to-canonical competition, season, team and fixture identity approval for one real upcoming fixture. Preserve the exact source fixture IDs and source provenance.
2. Keep the Engine canonical fixture ID separate from every provider-native fixture/result ID.
3. Once a final result exists, retain the result observation with provider, provider fixture ID, canonical fixture ID, source URL/raw-evidence reference, retrieval timestamp, final-status evidence and unambiguous 90-minute score.
4. Update the app adapter/ledger to persist the Engine canonical fixture ID, canonical competition/season/team IDs and provider-native fixture/result identity as separate fields.
5. Require the app result verifier to resolve the provider-native result to that exact Engine canonical fixture and re-check sides, competition, season, kickoff and score semantics.
6. Only then allow the existing evaluation and learning-dataset code to consume the row. Keep the 30-match offline experiment gate and the stronger human-governed promotion gates; one match proves pipeline linkage, not model-training readiness.

## Conclusion

The Engine currently retains source evidence but has not completed canonical fixture identity approval for the candidate set. The app already implements a generic forecast ledger, result verification, evaluation and offline learning, but the OpenFooty canonical fixture identity is not yet linked to the provider-native result identity those app functions require. The Engine should remain the upstream evidence producer; the app should own prediction storage and learning. End-to-end readiness remains BLOCKED until the canonical identity and cross-repository result mapping are proven on one real fixture.
