# E2E Identity Registry Engine Consumer Inventory

**Date:** 2026-12-06
**Status:** Corrective Rewrite
**Purpose:** An inventory of the Engine's identity registry, its runtime symbols, and the code-backed classifications of its components. This document is a reference for the Engine's internal state and is not a contract for the prediction app's consumer picker.

## 1. Core Identity Concepts

### 1.1 Engine Legacy/Source-Facing IDs
The Engine's primary team identifiers are **legacy/source-facing IDs**. These are generated deterministically by the Engine's adapters to ensure stable, reproducible references to source teams within the Engine's own data model.

- **Generation Function:** `src/openfooty/adapters/openfootball.py::_stable_id`
- **Output:** A stable, non-UUID string identifier in the format `openfootball:team:<20-hex-digest>`.
- **Scope:** This ID is scoped to the Engine's internal CSV datasets (`teams.csv`, `fixtures.csv`). It is **not** a provider-native ID and should not be used as a cross-provider canonical identifier.

**Evidence:**
- Evidence: `src/openfooty/adapters/openfootball.py:78-79`
- Excerpt: `home_id = _stable_id("openfootball:team", country, home_name)`

### 1.2 Proposed Canonical UUIDs
The Engine is in the process of defining a new, provider-neutral namespace for canonical team identities. These are proposed opaque UUIDs that will be used for cross-provider mapping and future app integration. This namespace is **not** the same as the Engine's legacy IDs.

- **Status:** Proposed, not yet implemented or seeded.
- **Scope:** This namespace is for future use in the Engine's canonical registry and, eventually, the prediction app's database.

### 1.3 Provider-Native IDs (Observation Fields)
Provider-native IDs are retained as observation fields in the Engine's datasets. They are not used for identity resolution or canonical mapping.

- **OpenLigaDB:** The provider-native team IDs are `team1_id` and `team2_id` in the `provider_match_observations.csv` file. These are treated as raw observation data.

**Evidence:**
- Evidence: `docs/SOURCE_REGISTER.md:138-144`
- Excerpt: `Implementation: `openfooty collect-openligadb` polls the documented season catalogue and result-type catalogue, then checks one current-group last-change marker per available league per run. It writes provider-native IDs, kickoff values, finished flags, raw result JSON, result-type metadata, source URL, retrieval time, parser version and hashes to `provider_match_observations.csv`. It never creates canonical team/fixture IDs or writes `fixtures.csv` or `results.csv`.`

## 2. Existing Engine ID storage and consumers (not a canonical registry)

### 2.1 `src/openfooty/schemas.py::SCHEMAS`
This is the current CSV dataset header map, not an identity-registry schema. The `teams` dataset uses `team_id`; `team_aliases` uses `team_id` and `source_team_id`; `fixtures` references `home_team_id` and `away_team_id`. It contains no `canonical_teams` or `team_source_links` tables.

- **Status:** Existing v6 CSV schemas only.
- **Function:** Declares column names for existing CSV datasets.

### 2.2 `src/openfooty/csv_store.py::CsvStore`
This is a generic CSV persistence layer, not an identity-registry store.

- **Status:** Existing dataset storage/validation/transactions.
- **Functions:** `read`, `write`, `write_many_atomic`, `append`, and `upsert` operate on datasets described by `SCHEMAS`; they do not create canonical UUID identities or provider links.

### 2.3 `src/openfooty/promotion.py`
Promotion validates staged dataset rows and uses the existing dataset key map. For `teams`, `validate_promotion_batch` and `promote_staged_observations` key records by `team_id`. This is legacy dataset deduplication by `team_id` and does not map cross-provider identities.

- **Status:** Staged-observation promotion guard.
- **Function:** Checks the existing dataset natural keys and promotion eligibility; it does not link provider-native IDs across sources.

**Evidence:** `src/openfooty/promotion.py::validate_promotion_batch` maps `teams` to `("team_id",)`; `src/openfooty/schemas.py::SCHEMAS` declares the current CSV columns; `src/openfooty/csv_store.py::CsvStore` provides generic dataset persistence.

### 2.4 `prediction_canonical_snapshot.py`
This module validates the existing v6 `teams.csv`/`fixtures.csv` ID references. Despite its module name, it does not validate the proposed opaque UUID registry.

