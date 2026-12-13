# Layer 6 — standings reconstruction v1

**Status:** technical reconstruction foundation implemented; official scope adjudication and ranking remain open.

## Engine ownership

The engine builds `openfooty-standings-reconstruction-v1` from caller-supplied retained evidence. It performs no provider requests, natural collection, database writes or canonical promotion.

The builder accepts any number of teams and fixtures. There is no minimum, maximum, daily target or highlight-based acceptance rule.

## Inclusion policy

A match contributes only when all of the following are true:

- Exact competition and season match the requested scope.
- Fixture and result lifecycle are explicitly final.
- Both participant IDs resolve to distinct teams in the supplied team registry.
- Kickoff and result publication timestamps are timezone-aware and strictly no later than the requested as-of boundary (kickoff must be strictly before it).
- Result scores are non-negative integers.
- Provenance has source ID, source-record ID, lowercase SHA-256 record hash, HTTPS source URL, retrieval timestamp and explicit `VERIFIED` status.
- Retrieval is no later than the evidence-knowledge cutoff; a supplied source-update timestamp is no later than the standings as-of cutoff.

Invalid, duplicate, ambiguous, live, postponed, abandoned, awarded-without-final-score, future and otherwise out-of-scope records are excluded with machine-readable reasons. No score, timezone, fixture identity or missing result is inferred.

## Derived team performance

For every supplied team, the output contains overall, home and away:

- Played, wins, draws and losses
- Goals for and against
- Goal difference
- Clean sheets

Home and away components are independently derived from the same accepted match rows and must sum exactly to overall totals.

## Points and ranking safeguards

- Points are calculated only when the caller supplies an explicitly verified competition points rule and evidence reference. The rule values are carried in the contract so the consumer can independently recompute the arithmetic.
- Points after deductions are exposed only when the official deduction register is explicitly complete at the same as-of instant and passes the existing P3 evaluator.
- Final points additionally require a complete official result-register record for the same competition, season and as-of instant, no excluded match rows and as-of-known event evidence.
- A provider table or an empty event list is not proof of a complete result or deduction register.
- Table position and opponent strength remain null in v1. Competition-specific tie-break evaluation and complete opponent-table coverage are not yet integrated.
- `canonical_standings_eligible` and `model_feature_eligible` remain false. P8 owns later feature activation.

## Contract

- Schema: `contracts/standings-reconstruction.v1.schema.json`
- Builder: `src/openfooty/layer6_standings_reconstruction.py`
- Tests: `tests/test_layer6_standings_reconstruction.py`

The app must consume this artifact read-only and pin the byte-identical schema. No prediction weights or existing ten-match form rules are changed.
