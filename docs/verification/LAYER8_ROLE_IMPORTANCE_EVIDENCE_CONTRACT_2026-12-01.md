# Layer 8 — role and player-importance evidence contract (1 December 2026)

## Decision

**Evidence requirements defined; player impact remains unvalidated.** This is an offline technical contract only. It does not create a player-importance score, change the 5% model weight, or activate the player-availability feature.

## 1. Identity comes before role

Every record must preserve the source-scoped tuple of provider, provider player ID, provider team ID, competition ID and season ID. Player IDs are not globally unique. A role or importance record is not eligible for later team-impact review until the team and season have exact, approved canonical mappings. Names and fuzzy matches are candidate-generation aids only.

## 2. Keep roster position separate from match tactical role

Two evidence types are distinct:

- **Roster position:** a dated club/competition roster or player-profile position. It describes the registered/squad position, not necessarily the role played in a particular fixture.
- **Match tactical role:** a fixture-specific role supported by the match's formation and lineup/position evidence. A confirmed starting XI is distinct from a predicted lineup. A predicted lineup remains a prediction, not confirmed selection.

The raw provider role code and label must be retained. Mapping to a normalized role family requires a reviewed, auditable decision with source references. The initial role vocabulary is goalkeeper, centre-back, full-back, wing-back, defensive midfield, central midfield, attacking midfield, wide forward and centre forward. Unmapped, ambiguous or rejected role evidence remains blocked.

All source publication and retrieval timestamps used for a pre-match role must be at or before the fixture cutoff; post-kickoff evidence cannot be backdated into a pre-match feature.

## 3. Player importance is not minutes played

Historical minutes and starts describe participation. They do not, by themselves, establish player quality, expected minutes, tactical importance, replacement quality or team impact.

A later importance assessment must have:

1. A pre-kickoff expected-minutes estimate with a dated source and provenance.
2. Performance evidence from metrics whose definitions, units, periods and denominators have been approved. Similar labels are not enough; Layer 7's currently unapproved metrics cannot be treated as validated importance inputs.
3. A replacement comparison tied to the same canonical team, season and role, using evidence rather than squad rank or name similarity.
4. Explicit missingness and uncertainty. The minimum player-match sample-size threshold is deliberately unset until prospective evaluation supports one.

## 4. Availability semantics

Preserve provider status codes and map them only through source-specific, evidence-backed rules. A null injury object does not mean available; absence from a matchday call-up does not prove injury; a call-up does not confirm the starting XI; and a provider expected-return date is not a confirmed return date. Unknown and stale records remain unknown.

## 5. Prospective validation before any score

A candidate impact method must be evaluated chronologically across multiple rounds, with opponent strength, venue, team strength, role, replacement and match context controlled. Two rounds is only the minimum for calling a study multi-round; it is not a sufficient statistical sample-size threshold. A full packet that satisfies the evidence fields remains a review candidate until the method passes independent prospective validation.

## 6. Machine-enforced fail-closed rules

`src/openfooty/layer8_role_importance_contract.py` classifies role and importance evidence without generating scores. The tests cover:

- exact provider-scoped player identity and approved team/season mappings;
- roster position versus match tactical role;
- reviewed versus candidate role mappings;
- confirmed versus predicted lineups;
- post-kickoff evidence rejection;
- historical minutes/starts as context only;
- approved metric semantics and explicit denominators;
- same-team, same-season, same-role replacement evidence;
- multi-round prospective validation.

## Current disposition

The retained Layer 8 evidence still lacks approved player/team/season mappings, an approved source-position mapping, official match-specific tactical-role joins, validated expected minutes, approved performance-metric semantics, replacement-adjusted impact validation and complete suspension/provider-lineage evidence.

The 5% component remains inactive. No player-impact score, training, prediction, imputation, player-specific weights or natural collection was performed. Aggregate reports must continue to exclude player names and free-text injury descriptions.
