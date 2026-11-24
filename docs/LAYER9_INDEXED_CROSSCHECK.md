# Layer 9 indexed cross-source verification

## Goal

Reduce the time spent locating useful cross-check evidence without weakening the Layer 9 rules in the project specification. The engine indexes retained evidence by fixture and field, groups observations by source family, and ranks source-family pairs for review.

## Offline command

`python scripts/build_identity_crosscheck_report.py --manifest PATH --records PATH --output PATH`

Inputs are the already-retained private sample manifest and verification records. The command performs no HTTP requests, provider calls, scraping, or source discovery. The report is added to the private stratified audit artifact as `identity_crosscheck_candidates.json`.

## Matching algorithm

1. Validate that the verification records cover the exact manifest event IDs. Reject missing or duplicate IDs.
2. Visit the six Layer 9 fields (home team, away team, competition, country, UTC kickoff, and status).
3. Admit only evidence whose event context is explicitly `same_event` or `rescheduled_same_event`. Different-event, insufficient-context, and unassessed observations are excluded from pair comparisons.
4. Group evidence by documented `upstream_family_id` when present; otherwise group by `source_family_id`. Preserve the publisher family and source ID separately. If lineage is not documented, retain the unresolved family and unknown independence.
5. Generate candidate pairs only between distinct source families for the same event and field. This indexed process avoids comparing every observation against every other observation across the full dataset.
6. Compare normalized text without modifying original evidence. Team and competition name differences are `name_variant_review`, not automatic conflicts. Narrative status descriptions are not compared unless both normalize to a recognized controlled status. Country values are compared by country text (or the final comma-delimited country component); differing country labels are held as variants for review rather than asserted as conflicts.
7. Parse kickoff times only when an explicit UTC offset or supported unambiguous timezone is present. Up to 60 seconds is agreement, up to one hour is a near-match requiring review, and larger differences are conflicts. Local times without a timezone remain not comparable; no timezone is guessed.
8. Rank pairs by repeated event coverage, field agreement, name variants, near-matches and conflicts. The report retains source IDs, URLs, timestamps, event context, field values and each comparison.
9. Award independent corroboration credit only when both source-family records already carry the explicit status `verified_independent`. Unknown lineage remains unknown.

## Safety rules

- Candidate generation is not identity adjudication.
- No automatic identity promotion is performed; `automatic_identity_promotions` is always zero.
- No candidate can change a canonical ID, original observation, conflict, or source-family status.
- Two different domains, publishers, source IDs, or matching values do not prove independent upstream data. Field-level shared-upstream evidence takes precedence over publisher separation for that field.
- Same-family sources never count as independent corroboration.
- Near kickoff matches and disagreements are surfaced, never silently corrected.
- The report keeps `canonical_ingestion=false` and `prediction_ready=false`.
- Existing raw observations and hashes remain untouched.

## How this speeds up the review

Instead of manually opening every source record and trying to discover which sources overlap, reviewers receive a ranked list of the source-family pairs that have the most same-event evidence and the greatest field coverage. The highest-value pairs can be reviewed first for publisher/feed attribution. Repeated evidence is grouped, and source-family pairs with conflicts are made visible early.

The algorithm accelerates evidence triage; it cannot manufacture missing evidence or prove technical independence. The unresolved queue must remain honest until the supporting source documentation and event-level checks are complete.

## Acceptance tests

`tests/test_identity_crosscheck.py` verifies Unicode-safe normalization, same-event filtering, distinct-family pairing, independence-credit rules, conflict preservation, alias-aware text comparison, timezone-aware kickoff comparison, and exact sample coverage. The workflow runs this report offline and uploads it with the private audit artifact.

## Scope boundary

This implementation uses only already-retained artifacts. It does not contact SportsAPI Pro or any other provider, change provider switches, request permissions, import historical seasons, promote a source, or enable training/prediction.

## Layer 9 acceptance gate

`scripts/validate_layer9_acceptance.py` checks the project PDF's explicit Layer 9 acceptance criteria against the retained register, unresolved queue, six-field verification records and cross-check report:

- ambiguous records remain held and have no canonical link;
- every verified identity mapping has evidence references and an original-observation hash;
- original-observation hashes remain present across the identity register and unresolved queue;
- real cross-source comparisons exist, and candidate pairs remain held rather than promoted;
- canonical ingestion and prediction remain disabled.

The unresolved queue is not required to be empty. The project PDF explicitly requires maintaining that queue and holding ambiguity; it does not require guessing away unresolved identities. Likewise, independent confirmation is used where available, but unknown lineage is not promoted or treated as independent. Zero verified independent source pairs is therefore reported as open data-quality work, not silently converted into a pass or used to promote records.

The acceptance result means the identity-verification layer meets its defined safe behavior. It does **not** mean all football records are verified, and this report does not perform canonical writes. Public accessibility grants blanket permission for private collection, analysis, training, evaluation and prediction; field-level identity and lineage uncertainty must remain explicit rather than being treated as a source-level permission hold.
