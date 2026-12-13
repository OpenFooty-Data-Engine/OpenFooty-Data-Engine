# Canonical team history profiles and two-season evidence

The prediction response v2 producer builds team history from the retained
schema-v6 CSV snapshot and reviewed identity registry. This is a read-only
projection; it does not collect data, mutate canonical datasets, approve
identities, train the model or execute predictions.

## Active history scope

For a selected fixture, the engine uses only:

1. The selected fixture's exact competition and current season.
2. The immediately preceding season for that same competition, when it is
   uniquely resolved from the retained `seasons.csv` catalogue.

The previous season is selected by its explicit start/end dates. Missing or
ambiguous season metadata does not trigger a guess or older-season fallback.
The engine returns an explicit missing-field diagnostic and uses only the
current season evidence available in the snapshot.

The v2 home/away evidence sub-contract records the current season ID, previous
season ID (or null), active season IDs, and each history match's own season ID.
The existing `team_profiles` v1-shaped profile is preserved for compatibility;
the season-specific evidence is carried in
`home-away-performance-evidence-v2`.

## Inclusion requirements

A history match is included only when all of the following hold:

1. Its fixture row matches the exact source and competition and belongs to the
   selected current season or its immediately preceding season.
2. The subject team's source identity resolves to the requested canonical team
   through an approved source link scoped to that exact source, competition and
   match season; the canonical team is `evidence_reviewed`.
3. The opponent resolves through exactly one approved source link in the same
   source/competition/match-season scope, and its canonical team is
   `evidence_reviewed`.
4. Fixture status is explicitly completed and result status is explicitly final.
5. Kickoff converts to an exact UTC timestamp using the fixture's explicit local
   date, local clock and IANA timezone; the match kickoff is before the selected
   fixture kickoff.
6. Exactly one result row exists for the fixture, with non-negative integer
   home and away scores.
7. Fixture and result rows have source IDs, source record IDs, HTTP(S) source URLs,
   retrieval timestamps and valid 64-character SHA-256 record hashes. When a
   source-updated timestamp is supplied, it must also predate the target kickoff.

Duplicate fixture identities, duplicate result rows, missing scores, unresolved
opponents, invalid hashes, missing provenance, future fixtures and out-of-scope
season/competition rows are excluded. Available match statistics are included
only when the value is finite, the statistic name is present and its provenance
is valid. Missing statistics remain absent; no values are imputed.

## History and form policy

- Maximum history window: ten completed matches per team.
- Match order in the evidence contract: oldest-to-newest.
- Form order: latest five are the final five records; preceding five are the
  five immediately before them.
- Latest five weight: 60%.
- Preceding five weight: 40%.
- Weighted features are null unless all ten verified matches exist.
- Venue-specific samples are computed only from matches played at the relevant
  venue. Incomplete samples remain incomplete and are never filled with
  cross-competition history or imputed values.
- Every included match preserves fixture and result provenance, including the
  source record hashes and any retained raw/correction reference.

The engine emits descriptive results-based features only. It does not calculate
a final prediction score, change model weights, infer opponent strength, or
redistribute missing component weights.

## Profile shape and readiness

Each team profile contains the canonical team UUID, team name, profile version,
history match count, explicit completeness boolean, up to ten qualifying matches
(ordered oldest-to-newest), availability (null until separately evidenced),
and source provenance. The compatibility profile omits season metadata from its
legacy match view; the versioned v2 home/away evidence carries the exact season
for every match.

Ten verified completed matches are required for full history. Fewer than ten
may be returned as partial evidence, but the response adds a
`history_fewer_than_10_verified_completed_matches` diagnostic and blocks that
team's history readiness. This does not approve model readiness: all seven model
component scores and prediction action remain blocked until separately approved
evidence is supplied.

## Result semantics and correction boundaries

A generic completed/final lifecycle label is not sufficient to infer regulation
time, extra time or penalty semantics. Source-native result type meaning must be
preserved. For OpenLigaDB, the profile builder never uses the raw
`results.csv` score by itself. It requires exactly one matching
`model_feature_match_observations.csv` row with `model_feature_status=completed`
and an explicit `model_feature_score_json.result_type=After90Minutes`. Missing,
ambiguous, incomplete or `Unknown` semantics exclude the result from history.
`AfterPenalties` is a cumulative post-shootout score rather than the
penalty-only tally.

When an OpenLigaDB model-feature row carries a correction, the evidence preserves
the correction ID, basis, source URLs, source blob hash when supplied, source
license when supplied, verification timestamp and model-feature row hash. The
correction must be verified before the selected fixture kickoff. If a regulation
score is included, its home/away orientation must agree with the team-side goals.
The app independently validates the same lineage. The engine consumes a
verified correction; it does not invent one or silently change the source row.
For other providers, only normalized `provider_final` scores are eligible
until a provider-specific, provenance-backed regulation-score contract is
implemented; unsupported or unknown result semantics are excluded.

## Boundaries

- No provider calls or natural collection.
- No automatic identity matching or promotion.
- No cross-competition or cross-provider joins.
- Cross-season history is limited to the selected season and its immediately
  preceding season only.
- No imputation, guessed timezone, score correction, opponent-strength
  estimation or tactical inference.
- The app consumes the versioned evidence read-only; no engine storage writes.
- The existing profile version remains
  `openfooty-canonical-team-history-profile-v1`; the new sub-contract is
  `home-away-performance-evidence-v2`.

## Contract invariants

- `history_match_count` equals the number of serialized recent matches.
- `history_complete` is true if and only if exactly ten matches are present.
- The response schema allows partial history (0–9 matches) but never more than
  ten.
- Match kickoff timestamps are strictly increasing; duplicate source fixture
  IDs are rejected.
- Each match contains at least two provenance records (fixture and result).
- The v2 evidence schema enforces current/previous season scope, source hashes,
  chronology, venue summaries and the 60/40 form calculation.
- The app pins and independently validates the same v2 evidence schema and
  selected fixture/team identities.
