# Canonical team history profiles v1

The prediction response v2 producer builds team history profiles from the retained
schema-v6 CSV snapshot. This is a read-only projection; it does not collect data,
mutate canonical datasets, approve identities, or execute predictions.

## Inclusion requirements

A history match is included only when all of the following hold:

1. Its fixture row matches the exact source, competition and season being used for
   the selected fixture.
2. The subject team's source identity resolves to the requested canonical team
   through an approved source link, and the canonical team is
   `evidence_reviewed`.
3. The opponent resolves through exactly one approved source link in the same
   source/competition/season scope, and its canonical team is
   `evidence_reviewed`.
4. Fixture status is explicitly completed and result status is explicitly final.
5. Kickoff converts to an exact UTC timestamp using the fixture's explicit local
   date, local clock and IANA timezone; the match kickoff is before the selected
   fixture kickoff.
6. Exactly one result row exists for the fixture, with non-negative integer
   home and away scores.
7. Both fixture and result rows have valid source/retrieval provenance.

Duplicate fixture identities, duplicate result rows, missing scores, unresolved
opponents, missing provenance, future fixtures and cross-scope rows are excluded.
Available match statistics are included only when the value is finite, the
statistic name is present and its provenance is valid. Missing statistics remain
absent; no values are imputed.

## Profile shape and readiness

Each v2 profile contains the canonical team UUID, team name, profile version,
history match count, explicit completeness boolean, up to the ten most recent
qualifying matches (ordered oldest-to-newest), availability (null until
separately evidenced), and source provenance. The schema rejects undeclared
match/provenance fields. Each match preserves its source-native fixture ID, UTC
kickoff, home/away venue, canonical opponent UUID, opponent name, non-negative
integer goals for/against, numeric statistics and at least fixture/result
provenance records.

Ten verified completed matches are required for full history. Fewer than ten
matches may be returned as partial evidence, but the response adds a
`history_fewer_than_10_verified_completed_matches` diagnostic and blocks that
team's history readiness. This does not approve model readiness: all seven model
component scores and prediction action remain blocked until separately approved
evidence is supplied.

## Boundaries

- No provider calls or natural collection.
- No automatic identity matching or promotion.
- No cross-competition, cross-season or cross-provider joins.
- No imputation, score correction, opponent-strength estimation or tactical
  inference.
- The existing v1 response and legacy app adapter remain unchanged.


## Contract invariants

- `profile_version` is `openfooty-canonical-team-history-profile-v1`.
- `history_match_count` must equal the number of serialized recent matches.
- `history_complete` is true if and only if exactly ten matches are present.
- The response schema allows partial history (0–9 matches) but never more than ten.
- Match kickoff timestamps must be strictly increasing; duplicate source fixture
  IDs are rejected.
- Each match must contain at least two provenance records (fixture and result).
- Both repositories pin the same v2 schema. The app validates the same metadata
  and chronological invariants before mapping evidence.
