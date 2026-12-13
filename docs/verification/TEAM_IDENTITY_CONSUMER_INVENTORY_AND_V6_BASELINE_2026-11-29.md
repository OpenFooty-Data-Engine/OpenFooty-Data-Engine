# Team identity consumer inventory and schema-v6 compatibility baseline

**Date:** 29 November 2026  
**Tracking issue:** [#960 — provider-neutral canonical team identity registry](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/960)  
**Baseline commit:** `44218f265d2ad94cffb4b6d8b8b0a5aa3b1ae003`  
**Scope:** static repository inspection and offline test hardening only

## 1. Executive result

The identity migration is a cross-cutting data-contract change, not a replacement of one team table. Team IDs currently serve as:

- source-native observation identifiers;
- engine schema-v6 normalized join keys;
- fixture-side references and historical feature join keys;
- app database primary/foreign keys and Sportmonks-backed compatibility IDs;
- provider-link targets in the app's existing crosswalk;
- fixture/team-profile equality keys in OpenFooty v1 responses.

These namespaces are not interchangeable. The engine canonical UUID registry must be additive and engine-owned. Existing v6 IDs, app database IDs, provider-native IDs, and all retained raw observations must remain intact during the first migration.

## 2. Identity namespaces found

| Namespace | Current representation | Meaning / treatment |
|---|---|---|
| Engine v6 OpenFootball team key | `openfootball:team:<20-hex-digest>` | Legacy source-derived ID. Generated from country + exact source team name after trim/casefold. Preserve unchanged. |
| Other source-native team IDs | Provider values, often stringified | Observation or source-specific ID. Preserve with explicit `source_id`/provider namespace; never assume global uniqueness. |
| Engine v6 normalized `team_id` | `teams.csv.team_id` | Existing shared-store natural key. Its meaning varies by source adapter; it is not a provider-neutral canonical ID. |
| App database team ID | `football_teams.team_id`, currently `sportmonks:<id>` on the primary import path | Existing app canonical/compatibility key. Preserve until a separately approved app migration. |
| App provider-link target | `provider_entity_links.canonical_entity_id` | Currently points to an existing app entity key. A field name containing “canonical” does not make it equivalent to a future engine UUID. |
| Proposed engine canonical team ID | Opaque, persisted UUID | New engine-owned identity anchor. Not implemented yet. |

## 3. Engine consumer inventory

### A. Schema, ingestion, persistence and promotion

| File | Role | Migration classification |
|---|---|---|
| `src/openfooty/schemas.py` | Schema v6 headers for `teams`, `team_aliases`, `fixtures`, `standings`, `team_performance`, `match_statistics` | **Frozen v6 contract.** New canonical datasets/columns require an explicit schema version. |
| `src/openfooty/adapters/openfootball.py` | Generates name-derived legacy team IDs and writes fixture home/away references | **Legacy source ID producer.** Do not change output IDs in the registry migration. |
| `src/openfooty/adapters/openligadb.py` | Maps source match team IDs into provider observations/fixture-shaped records | **Source-native identity producer.** Must retain provider scope and raw observation evidence. |
| `src/openfooty/adapters/espn.py` | Uses ESPN team IDs in fixture observations | **Source-native identity producer.** No cross-provider identity implied. |
| `src/openfooty/csv_store.py` | Enforces exact schema headers, dataset writes and transaction recovery | **Schema enforcement boundary.** Additive registry must use explicit new datasets/versioning; do not silently extend v6 files. |
| `src/openfooty/promotion.py` | Uses `teams.team_id` as the team natural key and rejects conflicting replacement rows | **Legacy key/write boundary.** Keep the v6 natural key until a separate migration. |
| `src/openfooty/audit.py` | Validates unique team IDs and fixture references to the teams set | **Legacy referential-integrity gate.** Preserve and add separate canonical validation. |
| `src/openfooty/prediction_canonical_snapshot.py` | Requires unique `teams.csv.team_id` and fixture home/away IDs to exist in that set | **v6 snapshot gate.** Do not repurpose its current IDs as UUIDs. |

### B. Derived datasets and model-feature consumers

| File | Role | Migration classification |
|---|---|---|
| `src/openfooty/derived.py` | Joins fixtures, results, statistics and teams to derive standings/performance | **Legacy ID join.** Any canonical projection must resolve explicitly before joining. |
| `src/openfooty/coverage.py` | Counts team coverage by fixture participation | **Legacy ID join.** Keep current counts stable. |
| `src/openfooty/temporal_features.py` | Builds team history and pre-match features from home/away IDs | **Legacy feature key.** Canonical IDs must not be mixed into existing history rows. |
| `src/openfooty/strength_of_schedule.py` | Resolves opponents from fixture home/away IDs | **Legacy feature key.** Must consume one declared namespace per dataset. |
| `src/openfooty/tactical_features.py` | Joins team sheets/events/metrics by match and team ID | **Source-scoped feature key.** Require explicit source-to-canonical mapping before any cross-source aggregation. |
| `src/openfooty/fpl_pre_match_availability.py` | Joins FPL team IDs to target fixture sides | **Separate FPL source namespace.** Do not equate FPL team IDs with club IDs. |
| `src/openfooty/model_feature_record.py` | Checks home/away identity parity across feature components | **Strict join/readiness gate.** Preserve exact identity parity and add namespace checks in a future contract. |
| `src/openfooty/prediction_data_adapter.py` | Builds team profiles from team IDs, past fixtures and statistics | **v6 prediction projection.** Resolve through a reviewed mapping only; no fuzzy fallback. |
| `src/openfooty/evaluation.py` | Validates prediction fixture sides and IDs | **Prediction/evaluation identity contract.** Historical ledger IDs must remain stable. |
| `src/openfooty/prediction_fixture_catalogue.py` | Resolves fixture display names from teams.csv IDs | **v6 read-only catalogue.** Preserve its current output until a versioned response is introduced. |

### C. Reconciliation, diagnostics and identity review

Additional Python consumers found in code search and targeted inspection:

- `src/openfooty/openfootball_snapshot_diff.py`, `src/openfooty/openligadb_snapshot_diff.py`, `src/openfooty/fixture_artifact_reconciliation.py`, `src/openfooty/three_source_fixture_reconciliation.py`, `src/openfooty/layer4_artifact_reconciliation.py`: compare fixture sides and source records; these are source/legacy identity comparisons, not canonical decisions.
- `src/openfooty/elevenfooty_archive.py`, `src/openfooty/stratified_fixture_sample.py`, `src/openfooty/cross_source_audit.py`, `src/openfooty/provider_artifact_reconciliation.py`: archive/sample/reconcile team IDs in the context of their source datasets.
- `src/openfooty/identity_resolution.py`, `src/openfooty/api_ninjas_identity_queue.py`, `src/openfooty/openligadb_team_id_provenance.py`: identity candidate/evidence tooling. Candidate output is not an approved registry link.
- `data/identity/team_aliases_2026-27.json` and the API Ninjas identity queue are review evidence only. They do not supply approved canonical UUIDs.

The code-search scope also returned team-ID references in scripts, test modules, source-specific probes and diagnostics. Those are included in the migration test/consumer review; their appearance in search is not evidence that they should be rewritten.

## 4. Prediction-app consumer inventory

### A. Current app database identity

| File | Role | Migration classification |
|---|---|---|
| `football_repository.py` | Creates `football_teams.team_id`, fixture `home_team_id/away_team_id`, statistics `team_id`; primary Sportmonks import creates `sportmonks:<provider id>` and provider links | **App legacy database namespace.** Keep current PK/FK values. |
| `canonical_repository.py` | Resolves approved provider links to an existing app entity and approval record | **App compatibility resolver.** Must not become a second writable canonical registry. |
| `provider_entity_crosswalk.py` | Generates candidates and persists explicitly approved app links | **App-side legacy crosswalk workflow.** Candidate generation may remain; final authority moves to engine. |
| `free_fixture_canonical_promotion.py` | Promotes staged fixtures only when competition, season and team links target existing app entities; current guard requires Sportmonks-backed targets | **Production compatibility gate.** Do not relax as part of engine registry work. |
| `provider_neutral_repository.py` | Reads/normalizes source IDs and reports provider namespace status | **Read-only source identity view.** Not the engine canonical registry. |
| `provider_neutral_profiles.py` | Builds team profiles by fixture-side/team ID equality | **Existing app profile join.** Must receive one declared ID namespace throughout each payload. |

Other app files with identity consumers include `engine.py`, `sportmonks.py`, `prediction_readiness.py`, `prediction_input_quality.py`, `temporary_fixture_store.py`, `free_fixture_adapters.py`, `free_fixture_result_sync.py`, `openscores_normalizer.py`, `openscores_observation_store.py`, `provider_corroboration.py`, `competition_readiness_live_audit.py`, `sportmonks_layer2.py`, and `livescore_layer2.py`. They operate on provider IDs, existing app IDs, or fixture-side IDs according to their source and workflow; they are not authorized to mint engine canonical IDs.

### B. App/engine contract boundary

- `contracts/fixture-catalogue-response.v1.schema.json` exposes `home_team_id` and `away_team_id` as strings but does not declare an identity namespace.
- `contracts/prediction-data-response.v1.schema.json` likewise exposes fixture-side IDs and team-profile `team_id` strings without an identity namespace.
- `openfooty_contract.py` enforces that the home/away profile IDs exactly equal the corresponding fixture IDs. This is useful fail-closed parity but cannot detect a namespace mismatch if IDs are mixed before serialization.
- The v1 contracts must remain unchanged. A future version should include a required identity namespace and registry version, and reject fixture/profile ID mismatches or unresolved mappings.

### C. Direct model path

The app's live prediction path still contains direct provider-facing ID use. `prediction_readiness.py` accepts integer Sportmonks team IDs, while the database repository stores namespaced IDs on its persistence path. Do not infer that the app's existing provider-neutral inspection layer has replaced this production path.

## 5. Compatibility baseline locked in this change

New offline tests in `tests/test_team_identity_v6_compatibility.py` freeze:

1. `SCHEMA_VERSION == "6"`.
2. Exact v6 column tuples for `teams`, `team_aliases`, `fixtures`, `standings`, `team_performance`, and `match_statistics`.
3. OpenFootball's existing deterministic, source-name-scoped legacy ID behavior.
4. Every emitted OpenFootball fixture home/away ID resolves to a row in the same legacy teams dataset.
5. The v6 CSV reader rejects an unversioned `canonical_team_id` column instead of silently accepting schema drift.

Existing regression tests remain part of the baseline:

- `tests/test_schemas.py`
- `tests/test_openfootball_adapter.py`
- `tests/test_csv_store.py` (including the explicit v5-to-v6 derived-observation migration)
- `tests/test_prediction_canonical_snapshot.py`
- `tests/test_prediction_fixture_catalogue.py`
- `tests/test_derived.py`, `tests/test_coverage.py`
- `tests/test_temporal_features.py`, `tests/test_strength_of_schedule.py`
- `tests/test_prediction_data_adapter.py`, `tests/test_model_feature_record.py`
- `tests/test_identity_resolution.py`, `tests/test_team_alias_register.py`

App-side regression boundaries to preserve in its own CI include:

- `test_football_repository_import.py`
- `test_canonical_repository.py`
- `test_provider_entity_crosswalk.py`
- `test_free_fixture_canonical_promotion.py`
- `test_openfooty_contract.py`
- `test_provider_neutral_repository.py`
- `test_provider_neutral_profiles.py`

## 6. Migration rules

1. Never rewrite v6 `team_id`, fixture home/away IDs, results, feature rows, archived artifacts or prediction ledger references.
2. Never join IDs across providers solely because the strings or normalized names match.
3. Source-native keys must include a source namespace and, where required, competition/season scope.
4. Canonical UUIDs are persisted registry values, not name hashes or provider IDs.
5. Canonical source links, aliases and competition-season memberships are separate, evidence-backed records.
6. The app consumes engine-approved canonical IDs read-only. Its existing Sportmonks-backed IDs require an explicit, audited bridge if retained.
7. v1 OpenFooty contracts and current production prediction routes remain unchanged until a future versioned contract and parity test are approved.
8. Missing, duplicate, conflicting or ambiguous mappings fail closed. Do not impute, fuzzy-resolve, or silently fall back across namespaces.

## 7. Explicitly not done

This audit does not modify any production data, schema-v6 file, adapter output, app database, provider link, alias decision, API Ninjas candidate, model feature, prediction, ledger, or workflow schedule. It makes no provider requests. It does not establish that every code-search result is an active production consumer; tests, diagnostics, scripts and source-specific evidence were classified separately from the direct data path.

## 8. Next implementation gate

With the compatibility boundary documented and locked by tests, the next PR may add **new, versioned canonical registry schemas and validators only**. It should not seed the 156 OpenFootball teams, create cross-provider links, alter fixture outputs, or integrate the app. Those are later offline/reviewed steps after schema validation and migration tests pass.
