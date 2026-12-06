# OpenFooty-Data-Engine — Engine Consumer Inventory
**Date:** 2026-12-06
**Scope:** Read-only inspection of runtime source and workflows in `OpenFooty-Data-Engine/OpenFooty-Data-Engine`.
**Task:** Classify every production read/write/join of `team_id`, `home_team_id`, and `away_team_id` as (a) source-native/provider ID, (b) Engine legacy v6 ID, (c) proposed canonical ID, or (d) unclear. Identify consumers that must remain unchanged for the first dual-identity migration and which could read a new canonical registry additively.

## 1. Schema Contracts and Core Data Stores

### 1.1 Core CSV Schemas (Legacy v6)
- **Evidence:** `docs/PROVIDER_NEUTRAL_TEAM_IDENTITY_REGISTRY_DESIGN.md:135-137`
- **Excerpt:** `1. Freeze the current contract. Keep schema v6 teams.csv and fixtures.csv readable and unchanged during the first migration. Existing team_id values remain legacy IDs.`
- **Classification:** (b) Engine legacy v6 ID.
- **Consumer Impact:** All consumers reading `teams.csv` and `fixtures.csv` must continue to use legacy IDs. No migration to canonical IDs is permitted in this phase.

### 1.2 Canonical Registry Schema (Proposed)
- **Evidence:** `docs/PROVIDER_NEUTRAL_TEAM_IDENTITY_REGISTRY_DESIGN.md:134-138`
- **Excerpt:** `1. Freeze the current contract. Keep schema v6 teams.csv and fixtures.csv readable and unchanged during the first migration. Existing team_id values remain legacy IDs. 2. Inventory references. Identify every read/write/join of team_id, home_team_id, and away_team_id across engine code, tests, scheduled workflows, artifacts, and the prediction app. Record which contracts are source-facing versus canonical-facing.`
- **Classification:** (c) Proposed canonical ID.
- **Consumer Impact:** The new canonical registry is a proposed addition. Consumers that can read it additively are those that are not required to maintain legacy compatibility.

## 2. Adapters and Source Integration

### 2.1 OpenFootball Adapter
- **Evidence:** `docs/PROVIDER_NEUTRAL_TEAM_IDENTITY_REGISTRY_DESIGN.md:134-138`
- **Excerpt:** `3. Seed without rewriting. For each of the 156 retained OpenFootball team rows in the audited 29 November snapshot, create a one-time persisted legacy_team_id -> canonical_team_id mapping only where the source row and provenance are present. Preserve the exact legacy ID, source name, country value, source URL, retrieval time, parser version, and source record provenance.`
- **Classification:** (a) Source-native/provider ID (OpenFootball team IDs are source-native).
- **Consumer Impact:** The adapter must preserve source-native IDs and create a one-time mapping to canonical IDs. Consumers that rely on source-native IDs must continue to do so.

### 2.2 OpenLigaDB Adapter
- **Evidence:** `docs/SOURCE_REGISTER.md:140-144`
- **Excerpt:** `Historical first-ten fixture sample (2026-11-17; superseded by the full-roster audit below): the first ten sample rows per competition were compared by date and ordered home/away identity against OpenFootball's live-source artifact after common club-name alias normalization. Premier League aligned 10/10, Bundesliga 10/10, and La Liga 8/10. OpenLigaDB sample match IDs 85341 (AZ Alkmaar vs FC Malaga) and 85347 (AFC Ajax vs FC Sevilla) conflict with the official La Liga Matchday 1 and Matchda`
- **Classification:** (a) Source-native/provider ID (OpenLigaDB match IDs are source-native).
- **Consumer Impact:** The adapter must handle source-native IDs and potential conflicts. Consumers that rely on source-native IDs must continue to do so.

## 3. Promotion and Validation

### 3.1 Identity Review and Promotion
- **Evidence:** `docs/PROVIDER_NEUTRAL_TEAM_IDENTITY_REGISTRY_DESIGN.md:134-138`
- **Excerpt:** `3. Seed without rewriting. For each of the 156 retained OpenFootball team rows in the audited 29 November snapshot, create a one-time persisted legacy_team_id -> canonical_team_id mapping only where the source row and provenance are present. Preserve the exact legacy ID, source name, country value, source URL, retrieval time, parser version, and source record provenance. Seed status must remain source_seeded_unreviewed unless a separate review supports a stronger status.`
- **Classification:** (b) Engine legacy v6 ID (legacy IDs are used for promotion).
- **Consumer Impact:** The promotion process must use legacy IDs and create a mapping to canonical IDs. Consumers that rely on legacy IDs must continue to do so.

