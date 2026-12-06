# E2E Fixture Audit Report - 2026-12-06

## Upcoming Fixture Status (As of 2026-12-06)

For the fixture Millwall FC vs Sheffield United FC (fixture_id `openfootball:fixture:071b0b4702a2656a88f0`, competition `eng-championship`, season `eng-championship:2026-27`, date `2026-12-08`), fixture existence is evidenced by one source (`openfootball_football_json`). However, the status remains `unknown` due to a blank timezone, blank source_record_id, and lack of provider-native ID confirmation. Completed results show Millwall 8 and Sheffield United 6, below the required 10 for full model history sufficiency.

**Candidate Fixture Existence:** Existence is evidenced by one source for the specified fixture, but it is not confirmed for general upcoming fixtures as of 2026-12-06. The retained fixture review packet contains 270 target fixtures from the latest canonical SoS offline build (run #46812832011), but these are blocked/unreviewed.

## Component Family Readiness Assessment

| Component Family | Status | Key Evidence/Blocker | Present/Absent | Notes |
| :--- | :--- | :--- | :--- | :--- |
| Fixture Admission | Blocked | All 2,916 rows are `selection_ready=false`; no canonical fixture/team IDs assigned. | Absent | Requires human review (docs/PROGRESS_TRACKER.md).
| Canonical Identity | Blocked | 156 canonical teams exist, but 11footy source links have 0 approved exact-scope links (docs/PROGRESS_TRACKER.md). | Partial | Identity registry exists, but linkage is unapproved.
| Full-Model History Sufficiency | Blocked | Model form requires 10 completed matches per side; shortfall must be preserved (config/project_scope.json).
| Evidence Availability | Partial | Source evidence (SHA-256, retrieval timestamp) is retained for some sources (docs/source_capability_matrix.v1.json).

## Prerequisites for Full Prediction Qualification

The narrowest prerequisites for any candidate to qualify for a full prediction are:
1. **Fixture Confirmation:** A specific upcoming fixture must be confirmed, not just present in a review packet.
2. **Canonical Identity:** The fixture and its participating teams must have approved canonical IDs.
3. **Timezone Resolution:** All fixture records must have an independently source-reported timezone (currently, OpenFootball relies on an assumed Europe/London interpretation).
4. **Schedule Confirmation:** The fixture lifecycle must be confirmed (not just 'unknown' or 'unreviewed').

**Conclusion:** No candidate meets the criteria for full prediction readiness. All current fixture candidates are in a quarantine/review state.