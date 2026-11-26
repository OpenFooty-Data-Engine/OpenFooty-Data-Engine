# Manual-review team-name alias candidates

The offline reconciliation report now includes candidate pairs for possible team-name variants. Candidate generation is deliberately separate from exact reconciliation.

A candidate requires the same configured target competition, different providers, timezone-aware kickoff instants no more than 24 hours apart, and either:
- an exact home/away side with a similar opposing team name;
- sufficiently similar names for both ordered teams; or
- an exact reversed pairing that needs manual review.

The candidate records include the original provider rows and similarity diagnostics. They are labelled MANUAL_REVIEW_ONLY_NOT_LINKED. They do not affect exact cross-provider match counts, canonical identity, deduplication, source qualification or model readiness.

A human must confirm the alias against official club/competition evidence and record an explicit season-scoped mapping before a candidate can be used in a later reconciliation. No fuzzy match is ever promoted automatically.
