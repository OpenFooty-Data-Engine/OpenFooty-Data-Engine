# DataSportsAPI official match-statistics audit — 27 November 2026

## Result

**Pass for one match and two metric families only.** The retained DataSportsAPI statistics response for Newcastle United 2–2 Arsenal was compared with the Premier League's official Matchweek 11 live reporting.

| Scope | Result |
|---|---:|
| Fixtures | 1 |
| Metric families | 2 |
| Periods | 3 |
| Metric-period comparisons | 6 |
| Home/away scalar values | 12 |
| Exact matches | 12/12 |
| Conflicts | 0 |

## Match and evidence

- Competition: Premier League
- Fixture: Newcastle United 2–2 Arsenal
- Kick-off: 21 November 2026, 17:30 UTC
- DataSportsAPI event ID: `201329`
- Official evidence: [Premier League Matchweek 11 Saturday live reporting](https://www.premierleague.com/en/matchweek/2026_11/blog/saturday?tab=reporting)
- Provider raw response: `raw/fixture_statistics_201329.raw`
- Provider request: `https://api.datasportsapi.com/v2/fixtures/201329/statistics`
- Retrieved: `2026-11-27T07:13:29.550275Z`
- Raw-body SHA-256: `01add73f6c99aee97f677259b77d7a012da9ad8e7d921e58cd77145709dd05e9`

## Field comparisons

The official live report states that in the first half Newcastle recorded three shots (zero on target), while Arsenal recorded 11 shots (three on target). In the second half Newcastle recorded nine shots (three on target), while Arsenal recorded two shots (one on target). The provider values match all these home/away figures.

| Period | Metric | Official home | Provider home | Official away | Provider away |
|---|---|---:|---:|---:|---:|
| First half | Total shots | 3 | 3 | 11 | 11 |
| First half | Shots on target | 0 | 0 | 3 | 3 |
| Second half | Total shots | 9 | 9 | 2 | 2 |
| Second half | Shots on target | 3 | 3 | 1 | 1 |
| Full match* | Total shots | 12 | 12 | 13 | 13 |
| Full match* | Shots on target | 3 | 3 | 4 | 4 |

* Full-match official comparison values are derived by summing the official first-half and second-half figures; the source does not separately state those aggregate totals.

## Interpretation

- This provides an independent official cross-check for the provider keys `totalShots` and `shotsOnGoal` in one Premier League fixture.
- It does not validate the remaining 48 metric keys, all other fixtures, or cross-provider metric equivalence.
- No missing values were replaced with zero; the compared values were explicitly present in both sources.
- The original provider response and its hash remain unchanged. The observation remains quarantined; no canonical ingestion, feature activation, training or prediction follows from this sample.

Machine-readable evidence: [`data/verification/datasportsapi_official_match_statistics_audit_2026-11-27.json`](../../data/verification/datasportsapi_official_match_statistics_audit_2026-11-27.json).
