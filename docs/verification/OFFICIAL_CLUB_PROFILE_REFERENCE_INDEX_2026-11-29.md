# Official club profile reference index — 29 November 2026

## Outcome

- 107 official club-profile pages were extracted in the 29 November sweep.
- 106 profile URLs matched a single retained OpenFootball candidate.
- 103 distinct candidate teams are covered by at least one official profile.
- 1 profile references remain unmatched or ambiguous.
- No identity decisions, accepted aliases, confirmed memberships, or provider links were created.

## Coverage by candidate competition

| Candidate competition | Profile references |
|---|---:|
| de-bundesliga | 18 |
| eng-pl | 23 |
| es-laliga | 20 |
| nl-eredivisie | 18 |
| eng-championship | 9 |
| fr-ligue-1 | 18 |

## Interpretation

These are official competition/league profile references and extracted page records. They support discovery of official club display identities, but they do not automatically establish exact legal-entity equivalence, team scope (senior/reserve/youth/women's), or a provider crosswalk. The EFL profile directory is not treated as proof of 2026/27 competition membership unless the profile itself supplies that season context.

The official competition-list candidate audit remains separate evidence for 2026/27 membership. Existing targeted profile evidence is preserved. Unmatched and ambiguous rows remain explicit in the JSON index.

## Guardrails

- Preserve canonical UUIDs and schema-v6 legacy IDs.
- Keep every identity decision pending manual review.
- Do not create aliases, memberships, or provider links from name similarity alone.
- No production writes, model changes, prediction execution, or ledger changes.


## Joined identity-review queue

The 29 November extracted profile index is now attached to the persisted 156-row identity evidence review queue by exact legacy team ID, canonical UUID, competition, season and candidate name.

- 106 official profile references attached to 103 distinct candidate teams.
- 53 of 156 candidates still have no extracted club-profile reference.
- 1 unmatched/ambiguous profile remains explicit.
- The seven previously targeted official evidence packets remain intact.

These entries are navigational profile references only. They do not increase the independent-source-family count, qualify legal-entity equivalence, resolve senior/reserve/youth/women's scope, or approve an identity. All 156 rows remain `evidence_pending` / `not_reviewed`; all provider-link, membership-confirmation and alias-acceptance permissions remain false.

The offline builder accepts the retained index through `--official-profile-index`. It checks exact candidate scope and published index totals, preserves unmatched rows, and fails closed on unknown or mismatched candidates.
