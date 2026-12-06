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

## 2025/26 OpenFootball Championship source check — 2026-12-06

A direct read-only inspection of the same public source repository found the immediately preceding season file:

- Source: `openfootball/football.json`
- File: `2025-26/en.2.json`
- Upstream commit: `f27dcbef681db2c3195f9def62316ce497278781`
- Upstream commit time: `2026-05-26T08:25:18Z`
- Payload name: English Championship 2025/26
- Match rows: 557
- Millwall FC appearances: 48; rows with a full-time score: 44
- Sheffield United FC appearances: 46; rows with a full-time score: 45

This establishes that raw prior-season results are available from the same OpenFootball source; it does not make them eligible model history. The source match objects contain round/date/time/team names/score but no provider-native match ID or timezone. The current adapter (`src/openfooty/adapters/openfootball.py`) deliberately leaves `kickoff_timezone`, `source_record_id` and row `record_hash` blank. The temporal and canonical team-history paths require timezone-aware kickoff evidence and row-level provenance/hash, so these rows cannot yet be promoted into the ten-match model window. Do not manufacture a provider-native ID or infer a timezone.

The current-season file `2026-27/en.2.json` has upstream commit `e6744429ee395bc86f247348c6184bb08d4eb361` dated `2026-09-22T09:33:49Z`. The retained collection artifact was retrieved on 2026-12-06 but its current-season results stop at 2026-09-19 (Millwall 8; Sheffield United 6). The source commit age explains why the artifact does not contain later current-season results; retrieval freshness alone does not make the upstream data current.

**Conclusion:** the two-season scope has sufficient raw match volume, but this OpenFootball feed does not currently provide the timezone/native-record/hash evidence required to count those rows as eligible model history. The ten-match model gate remains blocked for this source.
