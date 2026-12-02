# P12.2 — retained cross-source fixture candidate registry

## Purpose

Build a review-only candidate registry from the already-retained 11footy and OpenFootball artifacts. This is not a new collection run and does not create canonical fixture IDs or approve source links.

## Retained source inputs

- 11footy workflow run `45607663382`, artifact `15018312949`, name `11footy-offline-two-season-scope-45607663382`; retrieved `2026-11-24T00:47:47Z`.
- OpenFootball workflow run `46634223094`, artifact `15481630152`, name `openfooty-csv-46634223094`; the EPL source rows carry their retained retrieval timestamps (the artifact was generated 1 December).
- 11footy source-to-canonical team mappings are the 20 rows in `data/identity/11footy_epl_2026-27_source_link_candidates.v1.json`. All remain candidates and unapproved.
- OpenFootball 2026/27 EPL team links are taken from the reviewed identity registry and must be approved there.

## Matching method

1. Scope both sources to the 2026/27 Premier League only.
2. Map 11footy source team IDs through the 20 candidate rows to canonical team UUIDs.
3. Map OpenFootball source team IDs through approved OpenFootball identity links to the same canonical UUIDs.
4. Require exact ordered canonical home/away team pairing. No reversed pair, name-only join, date-only join or fuzzy match is accepted.
5. Compare 11footy UTC kickoff to OpenFootball local kickoff interpreted with `Europe/London`, the competition timezone explicitly reported by 11footy.
6. Record the timezone derivation as `CROSS_SOURCE_COMPETITION_ASSUMPTION` and `kickoff_assumption_review_status=UNREVIEWED`. The OpenFootball source itself has a blank timezone field; the assumption must be explicitly reviewed before any link can be approved.

## Retained comparison result

The offline reproduction against the retained artifacts found:

- 380 11footy fixtures and 380 OpenFootball fixtures in the scoped season.
- 380/380 ordered canonical team pairings matched uniquely.
- 329 exact UTC kickoff matches after the documented Europe/London assumption.
- 51 kickoff conflicts.
- 0 unmatched or duplicate source fixtures.

The 329 exact matches are emitted as `candidate`; the 51 kickoff conflicts are `blocked`. Every row retains both source namespaces, source fixture IDs, source competition/season IDs, record SHA-256 hashes, retrieval timestamps, source kickoff values, canonical competition/season and ordered canonical team UUIDs.

## Approval and readiness rules

- No canonical fixture UUID is minted; `canonical_fixture_id=null` for every row.
- No reviewer metadata is supplied.
- No row is approved. The 329 exact links remain candidates because the 11footy team links are not approved and the OpenFootball timezone interpretation is unreviewed.
- The 51 kickoff conflicts remain blocked and cannot be approved under this contract.
- The app consumes only `approved` links from the bundle-bound registry. Candidate/blocked rows never activate SoS.
- ADP-01 freshness is assessed separately; the 11footy source snapshot is older than 24 hours and remains stale for current readiness.

## Side effects

Provider requests: 0. Database writes: 0. Natural collection: 0. Crosswalk approvals: 0. Canonical fixture IDs created: 0. Predictions: 0. Training runs: 0.
