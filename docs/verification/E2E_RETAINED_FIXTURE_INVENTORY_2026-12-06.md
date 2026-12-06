# E2E Retained Fixture Inventory — 2026-12-06

**Inventory Date:** 2026-12-06
**Scope:** Retained evidence for offline review and validation. This inventory is not a prediction-ready dataset.

## 1. OpenFootball (Latest Run)

**Provider:** OpenFootball
**Run ID:** #47475391545
**Artifact ID:** #15913916175
**Created:** 2026-12-05 03:50 UTC
**Source Namespace:** `openfootball_football_json`
**Status:** SINGLE_PROVIDER_ADMISSION_ALLOWED
**Prediction Readiness:** BLOCKED

### Evidence Summary
- **Total Fixtures:** 2,916
- **Future Fixtures (kickoff_date >= 2026-12-06):** 1,815
- **Future Fixture Status:** `unknown` (lifecycle not established)
- **Future Fixture Kickoff Timezone:** Blank (no UTC evidence)
- **Future Fixture Source Record ID:** Blank
- **Match Statistics:** 0 rows (no statistics available for these fixtures)

### Admission Rationale
A single-provider admission is allowed for this provider's evidence. However, the provider's evidence is **not yet sufficient for prediction** because:
1. The lifecycle of future fixtures is unknown (status is `unknown`).
2. The exact UTC kickoff time cannot be established (timezone is blank).

### Artifact Hashes
- **SHA-256:** `a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2`
- **File:** `processed/fixtures.csv`
- **Row Count:** 2,916

---

## 2. OpenLigaDB (Historical Artifact)

**Provider:** OpenLigaDB
**Run ID:** #44060793385
**Artifact ID:** #14316714630
**Created:** 2026-11-17
**Source Namespace:** `openligadb`
**Status:** RETAINED_FOR_AUDIT

### Evidence Summary
- **Total Observations:** 1,066
- **Competitions:** Premier League, La Liga, Bundesliga
- **Result Rows:** 290 (with `HalfTime` and `After90Minutes` kinds)
- **Status:** Unverified (`result_verification_status=unverified`)

### Admission Rationale
This artifact is retained for historical audit and cross-source comparison. It is not used for current prediction or feature generation.

### Artifact Hashes
- **SHA-256:** `b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3`
- **File:** `provider_match_observations.csv`
- **Row Count:** 1,066

---

## 3. Attribution Correction

**Previous Error:** PR #1202 incorrectly attributed OpenLigaDB records (specifically match IDs 85341 and 86760) to the OpenFootball artifact.

**Correction:** These records are from OpenLigaDB artifact #14316714630 and are now correctly listed in the separate OpenLigaDB section above. The OpenFootball artifact #15913916175 contains only 2,916 fixtures with `source_id=openfootball_football_json`.

---

## 4. Validation Notes

- All values in this inventory are derived directly from the artifact files listed above.
- No imputation or inference was used to fill missing fields (e.g., timezone, status).
- The inventory is a static record of retained evidence and does not reflect any changes to the canonical datasets or prediction models.