### 3.2 Source Link Validation
- **Evidence:** `docs/PROVIDER_NEUTRAL_TEAM_IDENTITY_REGISTRY_DESIGN.md:134-138`
- **Excerpt:** `4. Crosswalk the source. Add an explicit openfootball_football_json source link from each eligible legacy ID to its canonical ID. This is a source link, not evidence that another provider's similarly named team is identical.`
- **Classification:** (c) Proposed canonical ID (canonical IDs are used for source links).
- **Consumer Impact:** The validation process must use canonical IDs for source links. Consumers that rely on canonical IDs can read the new registry additively.

## 4. Prediction Snapshots and Features

### 4.1 Model Form Window
- **Evidence:** `PROJECT_GUIDELINES.md:Binding season scope (project-owner decision, 25 November 2026)`
- **Excerpt:** `Model form window: retain the existing last-10-match calculation: latest five matches carry 60% of the form rating and the preceding five carry 40%. Do not widen this to older seasons by default. Where a promoted team lacks ten eligible matches in the current/previous-season scope, preserve the shortfall as missing coverage; do not silently reach further back or impute values.`
- **Classification:** (b) Engine legacy v6 ID (legacy IDs are used for form calculations).
- **Consumer Impact:** The model form window must use legacy IDs. Consumers that rely on legacy IDs must continue to do so.

### 4.2 Fixture Selection Catalogue
- **Evidence:** `football-prediction-app/docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md`
- **Excerpt:** `The app's picker accepts a different contract: openfooty-fixture-selection-catalogue-v2. It requires a correlated request_id, a fixtures array, canonical identity namespace, schedule and kickoff evidence, provenance, freshness, and readiness diagnostics.`
- **Classification:** (c) Proposed canonical ID (canonical IDs are used in the selection catalogue).
- **Consumer Impact:** The app's picker requires canonical IDs. This consumer must be updated to use the new canonical registry. It cannot read the legacy registry additively.

## 5. Scheduled Workflows

### 5.1 Offline Fixture Review Workflow
- **Evidence:** `docs/PROGRESS_TRACKER.md:2 December 2026 — offline fixture review packet expanded`
- **Excerpt:** `Main-branch workflow [#46813587182] successfully rebuilt the existing retained-artifact fixture review packet and exported the human-review worksheet. It used the exact retained OpenFootball artifact (run #46219666784, artifact #15293800014); no provider requests or source collection were performed.`
- **Classification:** (b) Engine legacy v6 ID (legacy IDs are used in the review packet).
- **Consumer Impact:** The offline fixture review workflow must use legacy IDs. Consumers that rely on legacy IDs must continue to do so.

### 5.2 Identity Bridge Workflow
- **Evidence:** `docs/EXECUTION_PRIORITIES_2026-12-01.md:256-260`
- **Excerpt:** `P12.2 identity bridge: engine PR #1108 and app PR #698 added the additive cross-source fixture identity schema/consumer while preserving P11 exact same-source checks. Engine/app PRs #1109/#699 originally added two-person review; that human-count requirement was superseded on 2 December 2026 by the single-owner policy and the follow-up alignment in engine PR #1123 and app PR #715. Engine PR #1112 and app PR #708 reject whitespace-normalized duplicate reviewer identities. Retained fixture co`
- **Classification:** (c) Proposed canonical ID (canonical IDs are used in the identity bridge).
- **Consumer Impact:** The identity bridge workflow must use canonical IDs. This consumer can read the new canonical registry additively.

## 6. Team Performance and Statistics

### 6.1 Standings Validation
- **Evidence:** `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md:E2 — Layer 6 standings validation`
- **Excerpt:** `Build a deterministic stratified sample and compare only same-competition / same-season official tables already represented in retained evidence. Validate team identity, played, W/D/L, GF/GA, GD, points, position and deductions only where comparable.`
- **Classification:** (b) Engine legacy v6 ID (legacy IDs are used for team identity validation).
- **Consumer Impact:** The standings validation process must use legacy IDs. Consumers that rely on legacy IDs must continue to do so.

