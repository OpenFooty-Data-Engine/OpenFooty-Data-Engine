# OpenFootball identity evidence review queue — 29 November 2026

> **30 November membership update:** The membership dimension of this historical queue has been superseded by `data/identity/openfootball_seed_2026-11-29/official_membership_decisions.v1.json`. All 156 2026/27 team/competition/season memberships are confirmed against the official competition roster catalogue (55 exact names, 101 explicit one-to-one variants). Canonical team identity, source-link approval and alias acceptance remain pending; this update does not convert roster membership into identity approval.

## Outcome

All 156 persisted source-seeded teams have been triaged into an evidence-pending review queue. This is not a positive identity review: the retained source evidence contains one source family only, all 156 source-native record IDs are blank, and all 156 gender and age-group values are blank. No independent official identity evidence is attached to the seed snapshot.

## Queue disposition

Every row retains its persisted opaque canonical UUID and exact schema-v6 legacy ID. Each row records the exact OpenFootball source name, source country string, source URL, source-row SHA-256, retrieval time, competition-season fixture context and appearance count.

All 156 rows are marked:
- `identity_review_status=evidence_pending`
- `identity_decision=not_reviewed`
- `official_evidence_source_count=0`
- `membership_decision=candidate_fixture_participation_only`
- provider-link, membership-confirmation and alias-acceptance permissions all false.

No country alpha-2, association, gender, age-group or senior/reserve/youth/women's scope is inferred. No canonical UUID is regenerated.

## Evidence required to advance a row

1. An official competition or national-association team list for the exact season.
2. An official club identity page or association club register.
3. Evidence that the team scope is correct, particularly senior vs reserve, youth and women's distinctions.

Evidence URLs, publication dates, exact claims and source-family independence must be recorded per row. Fixture participation and an OpenFootball entry are not official membership evidence. Similar names alone are not enough for a provider link or alias.

## Next review sequence

Review by competition, starting with the eight current contexts (Bundesliga, Championship, Premier League, La Liga, Ligue 1, Serie A, Eredivisie and Primeira Liga). For each row, record the official evidence and reviewer decision independently. Keep the row pending if the source is unavailable, scope is unclear, or competing identities exist.

API Ninjas Batch A remains governed separately by Issue #958: no live calls without a new request budget; each native team ID requires at least two distinct retained API Ninjas fixture observations and explicit identity/scope review before a link can be approved.

## Safety

The queue is a review aid only. It does not create source links, accept aliases, confirm memberships, promote identity status, write to a production database, change schema-v6, or alter app/model/prediction behaviour.
