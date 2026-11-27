# Newcastle United 2–2 Arsenal — official FPL statistics addendum, 27 November 2026

## Result

The official Fantasy Premier League match-detail page provides two additional aggregate checks for the existing DataSportsAPI Newcastle United–Arsenal statistics sample.

| Metric | DataSportsAPI home + away | Official FPL match total | Result |
|---|---:|---:|---|
| Yellow cards | 3 + 3 = 6 | 6 player-card events | Exact |
| Goalkeeper saves | 2 + 1 = 3 | 2 + 1 = 3 saves | Exact |

The comparison is deliberately match-total only. The official FPL page lists player names but the audit does not infer home/away allocation from those names. Fantasy bonus points and defensive-contribution points are not treated as standard match statistics.

## Provenance

- Fixture: Newcastle United 2–2 Arsenal, 21 November 2026, 17:30 UTC.
- DataSportsAPI event ID: `201329`.
- Provider request: `https://api.datasportsapi.com/v2/fixtures/201329/statistics`.
- Provider retrieved: `2026-11-27T07:13:29.550275Z`.
- Raw response SHA-256: `01add73f6c99aee97f677259b77d7a012da9ad8e7d921e58cd77145709dd05e9`.
- Official source: [Fantasy Premier League Gameweek 11 fixture details](https://fantasy.premierleague.com/en/entry/563720/event/11).

## Limitations

- One fixture and two additional metric families only; no competition coverage expansion.
- The official FPL page does not expose a precise as-of timestamp.
- Only match totals are compared. No team allocation is inferred from the player names.
- This addendum remains separate from the earlier statistics denominator until a consolidated audit de-duplicates all rows and reconciles the exact scalar count.
- The provider response remains quarantined. No canonical ingestion, feature activation, training or prediction follows from this sample.

Machine-readable evidence: [`datasportsapi_newcastle_arsenal_fpl_statistics_addendum_2026-11-27.json`](../../data/verification/datasportsapi_newcastle_arsenal_fpl_statistics_addendum_2026-11-27.json).