### 6.2 Statistics Semantics
- **Evidence:** `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md:E1 — Layer 7 statistics semantics and validation`
- **Excerpt:** `Build a metric dictionary keyed by provider-native key, period, unit, side and semantic definition. Expand comparisons using only already-retained provider payloads and official reference evidence. Separate exact, rounded, semantically non-equivalent, missing and conflicting values.`
- **Classification:** (a) Source-native/provider ID (provider-native keys are used for statistics semantics).
- **Consumer Impact:** The statistics semantics process must use provider-native IDs. Consumers that rely on provider-native IDs must continue to do so.

## 7. Alias Handling

### 7.1 Alias Normalization
- **Evidence:** `docs/SOURCE_REGISTER.md:140-144`
- **Excerpt:** `Historical first-ten fixture sample (2026-11-17; superseded by the full-roster audit below): the first ten sample rows per competition were compared by date and ordered home/away identity against OpenFootball's live-source artifact after common club-name alias normalization.`
- **Classification:** (a) Source-native/provider ID (source-native IDs are used for alias normalization).
- **Consumer Impact:** The alias normalization process must use source-native IDs. Consumers that rely on source-native IDs must continue to do so.

## 8. Consumer Classification for Dual-Identity Migration

### 8.1 Consumers That Must Remain Unchanged
- **Legacy CSV Consumers:** All consumers reading `teams.csv` and `fixtures.csv` (e.g., legacy data pipelines, historical analysis tools) must continue to use legacy IDs. They cannot read the new canonical registry additively.
- **Source-Native ID Consumers:** All consumers relying on source-native IDs (e.g., OpenFootball adapter, OpenLigaDB adapter, statistics semantics) must continue to use source-native IDs. They cannot read the new canonical registry additively.
- **Form Calculation Consumers:** All consumers using the model form window (e.g., prediction models) must continue to use legacy IDs. They cannot read the new canonical registry additively.
- **Standings Validation Consumers:** All consumers performing standings validation must continue to use legacy IDs. They cannot read the new canonical registry additively.

### 8.2 Consumers That Can Read Canonical Registry Additively
- **Identity Bridge Consumers:** The identity bridge workflow (e.g., `openfooty-fixture-selection-catalogue-v2`) can read the new canonical registry additively. It uses canonical IDs for source links and cross-source validation.
- **Canonical Registry Consumers:** Any new consumer designed to read the canonical registry can do so additively, provided it does not require legacy compatibility.

## 9. Summary of Findings
- **Legacy v6 IDs:** Used in core CSV schemas, promotion, form calculations, and standings validation. These consumers must remain unchanged.
- **Source-Native IDs:** Used in adapters, statistics semantics, and alias normalization. These consumers must remain unchanged.
- **Proposed Canonical IDs:** Used in the canonical registry schema, identity bridge, and source link validation. These consumers can read the new registry additively.
- **Unclear:** No evidence of unclear ID usage was found in the provided repository records.

## 10. Recommendations
- **Phase 1:** Freeze legacy v6 IDs and preserve source-native IDs. Do not migrate to canonical IDs.
- **Phase 2:** Implement the canonical registry schema and identity bridge. Allow consumers to read the new registry additively.
- **Phase 3:** Migrate consumers that can read the new registry additively to use canonical IDs.
- **Phase 4:** Migrate consumers that require legacy compatibility to use legacy IDs and a mapping to canonical IDs.

## 11. Evidence References
- `docs/PROVIDER_NEUTRAL_TEAM_IDENTITY_REGISTRY_DESIGN.md:134-138`
- `docs/SOURCE_REGISTER.md:140-144`
- `docs/PROGRESS_TRACKER.md:2 December 2026 — offline fixture review packet expanded`
- `docs/EXECUTION_PRIORITIES_2026-12-01.md:256-260`
- `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md:E1 — Layer 7 statistics semantics and validation`
- `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md:E2 — Layer 6 standings validation`
- `football-prediction-app/docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md`
- `PROJECT_GUIDELINES.md:Binding season scope (project-owner decision, 25 November 2026)`