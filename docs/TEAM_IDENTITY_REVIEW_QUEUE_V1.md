# Team identity review queue v1

> 30 November 2026 update: the 156 OpenFootball 2026/27 competition memberships are now confirmed from official competition rosters. This queue remains open for canonical identity, official club-profile and provider-link review. See `docs/verification/OPENFOOTBALL_OFFICIAL_ROSTER_MEMBERSHIP_REVIEW_2026-11-30.md`.

The identity review queue is a deterministic, read-only projection of candidate source links from a validated identity registry snapshot.

## Generate

```bash
python scripts/build_identity_review_queue.py \
  --snapshot data/identity/openfootball_seed_2026-11-29/identity_registry.v1.snapshot.json \
  --generated-at-utc 2026-11-29T20:00:00Z \
  --output reports/identity/team_identity_review_queue.v1.json
```

Supply the actual UTC generation timestamp when running the command; the example timestamp is illustrative.

## Queue contents

Each candidate is grouped by exact source, competition and season scope. The record includes its canonical team UUID/name, source-native team ID, observed team name, decision basis, source-link evidence references and canonical-team evidence references.

## Review boundary

- Candidate links remain candidates.
- Source-seeded canonical teams remain unreviewed.
- Reviewer and decision timestamp remain null.
- No approval, rejection or identity promotion is performed.
- No aliases are inferred and no cross-provider identity is joined.
- No provider requests, natural collection or canonical dataset writes occur.

The queue is a human review aid, not a substitute for reviewing the cited evidence. A separate deliberate registry update is required to approve any team identity or source link.
