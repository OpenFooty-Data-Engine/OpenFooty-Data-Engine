# OpenFootball official roster membership review — 30 November 2026

## Decision

The 156 OpenFootball 2026/27 team/competition/season membership candidates are now confirmed against the retained official competition organiser team lists. The review is strictly membership-only.

| Measure | Result |
|---|---:|
| Membership candidates reviewed | 156 |
| Confirmed memberships | 156 |
| Exact official team-name matches | 55 |
| Explicit one-to-one official name variants | 101 |
| Unmatched official targets | 0 |
| Duplicate official targets within a competition | 0 |
| Canonical identity decisions | 0 |
| Provider source links approved | 0 |
| Aliases accepted | 0 |

The matching rule is exact membership in the official competition team list, or an explicit one-to-one mapping in the retained `explicit_name_variants` catalog. No fuzzy matching, normalization-only approval, or source-ID rewrite was used.

## Registry changes

- All 156 `team_competition_memberships` are now `confirmed`, with reviewer, decision timestamp, official catalog path/blob reference, competition authority, official team name, match basis and source artifact evidence.
- 156 append-only membership approval events were added to the identity registry.
- Canonical teams remain `source_seeded_unreviewed`.
- All 156 OpenFootball source links remain `candidate`.
- No alias records were accepted.
- Canonical UUIDs, legacy IDs, original observed team names, source IDs, source competition IDs and season IDs were preserved.
- Country, association, gender, age group and team-scope fields were not inferred or changed.

## Remaining identity work

The official profile reference index covers 103 of 156 teams; 53 still lack a matched profile reference. The existing profile evidence sweep has 107 extracted profile pages, 103 unique candidate teams covered, and one unmatched Oxford United profile outside this seed. Profile URLs alone do not prove full legal-entity equivalence or team scope. Therefore the canonical identity and provider-link decisions remain pending.

The next identity task is a row-by-row official club-profile and team-scope review, followed by independent provider source-link adjudication. The API Ninjas candidate queue remains separate and unapproved.

## Reproduction

Run:

```bash
python scripts/review_openfootball_official_memberships.py \
  --catalog-git-blob-sha1 3883730e6eeaf0d98656665358bf16c60ed644d1
```

The script is offline. It performs no provider requests, database writes, fixture promotion, prediction, ledger writes or model training. The regression test verifies the committed snapshot and report are reproducible and that identity/source-link states remain pending.
