# Fixture identity review queue — offline design

## Purpose

Create a fixture-first work queue from the existing Layer 9 identity register and unresolved identity queue. The output is a focused view of retained sample fixtures, their four required identity dependencies (home team, away team, competition and country), their fixture-level resolution state, and the separate fixture-status adjudication.

## Data and lineage

The builder consumes only the private artifacts already produced by `build_identity_resolution_queue.py`:

- `identity_resolution_register.json`
- `unresolved_identity_queue.json`

The two inputs must have identical `source_id`, `frame_sha256` and `sample_size`. The output includes resolved and unresolved fixture records so the audit scope remains complete. Original fixture observations, evidence references and observation hashes are preserved.

## Review rules

- Team identity is checked separately for the exact source-native team ID and country scope.
- Competition and country identity are checked as separate dependencies.
- A fixture identity gate is ready only when both teams, competition and country already have evidence-supported or alias-resolved canonical mappings.
- A fixture is not promoted by this queue builder. It only reports the current register/queue state.
- Fixture identity and fixture-status adjudication remain separate. A fixture can have a resolved identity and an unresolved status, or vice versa.
- Design weight is copied only when it is a finite, non-negative number. Missing or invalid weights remain null; weight affects review ordering only and is never identity evidence.
- Conflicts or uncertain identity dependencies are high priority; alias/missing-metadata cases are medium; otherwise unresolved cases are low.
- Exact source-native IDs are used. Names are display-only and are never fuzzy-matched.

## Output

The CLI writes `fixture_identity_review_queue.json` with one item per sampled fixture, including:

- event ID, fixture name, competition, country and UTC kickoff;
- fixture resolution status and any canonical fixture ID already present;
- home-team, away-team, competition and country identity-gate details;
- separate fixture-status outcome and review flag;
- design weight, evidence references, original observation and hash;
- review-required flag and review priority.

The summary reports total fixtures, identity-gate-ready fixtures, identity review requirements, status review requirements, priority/status counts and missing design weights.

## Safety boundary

This is an offline, read-only derivative. It makes zero provider requests, does not alter the source register or unresolved queue, does not approve team identities, does not create fixture mappings, does not write to production, and does not change model or prediction state. It does not authorize downstream use.
