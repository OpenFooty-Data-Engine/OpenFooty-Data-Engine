# E2E Retained Fixture Inventory — 2026-12-06

**Purpose:** Human-readable inventory of the retained artifact used for E2E verification. This document is a read-only evidence record and does not imply canonical identity approval or prediction readiness.

**Artifact Identity:**
- **Artifact ID:** 14316714630
- **Source:** OpenLigaDB (provider_match_observations.csv)
- **Retrieval Time:** 2026-11-17T10:01:00Z (first run, cache miss)
- **Source URL:** https://api.openligadb.de/getmatchdata/la1/2026
- **Record Hash:** (Not provided in artifact; generated hash would be required for verification)

**Evidence Summary:**
- **Total Rows:** 1,066
- **Source ID:** openligadb
- **OpenFootball Rows:** 0
- **Status:** Unverified, outside canonical fixtures/results, standings, training and prediction.

**Key Fixture Evidence:**
- **AZ Alkmaar vs FC Malaga:**
  - `source_record_id`: 85341
  - `kickoff`: 2026-08-19T19:00:00Z
  - `status`: finished=true
  - `source_url`: https://api.openligadb.de/getmatchdata/la1/2026
- **Arsenal vs Liverpool:**
  - `source_record_id`: 86760
  - `competition`: Premier League
  - `kickoff`: 2027-02-06T15:00:00Z
  - `status`: unfinished
  - `source_url`: https://api.openligadb.de/getmatchdata/pl/2026

**Limitations:**
- The artifact contains only OpenLigaDB observations; no OpenFootball rows are present.
- The artifact is a historical snapshot and is not a current-season, real-time source.
- The artifact is not prediction-ready and is not approved for model training or feature generation.

**PR Supersession:**
- This inventory supersedes the evidence presented in Engine PR #1197. The corrected document is now the authoritative source for the artifact's contents and limitations.