# Single-Source Fixture Review: Liverpool FC vs Leeds United FC

**Date:** 2026-12-05
**Review Type:** Human Review Packet (Documentation Only)
**Status:** Not Ready for Canonical Ingestion / Schedule Review Required

## 1. Fixture Identification

- **Competition:** Premier League (eng-pl)
- **Season:** eng-pl:2026-27
- **Match:** Liverpool FC vs Leeds United FC
- **Proposed Kickoff:** 2026-12-12 15:00 GMT
- **Source Provider:** openfootball_football_json

## 2. Source Evidence

### 2.1 Fixture Record
- **Source URL:** https://github.com/openfootball/football.json/blob/master/2026-27/en.1.json
- **Source Fixture ID:** openfootball:fixture:a614ad212f9d8e049c8f
- **Source Fixture Record SHA256:** be1f15ab459c8b652fe4ea1be0fb47fa4c9e1b43d3df5c8d1f5441d528aaa585
- **Raw Payload SHA256:** bb91f0ab3e8359df163bb9ec98549bfed85e200dd4c32f3bd606b5890d932dd2
- **Artifact ID:** 15913916175
- **Run ID:** 47475391545
- **Retrieval Timestamp:** 2026-12-05T03:50:13Z
- **Provider Status:** Unknown
- **Timezone:** Absent (Source does not provide a timezone)

### 2.2 Team Records
- **Liverpool FC Source ID:** openfootball:team:b8ff1b42ab84d2c3dc91
- **Leeds United Source ID:** openfootball:team:0e84fadc314f32aa8198
- **Canonical Team IDs (Evidence Reviewed):**
  - Liverpool FC: cb2d1b79-11b6-4577-8ce1-eef7d2413436
  - Leeds United: d735df4f-891a-406f-a165-0f78885c2089
- **Source Links:** Approved and canonical team identities.

## 3. Official Schedule and Amendments

- **Official Schedule Reference:** https://www.premierleague.com/en/news/4743152/fixture-amendments-for-premier-league-matches-in-december/
- **Amendment Confirmation:** The official Premier League fixture amendments list Liverpool v Leeds on Dec 12.
- **Timezone Rule:** The official schedule states that all fixtures are GMT/15:00 unless stated otherwise.
- **Schedule Review Metadata:** Still needed. The official schedule is not a second fixture provider; schedule review metadata is still needed.

## 4. Data Readiness and Coverage

### 4.1 OpenFootball Artifact Coverage
- **Latest Artifact:** The latest OpenFootball artifact has only 3-5 completed PL results/team (below the last-10 requirement).
- **Implication:** The current artifact is insufficient for establishing the required 10-match history for form calculation (latest five 60%, preceding five 40%).

### 4.2 App Parity Report
- **Status:** Stale
- **Last History:** Nov 7
- **Last Generated:** Nov 13
- **Stats Conflicts:** Conflicts exist.

## 5. Project Invariants and Policy

- **One-Source Policy:** This review is for fixture consideration only, not prediction-ready. The fixture is being considered from a single source (OpenFootball).
- **10-Match History:** The current artifact's low coverage prevents the calculation of the required 10-match history.
- **Recency Weights:** The 60% / 40% form window (latest five / previous five) cannot be applied due to insufficient historical data in the current artifact.
- **No Imputation:** Missing coverage is preserved; no imputation or silent extension beyond the two-season scope is performed.

## 6. Review Decision

- **Canonical Fixture ID:** Not created/approved.
- **Registry/Link Changes:** None.
- **Data Collection:** None performed.
- **Prediction:** Not performed.
- **Schedule Confirmation:** Pending schedule review metadata.

## 7. Evidence Citations

- **Project Guidelines:** `PROJECT_GUIDELINES.md` (Binding season scope, model form window, one-source policy)
- **Project Scope:** `config/project_scope.json` (Current/previous season scope, model form configuration)
- **Source Capability Matrix:** `docs/source_capability_matrix.v1.json` (Line 1698-1702: OpenFootball provenance status)
- **Source Register:** `docs/SOURCE_REGISTER.md` (Line 140-144: Premier League roster checks)
- **Execution Priorities:** `docs/EXECUTION_PRIORITIES_2026-12-01.md` (Line 256-260: P12 implementation status)
- **Non-Collection Priorities:** `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` (Explicit exclusions: no prediction, no imputation)
- **Cross-Repository Contract:** `football-prediction-app/docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md` (Review packet is not a selection catalogue)
- **Progress Tracker:** `docs/PROGRESS_TRACKER.md` (Offline fixture review packet context)

## 8. Conclusion

This packet documents the fixture and the evidence for a human review. The fixture is not ready for canonical ingestion or prediction due to insufficient historical data in the current source artifact and the need for schedule review metadata. The project's invariants regarding one-source policy, 10-match history, and no imputation are preserved.