# E2E History Window Policy Audit (2026-12-06)

## Binding scope

PROJECT_GUIDELINES.md (Binding season scope, 25 November 2026) and config/project_scope.json define:
- Target fixtures for selection are from the current season.
- Active collection and model inputs may use the current season and the immediately preceding season only (maximum two active seasons).
- The model form window remains the ten most recent eligible completed matches per team; the latest five carry 60% and the preceding five 40%.
- Records older than the immediately preceding season must not be retrieved or used to extend the history window. If the two-season scope does not provide ten eligible matches, preserve the shortfall; do not impute or silently reach further back.

## Code interpretation

src/openfooty/model_feature_record.py validates declared history-policy fields:
- target_fixtures_current_season_only=true means the target fixture itself must belong to the current season. It does not mean historical matches must all be from the current season.
- older_season_fallback=false prevents extending beyond the permitted previous-season boundary; it must not be interpreted as forbidding the immediately preceding season.

The feature-record validator checks these policy declarations and strict pre-kickoff chronology. It does not, by itself, prove that every upstream temporal, strength-of-schedule and tactical collector actually includes valid previous-season rows. That requires source-builder-level verification and tests.

## Required upstream verification

1. Confirm the temporal builder selects the ten most recent completed matches across the current and immediately preceding seasons, in strict pre-target-kickoff order.
2. Confirm strength-of-schedule uses opponent strength as of each historical match kickoff and respects the same two-season boundary.
3. Confirm tactical features use comparable, correctly scoped history and preserve missingness when the two-season scope is insufficient.
4. Confirm home/away venue history does not silently expand beyond the same two-season scope.
5. Add tests where current-season rows are fewer than ten but previous-season rows complete the ten-match window; add a separate case where the two-season scope still has fewer than ten and the shortfall remains explicit.
6. Preserve exact competition-season IDs, source provenance, retrieval timestamps, unique provider-native fixture identities and the 60/40 recency split.

## Conclusion

The binding policy is not current-season-only history. It is current-season target fixtures with historical inputs drawn from the current plus immediately preceding season only. The code flags quoted above are not sufficient proof of previous-season inclusion; upstream feature builders must be audited before declaring the two-season history path complete. No policy, data, model weight, prediction or training changes were made.
