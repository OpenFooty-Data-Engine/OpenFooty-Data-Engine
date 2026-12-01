# Layer 5 — historical results and form offline audit

**Audit date:** 1 December 2026  
**Mode:** Offline analysis of retained artifacts only. No new provider requests or natural collection were performed.

## Primary retained evidence

- Source: `11footy`, release `11footy-2026-11-10`, parser v2.
- Retrieval: `2026-11-24T00:47:47Z`.
- Archive SHA-256: `1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f`.
- Retained artifact: workflow run `45607663382`, artifact `15018312949`.
- Scope: Premier League only, 2025/26 (season 269) and 2026/27 (season 270).

## Results inventory

| Season | Rows | Played | Scheduled |
|---|---:|---:|---:|
| 2025/26 | 380 | 380 | 0 |
| 2026/27 | 380 | 100 | 280 |
| **Active scope** | **760** | **480** | **280** |

A further 9,120 older rows are excluded from normalized feature scope but retained in the raw archive.

The active-scope lifecycle labels are 480 `played` and 280 `scheduled`. This slice contains no `live`, `abandoned`, `postponed`, `cancelled`, `awarded` or `unknown` rows; that is a limitation of this retained slice, not a claim about all providers.

## Integrity and provenance

- 760/760 rows have parseable UTC kickoff and retrieval timestamps, HTTPS source URLs and valid 64-character SHA-256 record hashes.
- 480/480 played rows have non-negative integer home and away scores.
- The retained 11footy slice does not supply `source_updated_at_utc`; the production contract preserves it when present and rejects post-kickoff source updates.
- Duplicate source record IDs: 0.
- Duplicate natural fixture keys: 0.
- Missing played scores: 0.
- No missing scores were imputed.

## Two-season form-window replay

At the retained snapshot time, 270 scheduled fixtures were still future-dated. Ten more were already past-dated but remained labelled `scheduled`; they are not results and are not prediction-eligible.

For the 270 future-dated targets:

- 540 team-side histories were evaluated.
- 540/540 had ten completed matches strictly before target kickoff.
- 5,400 history references passed both kickoff chronology and retrieval-before-target checks.
- Temporal leakage detected: 0.
- Weighted form available: 540/540, using latest five 60% and preceding five 40%.

This verifies the agreed window logic on the retained sample. It does not approve these stale source records for current production predictions.

### Venue-specific history

459/540 team-side samples had at least ten matches at the target venue. 81/540 had only five. The incomplete venue samples belong to Coventry City, Hull City and Ipswich Town, which have no previous-season history in this same Premier League scope. These samples remain incomplete; no other-competition history or imputation was substituted.

## Result semantics and correction evidence

Separate retained evidence provides useful safeguards:

- Official completed-result sample: 35/35 exact pairings and score agreements across five competitions, with zero mismatches.
- OpenFootball/Open-Matchday comparison: 139 matched results, all 139 scores agree; 102 OpenFootball completed rows remain unmatched and unresolved.
- FIFA World Cup 2026: 104/104 fixture pairings and cumulative final outcomes agree; nine after-extra-time results agree; four penalty tallies agree after normalization. Only 95 rows have regulation-time evidence. `Unknown` must not be relabelled as regulation-time, and `AfterPenalties` is a cumulative score rather than the penalty-only tally.

These are retained research reconciliations, not automatic canonical promotion. The production history contract now requires OpenLigaDB history to have exactly one matching completed model-feature observation with explicit `After90Minutes` semantics; raw final scores, `Unknown` and `AfterPenalties` are not accepted on their own. Any correction ID, basis, source URL/hash/license and verification timestamp are retained and checked by both repositories. A correction must predate the target kickoff, and any regulation score must agree with the home/away-oriented goals.

## Model and training controls

All 480 played 11footy rows remain marked as historical training candidates **and** require training review. None is promoted to model features by this audit. All 280 scheduled rows remain prediction-review-required and are not future-prediction candidates in this release.

## Decision

**Offline P4 evidence audit is complete for the retained scope.** The two-season ten-match window and 60/40 weighting are reproducible for the 270 as-of future targets, with zero detected temporal leakage. Incomplete venue samples, stale data, unresolved rows and unverified correction semantics remain explicit.

The audit does not claim full target-competition coverage or authorize model training. The production history producer must consume the new versioned two-season evidence contract and retain exact fixture/result provenance.
