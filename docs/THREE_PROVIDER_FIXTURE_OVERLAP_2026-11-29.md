# Three-provider fixture overlap audit — 29 November 2026

## Retained inputs

| Provider | Workflow run | Artifact | Observations | SHA-256 |
|---|---:|---:|---:|---|
| API Ninjas | [#46052427098](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46052427098) | #15224309620 | 119 | `0f9d4e71291df3b7b82f0ff37e187ea55d6f66b4dc30a2ce945c0cf0d4ffe3f6` |
| Football Charts API | [#46120703887](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46120703887) | #15253072821 | 248 | `96b1bb43e89f8f2bd7227d706440a1cd934cea442f87e8627c725169c60d657d` |
| football-data.org | [#46229697621](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46229697621) | #15297102774 | 94 | `232aabc704a550a0df7cce7765763eb667a80343f459541151b1af72ed8e4125` |

## Provider-level checks

- **API Ninjas:** 63 requests over three dates and 21 competition codes; 119 observations, 119 unique fixture IDs, zero duplicate IDs, zero request errors, zero missing team IDs, zero missing/non-UTC kickoffs, and zero provider-date mismatches. All 119 observations reported `scheduled`. The older trial included MLS; the new daily workflow's project target is 20 competitions and excludes MLS.
- **Football Charts API:** 15/15 requested league endpoints succeeded; 248 fixture keys were unique, with zero duplicate rows. All 248 were marked scheduled. The report contains no native `kickoff_utc` field; all 248 UTC values were derived from the documented UTC contract. This is not empirical timezone verification for every row.
- **football-data.org:** 94 records across eight target competitions; 94 unique event IDs, 94 identity-valid records and 94 explicit UTC kickoffs. Both provider requests returned HTTP 200; the report remained quarantine-only.

## Cross-provider overlap

The audit compares competition, source date and ordered home/away names. It reports two matching levels:

1. **Strict normalized:** Unicode accent folding and punctuation/whitespace normalization only.
2. **Heuristic candidate-only:** strict normalization plus removal of common club suffix/name tokens (`fc`, `cf`, `afc`, `sc`, `ac`, `sv`, `fk`, `cd`, `ud`, `rcd`, `real`, `club`). This is a review heuristic, not an identity crosswalk.

| Provider pair | Strict name/date/order matches | Heuristic candidate pairs | Candidate kickoff matches |
|---|---:|---:|---:|
| API Ninjas ↔ football-data.org | 2 | 11 | 11/11 exact |
| Football Charts ↔ football-data.org | 0 | 15 | 15/15 exact |
| API Ninjas ↔ Football Charts API | 34 | 40 | 40/40 exact |

API Ninjas and football-data.org timestamps are explicit UTC. Football Charts' returned date/time has no native offset field; its time comparisons are interpreted as UTC under the provider's documented contract. Therefore the Football Charts comparisons are contract-based and do not independently prove empirical timezone correctness.

## Interpretation

- The heuristic counts are **candidate overlaps**, not canonical fixture identities. The token-removal pass can collapse distinct club names and must be replaced or confirmed by season-scoped team crosswalks before identity assignment.
- Exact time agreement in these bounded matched samples is encouraging, but it does not prove all records are correct, lifecycle states are equivalent, or upstream data origins are independent.
- A single `scheduled` snapshot does not establish lifecycle. Repeated observations of the same fixture are still required.
- Football Charts model probabilities were not used.
- No canonical ingestion, provider promotion, source-priority change, training, prediction, ledger write or model-weight change was made.

## Reproduction

Download the three artifacts above, then run:

```bash
python scripts/reconcile_three_provider_fixture_artifacts.py \
  --api-ninjas-zip api-ninjas-artifact.zip \
  --football-charts-zip football-charts-artifact.zip \
  --football-data-zip football-data-artifact.zip \
  --output-json diagnostics/three_provider_fixture_overlap_2026-11-29.json
```

The script is offline and makes no provider requests.
