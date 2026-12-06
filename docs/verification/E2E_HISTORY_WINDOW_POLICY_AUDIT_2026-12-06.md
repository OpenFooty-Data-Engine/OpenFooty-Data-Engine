# E2E History Window Policy Audit (2026-12-06)

## Policy Alignment Check

1. **Agreed Model Requirement:** 10 most recent completed matches per team (Newest 5 @ 60%, Previous 5 @ 40%).
2. **Implementation Check (src/openfooty/model_feature_record.py):** The code enforces `target_fixtures_current_season_only=True` and `older_season_fallback=False` (see src/openfooty/model_feature_record.py:297-299).
3. **Project Scope Check (PROJECT_GUIDELINES.md & config/project_scope.json):** The binding policy mandates collection and use of **the current season and immediately preceding season only** (PROJECT_GUIDELINES.md:Binding season scope).

**Conclusion:** The current implementation is a direct and compliant enforcement of the binding project-owner policy; the current-season-only restriction is not an unapproved extra gate but a necessary constraint derived from the two-season scope.

## Cross-Season Acceptance Criteria (For Future Safe Expansion)

If cross-season acceptance beyond the current/previous two seasons were ever required, the following criteria must be met to preserve invariants and policy integrity:

*   **Team Identity:** Same canonical team identity across seasons.
*   **Competition Continuity:** Match belongs to a continuous competition structure.
*   **Result Verification:** Completed, verified result present in source evidence.
*   **Fixture Identity:** Unique native fixture identity preserved.
*   **Chronology:** Strict pre-target-kickoff chronology maintained.
*   **Provenance/Freshness:** Source provenance and freshness metadata intact.
*   **Integrity:** No duplicate rows introduced.
*   **Weighting Preservation:** Latest-5/Previous-5 weighting (60%/40%) must be strictly maintained; no modification to the 10-match window is permitted.

## Impact and Testing

*   **Current Candidates:** All current candidates must adhere to the two-season scope as defined in config/project_scope.json.
*   **Tests Needed:** New tests must verify that feature generation correctly handles the `older_season_fallback=False` constraint, ensuring no data is silently imputed or extended beyond the two-season window (e.g., testing a team with <10 matches in the two-season scope results in a preserved shortfall, as per PROJECT_GUIDELINES.md:Model form window).

**Citation:** Implementation code enforces scope: src/openfooty/model_feature_record.py:297-299.
**Citation:** Policy confirmation: PROJECT_GUIDELINES.md:Binding season scope.