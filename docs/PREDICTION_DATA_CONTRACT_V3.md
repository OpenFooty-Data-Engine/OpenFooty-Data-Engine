# Prediction data contract v3

v3 is produced **alongside** v2, never in place of it. The engine builds a v2
response with the unchanged v2 producer and then adds the fields below. The v2
schema, the v2 semantic validator and every v2 output stay byte-identical.

Schema: `contracts/prediction-data-response.v3.schema.json`
Example: `contracts/examples/prediction-data-response.v3.example.json`
Builder: `src/openfooty/prediction_response_v3.py`
Validator: `src/openfooty/prediction_contract_v3.py`

## Added fields

### Top level

- `contract_version` is `openfooty-prediction-data-v3`.
- `policy_version` (required string) is the versioned evidence policy the
  response was built against (`config/prediction_policy.v1.json`).

### `teamProfile.evidence_coverage` (required)

```json
{
  "recent_matches":  {"count": 10, "minimum": 6, "full": 10, "status": "full"},
  "venue_matches":   {"count": 10, "minimum": 1, "full": 5,  "status": "full"},
  "rated_opponents": {"count": 4,  "minimum": 6, "full": 10, "status": "insufficient"}
}
```

- `recent_matches.count` is the profile's `history_match_count` and is the single
  source of truth for the history window; no separate `history_coverage` block
  is emitted, so two counts can never disagree.
- `venue_matches.count` counts only the `recent_matches` played at the side's
  venue (`home` team → `home` venue, `away` team → `away` venue).
- `rated_opponents.count` counts the `recent_matches` whose
  `opponent_strength_status` is `rated`.
- `status` is `full` when `count >= full`, `limited` when `count >= minimum`,
  otherwise `insufficient`.

### `teamProfile.availability` (required, typed object)

```json
{
  "status": "unknown",
  "players": [],
  "as_of_utc": null,
  "source_provenance": []
}
```

`status` is one of `confirmed_available`, `confirmed_unavailable`, `doubtful`,
`unknown`. With no availability evidence the engine emits `unknown`; `unknown`
is never reported as available and must not carry confirmed players.

### `teamProfile.tactics` (required object)

```json
{
  "assessment_basis": "unavailable",
  "matches_reviewed": 0,
  "playing_style": null,
  "defensive_structure": null,
  "attacking_approach": null,
  "tactical_compatibility": null
}
```

`assessment_basis` is `measured`, `provisional` or `unavailable`. Populating the
four 0–100 sub-scores requires the archive-based tactical pipeline and the
measured/provisional classification (gap D). Until then v3 carries the typed
block as `unavailable` so the app reports `NO_TACTICS` instead of silently
scoring.

### `historyMatch.opponent_strength`

- `opponent_strength`: number 0–100 or null.
- `opponent_strength_status`: `rated` or `unrated`.
- `opponent_strength_basis`: `points_rate_x100` or `unavailable`.
- `opponent_strength_unavailable_reason`: string or null.

The engine's strength-of-schedule module returns a `weighted_points_rate` on a
0..1 scale. v3 declares the scale explicitly as `points_rate_x100`: the value is
`round(100 * rate, 4)`. A value is never invented. When an opponent cannot be
rated the field is `null` and a non-null reason is always present.

## Relaxed evidence rules apply only to v3

`build_strength_of_schedule_features()` gained an additive
`minimum_matches` parameter (default `10`). With the default, a 6–9 match
opponent is still unrated, so v2 semantics and every existing SoS output are
unchanged. The v3 builder passes the policy's `rated_opponents.minimum` (6), so
a 6–9 match opponent receives an explicitly `limited` rating. The parameter
accepts only 6–10; below six there is no leakage-safe weighting, so a smaller
value is rejected instead of producing an unvalidatable rating.

v3 removes only the `team_profiles_{side}_history_incomplete` blocker when the
`recent_matches` coverage is `full` or `limited`, and records the
`team_profiles.{side}.history_limited` warning instead. Every other blocker is
preserved verbatim.

## Deliberate exclusions

- Tactical sub-scores remain typed but unavailable (gap D).
- `statistics` remains the free-form numeric map. Naming metrics, units and
  per-metric provenance is a separate modelling decision (gap F).
- No probability, score, weight or threshold is introduced or altered;
  `prediction_action_ready` remains false throughout.

## Known real-data blockers

- Tactical evidence sourcing.
- Availability sourcing.
- Per-row retrieval timestamps for strength-of-schedule. The retained snapshot
  records one retrieval time per collection, so the leakage-safe opponent
  rating excludes history whose retrieval time is not before the rated match.
  On real snapshots this yields `rated_opponents: insufficient` with explicit
  reasons rather than an invented rating.
