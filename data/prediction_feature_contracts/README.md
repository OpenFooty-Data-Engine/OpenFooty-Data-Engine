# Prediction feature contract inputs

The prediction fixture workflow builds a companion
`openfooty-prediction-feature-bundle-v1` artifact from this directory. It is
an offline packaging step: it does not call providers, calculate predictions,
write canonical data or alter model settings.

Place already-produced, versioned contract wrappers under:

```
data/prediction_feature_contracts/<canonical_fixture_id>/
  strength_of_schedule.json
  standings_reconstruction.json
  official_standings_comparison.json
  table_ranking.json
```

Each file must contain:

```json
{
  "binding": {
    "fixture_id": "canonical fixture ID",
    "competition_id": "canonical competition ID",
    "season_id": "canonical season ID",
    "home_team_id": "canonical home team ID",
    "away_team_id": "canonical away team ID",
    "kickoff_at_utc": "timezone-aware UTC kickoff",
    "source_id": "exact source namespace from the v2 source_identity",
    "source_fixture_id": "exact source-native fixture ID from the v2 source_identity",
    "competition": "competition display label",
    "season": "season display label"
  },
  "payload": {}
}
```

Replace the empty `payload` with the complete payload conforming to the matching
schema in `contracts/`. The binding must match the selected v2 fixture exactly. Strength-of-schedule target fixture IDs are source-native, so the builder matches both `source_id` and `source_fixture_id` from the v2 `source_identity` while separately checking the canonical fixture and team IDs.
For standings, official-comparison and table-ranking payloads, the display-label
binding is retained but currently marked `SCOPE_UNVERIFIED` until the engine
can independently resolve those labels against canonical competition/season
registry rows. Such contracts are context only and cannot make a feature ready.

Missing files are emitted as `NOT_SUPPLIED`; invalid schemas are `INVALID`;
fixture/competition/season/team/kickoff mismatches are `MISMATCHED`; evidence
not strictly before kickoff is `NOT_PRE_KICKOFF`. No missing contract is
imputed or substituted.

The bundle contains payload hashes, validation statuses and a bundle SHA-256.
The app revalidates the bundle and the underlying payloads before use.
