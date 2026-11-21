# Layer 9 replicated event-context audit — 2026-11-21

## Executive summary

The latest offline audit confirms that the event-context validator is preventing weak or wrong-event evidence from being treated as fixture corroboration. The public packet contained 68 cases; 40 matched fixtures in the frozen 1,001-fixture sample. Those 40 fixtures have all six fields checked, while the other 961 sampled fixtures have no checked fields.

Of 295 evidence observations, 57 are eligible for fixture-identity corroboration: 50 same-event and 7 explicitly linked rescheduled-same-event observations. Another 18 are different-event, 24 have insufficient context, and 196 have not been assessed. Different-event and insufficient-context evidence cannot support `match` or `alias_only` outcomes.

**The audit is not prediction-ready.** All six field-level population estimates and confidence intervals remain unavailable because 961 of 1,001 sampled fixtures have no adjudicated fields. The audit has seen 50 source families, but **zero have been verified independent** of SportsAPI Pro.

## Run and reproducibility

- Repository: [OpenFooty-Data-Engine](https://github.com/CyGhJa002/OpenFooty-Data-Engine)
- Audit workflow: [Run #44892582038](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44892582038)
- Private artifact: [sportsapipro-replicated-event-context-audit-44892582038](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44892582038/artifacts/14702292425)
- Artifact ID: `14702292425`; expiry: 2026-12-21
- Artifact ZIP SHA-256: `b41f8f6cb9d6e9ad2526d73cea8bef9f78c36a12f25a44b0e09bae8fe1d756cc`
- Source qualification run: `44799888244`; deterministic seed: `20261121`
- Evidence packet SHA-256: `1cd63ae31e2dfc26941ba94e38f4abd67a1998a3003a2669963d6856079a5e32`
- Frozen frame SHA-256: `d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec`
- Sample manifest SHA-256: `b2f832e8f9457af564428309adffadb1b6fc7eff3072d7778dba04ef5c0ed321`
- Allocation SHA-256: `6ff532ba6514f1d594e3ea9681d0fe55f425c12340a1a0ac47cba05a95529139`

The artifact ZIP digest was checked against the downloaded ZIP, and the packet digest in the artifact matches the packet preserved by the workflow. The audit was offline and made no SportsAPI Pro requests.

## Sample design and verification coverage

| Measure | Result |
|---|---:|
| Frozen eligible frame | 6,149 |
| Sampled fixtures | 1,001 |
| Strata | 548 |
| Strata sampled twice | 453 |
| Non-census replicated strata contributing variance | 382 |
| Census strata | 166 |
| Singleton census strata | 95 |
| Two-unit census strata | 71 |
| Public evidence cases supplied | 68 |
| Cases matching this sample | 40 |
| Cases outside this sample | 28 |
| Fixtures with all six fields checked | 40 |
| Fixtures with no fields checked | 961 |
| Checked field outcomes | 240 |
| Not-checked field outcomes | 5,766 |
| Total field outcomes | 6,006 |
| Source families seen | 50 |
| Source families verified independent | **0** |
| Provider requests during audit | **0** |

The 453 strata sampled twice comprise 382 non-census replicated strata plus 71 two-unit census strata. The 95 singleton strata are also censuses. This is a pilot replicated design: two observations per non-census stratum permit a within-stratum variance calculation but do not guarantee precise estimates or nominal normal-approximation interval coverage.

## Event-context results

| Derived state | Evidence observations |
|---|---:|
| Same event | 50 |
| Explicitly rescheduled same event | 7 |
| Different event | 18 |
| Insufficient context | 24 |
| Not assessed | 196 |
| **Total** | **295** |

Only `same_event` and explicitly linked `rescheduled_same_event` observations are eligible for fixture-identity corroboration: 57 in total. Different-event and insufficient-context evidence cannot support `match` or `alias_only` outcomes. Legacy evidence without event-context metadata remains `not_assessed`; it is not silently promoted.

## Field outcomes — descriptive only

Raw mismatch rates below are calculated only among decided, adjudicated cases for each field. They are **not** design-based population estimates.

| Field | Decided cases | Mismatches | Raw mismatch rate | Uncertain | Not found |
|---|---:|---:|---:|---:|---:|
| Home team | 36 | 2 | 5.56% | 4 | 0 |
| Away team | 35 | 1 | 2.86% | 5 | 0 |
| Competition | 33 | 0 | 0.00% | 7 | 0 |
| Country | 34 | 0 | 0.00% | 6 | 0 |
| Kickoff UTC | 29 | 6 | 20.69% | 9 | 2 |
| Status | 29 | 2 | 6.90% | 9 | 2 |

Every field has 961 `not_checked` outcomes. Missing values are neither dropped nor imputed. The confidence-interval status is `NOT_ESTIMABLE_INCOMPLETE_FIELD_VERIFICATION`; every field/category estimate is `NOT_ESTIMABLE_INCOMPLETE_VERIFICATION`; and `prediction_ready=false`.

The separate status-adjudication summary classifies 16 fixtures: 3 awarded, 2 postponed and 11 scheduled. The other 985 sampled fixtures remain unclassified in that summary.

## Identity-resolution queue

The offline identity register contains 126 entries: 28 competitions, 21 countries, 17 fixtures and 60 teams. Its 126 entries are classified as 59 `alias_resolved` and 67 `evidence_supported`.

A separate unresolved queue contains 5,382 items:

| Queue status | Items |
|---|---:|
| Unverified | 4,579 |
| Missing season metadata | 730 |
| Held uncertain | 43 |
| Ambiguous | 12 |
| Held conflict | 12 |
| Alias review | 5 |
| Missing source identifier | 1 |
| **Total** | **5,382** |

By entity type, the queue contains 1,934 team, 984 fixture, 974 fixture-status, 730 competition-season, 641 competition and 119 country items. These are identity-resolution queue items across different entity types, not 5,382 unique fixtures. Missing season metadata and unverified identities should be handled before any canonical promotion.

## Case update: Sporting Lagos vs Rivers United

The apparent media conflict is chronological:

1. [PUNCH, 8 November](https://punchng.com/sporting-rivers-united-clash-postponed-indefinitely/) reported the NPFL's initial indefinite postponement, with a new date to follow.
2. [Sporting Lagos's official Instagram post, 13 November](https://www.instagram.com/p/DfsQ7swN37M/) later confirmed rescheduling to Wednesday, 2 December 2026.
3. The [official club fixtures page](https://www.sportinglagos.com/matches) now lists Rivers United on 2 December at 10:00 at Onikan Stadium.

The club page does not state a timezone. The provider's sampled row is 21 November 2026 at 18:00 UTC. The first-party material confirms the later club schedule, but does not provide a timezone-normalized old-to-new link proving that the 21 November provider row is the same event. The validator therefore retains `insufficient_context`; the evidence does not promote the provider's home/away, competition, kickoff or status fields to corroborated matches.

The 50th source family, `unresolved:sportinglagos`, is recorded separately. It is a primary participant-club publisher, but its upstream data independence from SportsAPI Pro remains unknown.

## Source provenance and next priorities

- Latest audit source families seen: 50; verified independent: **0**.
- All source-family independence statuses remain `unknown`.
- Page-level publisher review is not proof of independent upstream data lineage.
- EPS Rethymnou's official homepage explicitly credits Sofascore for its live-score/fixture widget. For those observations, EPSR and Sofascore are dependent publishers and must not be counted as two independent sources. This does not establish the upstream lineage of Sofascore relative to SportsAPI Pro.
- The HKFA review records historical AFC Competition Management System adoption and a Genius Sports partnership; continued use by HKFA's current 2026/27 fixture page is not established.

Next priorities:
1. Investigate upstream data lineage and shared vendors across the 50 source families. Do not upgrade independence without evidence of independently produced or obtained fixture data relative to SportsAPI Pro.
2. Resolve canonical source-family IDs and clear the 5,382-item identity queue, prioritizing 730 missing-season-metadata items and 4,579 unverified items. Keep governing bodies, regional associations, clubs, media publishers and aggregators distinct.
3. Assess the 196 event-context observations still `not_assessed` and resolve the 24 `insufficient_context` observations only when source-observed competition, home/away order and timezone-aware kickoff are available.
4. Continue the QSL, FSS, FSHF and Austrian Bundesliga extraction adjudications; do not overwrite the frozen provider frame.
5. Expand field verification beyond the 40 fully checked fixtures. The 961 fixtures with no checked fields remain pending. Do not estimate population accuracy until the relevant field's sample adjudication is complete or a separately specified nonresponse method is validated.
6. Repeat the offline audit after accepted evidence/code changes and preserve the source run, frame, allocation, manifest, evidence-packet and artifact hashes.

## Authorization boundary

- `provider_requests_attempted=0`
- `canonical_ingestion=false`
- `model_use_authorized=false`

No production source was activated. No prediction or model-training use is authorized by this report.