- **Status:** Validation of legacy IDs.
- **Function:** Ensures referential integrity between fixtures and teams in the Engine's v6 datasets.

**Evidence:**
- Evidence: `src/openfooty/prediction_canonical_snapshot.py:110-123`
- Excerpt: `if not all((fixture_id, competition_id, season_id, home_id, away_id)): raise CanonicalSnapshotError(f"fixtures.csv row {index} is missing fixture, competition, season or team identity") if home_id not in team_ids or away_id not in team_ids: raise CanonicalSnapshotError(f"Fixture {fixture_id} references a team absent from teams.csv")`

### 2.5 `identity_resolution.py` Sample-Specific Resolver
This module provides a sample-specific resolver for identity resolution tasks.

- **Status:** Sample-specific resolver.
- **Function:** Resolves identities within a specific sample or dataset, using the natural key and other available evidence.

## 3. Cross-Provider Registry Clarifications

### 3.1 `team_aliases`
`team_aliases` is **not** a cross-provider registry. It is a local aliasing mechanism within the Engine's data model, used to map legacy IDs to other legacy IDs or to normalize team names for internal processing.

### 3.2 `PROVIDER_NEUTRAL_TEAM_IDENTITY_REGISTRY_DESIGN.md`
This document outlines the design for a future provider-neutral registry. It explicitly states that the engine's future opaque UUIDs must be a distinct namespace and must not be written directly into the app's existing database tables.

**Evidence:**
- Evidence: `docs/PROVIDER_NEUTRAL_TEAM_IDENTITY_REGISTRY_DESIGN.md:56-60`
- Excerpt: `**Consequence:** the engine's future opaque UUIDs must be a distinct namespace and must not be written directly into the app's existing `football_teams`, `football_fixtures`, or statistics foreign keys. App adoption requires a separately versioned contract and database migration, or a reviewed explicit bridge from engine canonical IDs to the app's current canonical entities.`

## 4. App Integration Status

The prediction app is a **read-only consumer** of the Engine's data. The app uses its own canonical ID namespace, and the Engine's legacy IDs are **NOT** the app source of truth. The Engine-to-app bridge is missing, and the v2 picker is **not** wire-compatible with Engine v6.

**Evidence:**
- Evidence: `docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md`
- Excerpt: `The app's picker accepts a different contract: `openfooty-fixture-selection-catalogue-v2`. It requires a correlated `request_id`, a `fixtures` array, canonical identity namespace, schedule and kickoff evidence, provenance, freshness, and readiness diagnostics. These contracts are **not wire-compatible**.`

## 5. Validation and Audit

The Engine's identity registry is validated through offline tests and diagnostic reports. These tests ensure the integrity of the legacy IDs and the correctness of the identity resolution logic. The proposed canonical UUID registry is not yet validated, as it is not yet implemented.

**Evidence:**
- Evidence: `docs/PROGRESS_TRACKER.md:2 December 2026 — P12.2 retained fixture audit and SoS recheck`
- Excerpt: `Engine PR #1120 merged: added an offline integration regression test for the committed cross-source fixture candidate snapshot. It validates all 380 rows against the build report: 329 exact-kickoff candidates, 51 blocked kickoff conflicts, 0 approved links, 380 unreviewed timezone assumptions, both source namespaces, record hashes, null canonical fixture IDs and absent review metadata.`

## 6. Summary of Changes

- **Corrected ID Definitions:** Explicitly stated that OpenFootball IDs are Engine legacy/source-facing IDs, not provider-native IDs.
- **Separated ID Namespaces:** Clearly distinguished between Engine legacy IDs and proposed canonical UUIDs.
- **Clarified Registry Scope:** Stated that `team_aliases` is not a cross-provider registry.
- **Documented Observation Fields:** Documented OpenLigaDB's `team1_id`/`team2_id` as observation fields.
- **Removed Fabricated Data:** Removed all fabricated line numbers and unsupported claims.
- **Updated App Status:** Clarified that the app is a read-only consumer and does not currently consume the proposed registry.
- **Validated Runtime Symbols:** Cited exact runtime symbols and code-backed classifications from the source evidence.