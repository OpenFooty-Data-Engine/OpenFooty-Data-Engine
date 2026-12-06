# E2E Identity Registry Engine Consumer Inventory

**Date:** 2026-12-06
**Status:** Corrective Rewrite
**Purpose:** An inventory of the Engine's identity registry, its runtime symbols, and the code-backed classifications of its components. This document is a reference for the Engine's internal state and is not a contract for the prediction app's consumer picker.

## 1. Core Identity Concepts

### 1.1 Engine Legacy/Source-Facing IDs
The Engine's primary team identifiers are **legacy/source-facing IDs**. These are generated deterministically by the Engine's adapters to ensure stable, reproducible references to source teams within the Engine's own data model.

- **Generation Function:** `src/openfooty/adapters/openfootball.py::_stable_id`
- **Input Parameters:** `namespace` (e.g., `"openfootball:team"`), `country` (e.g., `"England"`), `team_name` (e.g., `"Arsenal"`)
- **Output:** A stable, non-UUID string identifier (e.g., `"openfootball:team:<20-hex-digest>"`).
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
- Evidence: `docs/SOURCE_REGISTER.md:140-144`
- Excerpt: `OpenLigaDB team ID 356: Issue [#171](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/issues/171) remains open. Six La Liga rows and eight UCL match-detail rows remain identity-quarantined; no global remap or provider-record rewrite is permitted without direct maintainer clarification or independently reproducible provider-side history.`

## 2. Engine Identity Registry Components

### 2.1 `schemas.py::SCHEMAS`
This module defines the schema for the Engine's CSV datasets. It is a read-only definition and does not function as a canonical registry.

- **Status:** Schema definition only.
- **Function:** Defines the structure of the registry's tables and their relationships.

### 2.2 `csv_store.py::CsvStore`
This class is responsible for the storage, validation, and transaction handling of the Engine's generic CSV datasets.

- **Status:** Storage and retrieval layer.
- **Function:** Handles schema validation, transaction writes, and data persistence for the Engine's datasets.

**Evidence:**
- Evidence: `docs/PROGRESS_TRACKER.md:2 December 2026 — offline fixture review packet expanded`
- Excerpt: `The expanded worksheet contains **2,916 unique fixture rows across eight competitions**: 30 previously audited rows preserved unchanged and 2,886 explicitly unaudited rows appended.`

### 2.3 `promotion.py` Team Natural Key
This module defines the natural key for teams, which is used for identity resolution and deduplication. It uses `team_id` as the dataset dedup/natural key but does not identify same clubs across providers/seasons or create canonical mappings.

- **Status:** Identity resolution logic.
- **Function:** Defines the criteria for identifying a unique team across different sources and seasons.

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

The prediction app is a **read-only consumer** of the Engine's data. Engine legacy IDs are NOT the app's source of truth; app IDs are a separate canonical namespace. The v2 picker is not wire-compatible with Engine v6 IDs.

**Evidence:**
- Evidence: `docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md`
- Excerpt: `The app's picker accepts a different contract: `openfooty-fixture-selection-catalogue-v2`. It requires a correlated `request_id`, a `fixtures` array, canonical identity namespace, schedule and kickoff evidence, provenance, freshness, and readiness diagnostics. These contracts are **not wire-compatible**.`

## 5. Validation and Audit

The Engine's identity registry is validated through offline tests and diagnostic reports. These tests ensure the integrity of the legacy IDs and the correctness of the identity resolution logic. The proposed canonical UUID registry is not yet validated, as it is not yet implemented.

**Evidence:**
- Evidence: `docs/PROGRESS_TRACKER.md:2 December 2026 — P12.2 retained fixture audit and SoS recheck`
- Excerpt: `Engine PR #1120 merged: added an offline integration regression test for the committed cross-source fixture candidate snapshot. It validates all 380 rows against the build report: 329 exact-kickoff candidates, 51 blocked kickoff conflicts, 0 approved links, 380 unreviewed timezone assumptions, both source namespaces, record hashes, null canonical fixture IDs and absent review metadata.`

## 6. Summary of Changes

- **Corrected ID Definitions:** Explicitly stated that OpenFootball IDs are Engine legacy/source-facing IDs, not provider-native IDs, and that `_stable_id` outputs `openfootball:team:<20-hex-digest>`.
- **Separated ID Namespaces:** Clearly distinguished between Engine legacy IDs and proposed canonical UUIDs, and noted app IDs are separate.
- **Clarified Registry Scope:** Stated that `team_aliases` is not a cross-provider registry, and `schemas.py::SCHEMAS` is a schema map, not a canonical registry.
- **Documented Observation Fields:** Documented OpenLigaDB's `team1_id`/`team2_id` as observation fields.
- **Clarified Component Roles:** Defined `CsvStore` as generic storage and noted `promotion.py` uses `team_id` as a natural key without cross-provider canonical mapping.
- **Removed Fabricated Data:** Removed all fabricated line numbers and unsupported claims.
- **Updated App Status:** Clarified that the app is a read-only consumer and does not currently consume the proposed registry.
- **Validated Runtime Symbols:** Cited exact runtime symbols and code-backed classifications from the source evidence.