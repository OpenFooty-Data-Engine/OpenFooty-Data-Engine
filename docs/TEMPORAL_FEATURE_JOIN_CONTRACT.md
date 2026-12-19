# Temporal feature join contract — current and previous season only

**Status:** first implementation in progress  
**Feature version:** `pre-match-team-features-v1`

## Purpose

Build results-based team features for a target fixture using only completed matches that occurred strictly before the target kickoff. This contract is the first implementation layer for recent form, goals scored/conceded and home/away performance. It does not produce predictions or change model weights.

## Active season boundary

Every call must supply explicit `current_season_id` and `previous_season_id` values. The target fixture must belong to the current season. Historical inputs may contribute only from those two season IDs.

- Current season: future fixtures, completed matches and current-season performance.
- Immediately preceding season: completed results and performance baselines.
- Older seasons: excluded from active features; never used as a fallback when the ten-match window is short.
- Season identity must come from the competition/source season catalogue, not an assumed calendar year.

## Time boundary

- Target and history kickoff values must be timezone-aware timestamps.
- Values are normalized to UTC.
- A history match is eligible only when `history.kickoff_utc < target.kickoff_utc`.
- Same-kickoff and future matches are excluded.
- The target fixture itself must not appear in history.
- Post-match events, shots, match statistics, player statistics and lineups can be used only as historical features from matches completed before the target kickoff.

## Ten-match form calculation

The history window is exactly ten eligible matches per team, ordered newest first for selection.

- Latest five matches: weight **60%**.
- Preceding five matches: weight **40%**.
- Form points are normalized by the maximum 15 points in each five-match block.
- Goals for, goals against and goal difference are averaged separately within each five-match block, then weighted 60/40.
- The human-readable `form_last_10` string is chronological (oldest to newest).

Weighted features are produced only when all ten eligible matches exist. If fewer than ten exist, the output retains the available match IDs, partial form string and coverage count, but weighted features are `null`. No imputation, renormalization or older-season fallback occurs.

## Home/away context

For the target home team, the venue-specific feature window uses that team's prior home matches. For the target away team, it uses that team's prior away matches. It follows the same ten-match and 60/40 rules. Incomplete venue histories remain explicitly incomplete.

Same-competition history is the default. Cross-competition history is allowed only through an explicit caller option; it is never silently mixed.

## Availability policy

Historical availability is governed by the versioned policy at
`config/availability_reconstruction.v1.json`.

The policy has two modes:

- `observed_retrieval`: use the row's own `retrieved_at_utc`. This is the only
  mode allowed on the live forward path.
- `reconstructed_kickoff_plus_lag`: use `kickoff_utc + lag_hours` for the
  dataset. This is allowed only on the evaluation path. The declared lags are
  three hours for results and twenty-four hours for match statistics.

Every history row carries `availability_basis` and `availability_utc`. The
as-of filter compares `availability_utc`, never the raw retrieval timestamp.

A reconstructed row must also carry `availability_policy_version`,
`availability_source`, `reconstructed_at_utc`, `original_retrieved_at_utc` and
`applied_lag_hours`. A reconstructed row missing any of those fields is
rejected. Reconstruction on the live path is rejected.

The reconstruction is a declared evaluation assumption. It is not a claim that
the provider actually published the row at that time.

## Data-quality and provenance requirements

Every eligible history row must include:
- source ID and source-native record ID;
- record hash and source URL;
- retrieval timestamp;
- availability basis and availability timestamp;
- competition, season, home/away team IDs;
- timezone-aware UTC kickoff;
- completed status and valid non-negative final scores.

Duplicate source match IDs and duplicate natural fixture keys fail closed. Completed rows with missing scores, non-completed rows, out-of-scope seasons, cross-competition rows (under default policy), and non-prior rows are counted and excluded.

Every output includes:
- target fixture identity and UTC kickoff;
- active season IDs and history policy;
- source-native match IDs and per-match provenance for the selected history;
- coverage counts and quality flags;
- feature version.

## Explicitly not included yet

- Opponent-strength/strength-of-schedule calculations.
- Tactical compatibility, attacking approach, defensive structure or playing-style features.
- Player availability or injury/absence features.
- Current-season freshness qualification.
- Canonical fixture identity reconciliation or prediction execution.

The 11footy audit found strong previous/current-season structural coverage but current-season played data ends on 8 November 2026. It remains a retained offline dataset until refreshed and reconciled; its future scheduled rows are not prediction-ready.
