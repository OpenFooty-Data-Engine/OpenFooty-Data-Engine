# Opponent strength and strength-of-schedule feature contract

**Feature version:** `opponent-strength-asof-v1`  
**Status:** calculation implemented; strict v1 schema and semantic validation added  
**Dependency:** `pre-match-team-features-v1` (PR #662)

## Scope

This feature estimates the difficulty of a team's recent schedule from the opponents it faced. It is a model input only; it does not make predictions, change weights or trigger data collection.

The active data boundary remains the current season plus the immediately preceding season. Target fixtures must be in the current season. No older-season fallback or imputation is permitted.

## Critical as-of rule

Opponent strength for a historical match is measured **as of that historical match's kickoff**, not as of the later target fixture kickoff.

For a historical fixture at time (T), an opponent's prior match is eligible only if:
- it belongs to the current or previous season;
- its UTC kickoff is strictly earlier than (T);
- its source retrieval timestamp is strictly earlier than (T);
- it is completed and has valid final scores;
- it meets the same source identity, provenance and competition-scope requirements as the pre-match team feature builder.

The historical fixture being rated, same-kickoff fixtures, and all later fixtures are excluded from that opponent's rating.

## Opponent rating

Each opponent rating uses exactly the opponent's ten most recent eligible completed matches before the rated fixture:
- latest five matches: 60%;
- preceding five matches: 40%;
- points rate in each block: points earned divided by 15 possible points;
- weighted opponent points rate: 60% latest-five rate plus 40% preceding-five rate.

The rating is null if the opponent has fewer than ten eligible prior matches. The output retains the available match IDs, coverage counts, exclusion counts and provenance.

## Team schedule-difficulty aggregation

For each target team, the feature builder selects its ten most recent eligible matches before the target fixture kickoff. It calculates the opponent rating for each opponent as of the kickoff of the corresponding historical match.

When all ten opponent ratings are complete:
- average the opponent ratings across the latest five target-team matches;
- average the opponent ratings across the preceding five target-team matches;
- combine those two means with the 60% / 40% weights.

The result is a normalized schedule-strength value: a higher value indicates that the team faced opponents with stronger prior results. It is not a probability or a standalone team-strength score.

If the target team has fewer than ten eligible matches, or any of the ten opponents lacks a complete ten-match rating, the aggregate schedule-strength feature remains null. No partial renormalization or imputation occurs.

## Competition scope

Same-competition history is the default. Cross-competition history can be included only when the caller explicitly sets `same_competition_only=False`. The chosen policy is included in output metadata.

## Provenance and quality

The output preserves:
- target fixture identity and provenance;
- the ten target-team history match IDs;
- each opponent team ID and its rated-as-of kickoff;
- the exact ten opponent history match IDs when complete;
- season IDs, source-native IDs, record hashes, URLs and retrieval timestamps;
- counts and reasons for excluded rows;
- feature version and quality flags.

Duplicate source match IDs and duplicate natural fixture keys fail closed. Older-season rows are excluded from active features. Missing data remains explicit.

## Contract validation\n\nThe engine publishes `contracts/strength-of-schedule-feature.v1.schema.json` and validates cross-field invariants with `src/openfooty/strength_of_schedule_contract.py`. Validation checks the declared two-season scope, exact ten-match completeness, provenance cardinality, unique history IDs, target/opponent identity, and strict pre-kickoff boundaries for every opponent rating. A non-null schedule-strength value is rejected unless both the target team's ten-match window and all ten opponent ratings are complete.\n\n## Opponent-history diagnostic

`openfooty sos-eligibility-report` emits
`sos_opponent_eligibility_<timestamp>.json` and `.md`. It reports, per target
fixture and per side, every selected opponent's used match count, minimum
requirement, coverage status, missing-result count, missing-kickoff count and
exclusion reasons. It also reports the target team's own history shortfall and
the history-row diagnostics that prevented rows from entering the feature.

The diagnostic is read-only. It does not change the ten-match minimum, impute
values, activate features or declare readiness.

## Not included

- Opponent ratings from market prices, league tables or same-round/post-match standings.
- Tactical or player-availability inputs.
- Changes to the model's 15% strength-of-schedule weight.
- Model prediction or evaluation runs.
- Provider collection, account creation, credentials or paid APIs.
