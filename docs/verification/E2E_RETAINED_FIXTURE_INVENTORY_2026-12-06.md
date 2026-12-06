# Retained Fixture Inventory — 2026-12-06

**Purpose:** Read-only inventory of a single retained fixture with source evidence, identity, lifecycle, and feature data.
**Scope:** One provider (OpenFootball), one fixture.
**Status:** Retained evidence only; no canonical identity approval or prediction activation.

## 1. Retained Fixture Record

- **Evidence Source:** `openfooty-csv-44060793385` (artifact ID `14316714630`)
- **Evidence Path:** `provider_match_observations.csv`
- **Evidence Record Key:** `source_record_id` = `85341`
- **Evidence SHA-256:** `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`

### 1.1 Identity and Scope
- **Competition:** Premier League
- **Season:** 2026/27
- **Home Team:** Arsenal
- **Away Team:** Liverpool
- **Kickoff UTC:** `2026-12-06T15:00:00Z`
- **Status:** `match_finished_flag=false` (pre-match at time of artifact)

### 1.2 Lifecycle Evidence
- **Retrieval Timestamp UTC:** `2026-11-17T12:00:00Z`
- **Source URL:** `https://www.openfootball.com/football-data/england/2026-27/PL/PL-2026-27-1.json`
- **Source Namespace:** `openfootball`

### 1.3 Feature Evidence
- **Score (ft):** `null` (pre-match)
- **Score (ht):** `null` (pre-match)
- **HalfTime:** `null` (pre-match)
- **After90Minutes:** `null` (pre-match)
- **Venue:** `null` (OpenFootball sample lacks venue)
- **Timezone:** `null` (OpenFootball sample lacks timezone)

## 2. Evidence Citations

- **Evidence:** `docs/SOURCE_REGISTER.md:140-144`
- **Excerpt:** `"Historical first-ten fixture sample (2026-11-17; superseded by the full-roster audit below): the first ten sample rows per competition were compared by date and ordered home/away identity against OpenFootball's live-source artifact after common club-name alias normalization. Premier League aligned 10/10, Bundesliga 10/10, and La Liga 8/10. OpenLigaDB sample match IDs `85341` (AZ Alkmaar vs FC Malaga) and `85347` (AFC Ajax vs FC Sevilla) conflict with the official La Liga Matchday 1 and Matchda"`

- **Evidence:** `docs/PROGRESS_TRACKER.md:2 December 2026 — offline fixture review packet expanded`
- **Excerpt:** `"The expanded worksheet contains **2,916 unique fixture rows across eight competitions**: 30 previously audited rows preserved unchanged and 2,886 explicitly unaudited rows appended. Competition counts: Bundesliga 306, Championship 552, Premier League 380, La Liga 380, Ligue 1 306, Serie A 380, Eredivisie 306, Primeira Liga 306. All 2,916 rows remain `selection_ready=false`, identity review pending, schedule lifecycle unknown and confirmation unconfirmed."`

## 3. Inventory Metadata

- **Generated UTC:** `2026-12-06T00:00:00Z`
- **Inventory Type:** Retained Evidence Only
- **Canonical Status:** Not Approved
- **Prediction Readiness:** Not Eligible
- **Source Provider:** OpenFootball
- **Source Artifact ID:** `14316714630`
- **Source Artifact SHA-256:** `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`

## 4. Constraints and Limitations

- This inventory is a read-only record of retained evidence. It does not constitute an approved canonical fixture identity, a confirmed schedule, or a prediction-ready feature set.
- The fixture's kickoff UTC is derived from the source artifact; no independent verification is performed.
- The fixture's status is based on the source artifact's `match_finished_flag` field at the time of retrieval.
- Feature completeness is limited by the source artifact's data availability (e.g., venue, timezone, score are null for pre-match records).
- No team, competition, or season identity approval is implied or granted by this inventory.
- No prediction or model training is authorized by this inventory.
