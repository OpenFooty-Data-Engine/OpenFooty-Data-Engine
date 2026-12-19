# FR-06 Forward Readiness Report — 2026-12-19

Forward status: **PARTIAL**

## Classification of all 73 fixtures

| Classification | Count |
|---|---:|
| Cleared | 49 |
| Partially cleared | 0 |
| Still blocked | 24 |
| Baseline ready | 0 |
| Baseline blocked | 73 |

All 49 cleared packages are `LIMITED`, not full `READY`: availability and starting-XI evidence remain unknown.

## By competition

| Competition | Total | Cleared | Partially cleared | Still blocked |
|---|---:|---:|---:|---:|
| de-bundesliga | 8 | 5 | 0 | 3 |
| eng-championship | 11 | 5 | 0 | 6 |
| eng-pl | 10 | 7 | 0 | 3 |
| es-laliga | 10 | 7 | 0 | 3 |
| it-serie-a | 8 | 7 | 0 | 1 |
| it-serie-b | 9 | 5 | 0 | 4 |
| nl-eredivisie | 8 | 6 | 0 | 2 |
| pt-primeira-liga | 9 | 7 | 0 | 2 |

## What cleared

Cleared fixtures: 49. Previous blockers removed:

- `PACKAGE_READINESS_BLOCKED:away:recent_matches`: 5
- `PACKAGE_READINESS_BLOCKED:away:tactics`: 49
- `PACKAGE_READINESS_BLOCKED:away:venue_matches`: 5
- `PACKAGE_READINESS_BLOCKED:home:recent_matches`: 5
- `PACKAGE_READINESS_BLOCKED:home:tactics`: 49
- `PACKAGE_READINESS_BLOCKED:home:venue_matches`: 5

## What remains blocked

24 fixtures remain blocked, all with `INSUFFICIENT_HISTORY`.
The ten-match threshold was not changed.

## Promoted statistics in the approved tactical scope

Canonical statistics total: **8947 rows** across **829 fixtures**.
The table below shows only the five approved tactical metrics; other retained metric families are outside the approved scope.

| Competition | Metric | Rows | Fixtures |
|---|---|---:|---:|
| de-bundesliga | corners | 152 | 76 |
| de-bundesliga | fouls | 152 | 76 |
| de-bundesliga | possession_percent | 152 | 76 |
| de-bundesliga | shots | 152 | 76 |
| de-bundesliga | shots_on_target | 152 | 76 |
| eng-championship | corners | 296 | 148 |
| eng-championship | fouls | 296 | 148 |
| eng-championship | possession_percent | 296 | 148 |
| eng-championship | shots | 296 | 148 |
| eng-championship | shots_on_target | 296 | 148 |
| eng-pl | corners | 190 | 95 |
| eng-pl | fouls | 190 | 95 |
| eng-pl | possession_percent | 190 | 95 |
| eng-pl | shots | 190 | 95 |
| eng-pl | shots_on_target | 190 | 95 |
| es-laliga | corners | 228 | 114 |
| es-laliga | fouls | 228 | 114 |
| es-laliga | possession_percent | 228 | 114 |
| es-laliga | shots | 228 | 114 |
| es-laliga | shots_on_target | 228 | 114 |
| it-serie-a | corners | 196 | 98 |
| it-serie-a | fouls | 196 | 98 |
| it-serie-a | possession_percent | 196 | 98 |
| it-serie-a | shots | 196 | 98 |
| it-serie-a | shots_on_target | 196 | 98 |
| it-serie-b | corners | 176 | 88 |
| it-serie-b | fouls | 176 | 88 |
| it-serie-b | possession_percent | 176 | 88 |
| it-serie-b | shots | 176 | 88 |
| it-serie-b | shots_on_target | 176 | 88 |
| nl-eredivisie | corners | 216 | 108 |
| nl-eredivisie | fouls | 216 | 108 |
| nl-eredivisie | possession_percent | 216 | 108 |
| nl-eredivisie | shots | 216 | 108 |
| nl-eredivisie | shots_on_target | 216 | 108 |
| pt-primeira-liga | corners | 204 | 102 |
| pt-primeira-liga | fouls | 204 | 102 |
| pt-primeira-liga | possession_percent | 204 | 102 |
| pt-primeira-liga | shots | 204 | 102 |
| pt-primeira-liga | shots_on_target | 204 | 102 |

## Ingestion

- Latest status: `INGESTED`
- Rows written in latest run: 110
- Already present rows: 8180
- Matched observations: 829
- Conflicts: 0
- Ambiguous: 0
- Unmatched: 0
- Identity unresolved: 272
- Scope unresolved: 29833

## Scope and approval

- Approved pairs: 55
- Competitions: de-bundesliga, eng-championship, eng-pl, es-laliga, esp-segunda-division, fr-ligue-1, it-serie-a, it-serie-b, nl-eredivisie, pt-primeira-liga, uefa-champions-league
- Metrics: corners, fouls, possession_percent, shots, shots_on_target
- Approval records: 2

## Plan deviation

- The plan proposed 35 pairs; the owner approved 55.
- The owner approved an expanded 55-pair scope after the initial 35-pair approval. No unapproved pair was promoted.
- Two owner-approved team aliases were added after the initial scope approval to resolve remaining tactical-history blockers; the approved scope pairs did not change.

## Limitations

- All cleared packages are LIMITED, not full READY: availability and starting-XI evidence remain unknown.
- The 24 still-blocked fixtures are INSUFFICIENT_HISTORY and are unaffected by statistics promotion.
- The ten-match history threshold and 60/40 weighting are unchanged.
- No model prediction or model-skill claim is made.
