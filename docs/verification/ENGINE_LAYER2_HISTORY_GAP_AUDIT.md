# Layer 2 Historical Match Statistics and Form Feature Audit

**Scope:** Current and immediately preceding season only (as per `config/project_scope.json` and `PROJECT_GUIDELINES.md`).
**Audit Date:** 2026-12-02 (based on latest evidence).

## 1. Required Field Presence & Provenance

*   **Match Statistics:** Evidence suggests statistics are collected but are subject to review. The scope allows for `available_match_statistics` (current) and `match_statistics_where_available` (previous). Specific required fields (e.g., xG) are excluded unless methodology equivalence is documented (`docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md`, E1).
*   **Provenance:** Source provenance and collection run/artifact identity are preserved (e.g., OpenFootball artifact `15293800014` referenced in `docs/PROGRESS_TRACKER.md`).
*   **Freshness:** Freshness is tied to the collection run timestamp, but the retained evidence is largely in a pre-canonical, human-review state (`docs/PROGRESS_TRACKER.md`).

## 2. Coverage

*   **Competitions:** Eight competitions are present in the retained fixture review packet (`docs/PROGRESS_TRACKER.md`), including Bundesliga, Championship, Premier League, La Liga, Ligue 1, Serie A, Eredivisie, and Primeira Liga. Coverage for the full 20 target competitions is **unknown** based on retained evidence.
*   **Season/Team:** Coverage is limited to the scope defined in `config/project_scope.json` (current + previous season). Specific team/season coverage counts are **unknown** as the data is not yet canonicalized.

## 3. Missingness and Blockers

*   **Blockers:** Primary blockers include lack of canonical fixture/team IDs, unconfirmed schedule lifecycle, and pending identity review (`docs/PROGRESS_TRACKER.md`). The identity-link blocker is confirmed for the 11footy namespace (`docs/PROGRESS_TRACKER.md`).
*   **Timezone:** All 2,916 fixture rows in the review packet have blank source timezone fields; the engine's interpretation (Europe/London) is an explicit assumption, not source-reported (`docs/PROGRESS_TRACKER.md`).

## 4. Form Calculation Reproducibility

*   The approved 10-match 60/40 form calculation (`latest_five_weight`: 0.6, `preceding_five_weight`: 0.4) is defined in `config/project_scope.json`. 
*   **Reproducibility:** The calculation **can be reproduced** *if* 10 eligible matches exist within the current/previous season scope. The policy explicitly mandates preserving shortfall as missing coverage, **not** imputing values (`config/project_scope.json`, `PROJECT_GUIDELINES.md`).

## Conclusion

All retained evidence adheres to the non-imputation and two-season scope rules. However, the data is not yet canonicalized, lacks confirmed timezones, and coverage across the 20 target competitions is **unknown**. The PR remains open pending canonicalization and resolution of identity/schedule blockers.