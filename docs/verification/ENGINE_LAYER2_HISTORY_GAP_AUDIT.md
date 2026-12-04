# Engine Layer 2 History Gap Audit

**Audit Date:** 2026-12-02
**Scope:** Retained fixture evidence, historical match-statistics coverage, and form window calculation.
**Status:** Audit of retained artifacts only; no active collection or predictions.

## 1. Fixture-Catalogue Coverage (Retained Evidence)

### 1.1 Source Artifact and Run
- **Source Provider:** OpenFootball
- **Retained Artifact ID:** #15293800014
- **Retained Run ID:** #46219666784
- **Retained Worksheet Artifact ID:** #15572103647
- **Worksheet Timestamp:** 2026-12-02

### 1.2 8-Competition, 2,916-Row Claim
The audit's claim of 2,916 unique fixture rows across eight competitions is supported by the expanded human-review worksheet (artifact #15572103647) generated from the retained OpenFootball artifact (run #46219666784, artifact #15293800014). The worksheet was rebuilt in workflow run [#46813587182](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46813587182).

**Competition Counts (from worksheet):**
- Bundesliga: 306
- Championship: 552
- Premier League: 380
- La Liga: 380
- Ligue 1: 306
- Serie A: 380
- Eredivisie: 306
- Primeira Liga: 306

**Total:** 2,916 unique fixture rows.

### 1.3 Source Status and Lifecycle
- **Source Status Counts:** 441 completed, 2,475 unknown.
- **Schedule Lifecycle:** All 2,916 rows have unknown/unconfirmed schedule lifecycles. All source timezone fields are blank.
- **Identity Review:** All 2,916 rows remain `selection_ready=false` with pending identity review. No canonical fixture/team IDs, mappings, or schedule approvals have been created.

### 1.4 Fixture vs. Match History
These 2,916 rows are **fixture-catalogue entries**. They are not historical match-statistics coverage. The audit does not claim that these fixtures have been played or that match-statistics are available for them. The 441 "completed" status refers to the source record's status, not necessarily a played match in the canonical dataset.

## 2. Historical Match-Statistics Coverage

### 2.1 Retained Evidence
- **Retained Artifact ID:** #15293800014 (same as above)
- **Retained Run ID:** #46219666784
- **Retained Worksheet Artifact ID:** #15572103647

### 2.2 Coverage by Competition/Season/Team
Coverage is not directly supported by the retained evidence for a granular, field-level presence/provenance/freshness/missingness report by competition/season/team. The evidence is a single, consolidated fixture review packet. To perform such a report, a more granular, per-competition/season artifact would be required.

### 2.3 Hard Blockers
- **Identity Linking:** The current identity-link blocker (confirmed in run #46812832011) prevents the creation of approved source links, which is a prerequisite for linking fixture rows to team performance data.
- **Timezone Assumptions:** The candidate builder's Europe/London interpretation is an assumption, not an independently source-reported timezone, which complicates historical match-statistics validation.

## 3. Form Window Calculation (10-Match Latest-Five 60% / Preceding-Five 40%)

### 3.1 Definition
The calculation is defined in the project scope (config/project_scope.json):
- **Window Matches:** 10
- **Latest Five Weight:** 0.6
- **Preceding Five Weight:** 0.4
- **Older Season Fallback:** false
- **Missing Data Policy:** Preserve missing coverage; do not impute or silently extend beyond the two-season scope.

### 3.2 Production Reproducibility
Production reproducibility of this calculation is **not proven**. The audit's retained evidence does not contain qualifying team histories (completed results and performance data) for the current and immediately preceding seasons that would allow the calculation to be run and verified. The evidence is limited to a fixture review packet.

## 4. Audit Conclusion
- The 2,916-row, 8-competition claim is supported by the latest retained evidence (artifact #15293800014, run #46219666784, worksheet #15572103647).
- Historical match-statistics coverage is not directly supported by the retained evidence for a granular report.
- The 10-match form window calculation is defined but not production-reproducible due to the lack of qualifying team histories in the current scope.
- All 2,916 fixture rows require current-schedule reconfirmation and identity review.

**No imputation, silent corrections, or speculative identity links were performed.**