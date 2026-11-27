# DataSportsAPI player-availability snapshot audit — 27 November 2026

## Result

**Pass for one-snapshot coverage accounting only.** The retained feature-snapshot artifact contains:

- 14 team-squad snapshots across 14 competitions
- 403 unique provider player IDs
- 34 listed injury records: 29 `out`, five `dayToDay`
- One suspension entry
- All 34 injury records have `since`, `expectedReturn` and `updatedAt`
- 17/34 injury updates are older than seven days; six are older than fourteen days; oldest is 78.46 days

| Competition | Team | Players | Listed injuries |
|---|---|---:|---:|
| 2. Bundesliga | 1. FC Heidenheim | 26 | 3 |
| Bundesliga | Borussia M'gladbach | 30 | 6 |
| Championship | Wolverhampton | 28 | 1 |
| La Liga | Atlético Madrid | 27 | 2 |
| Ligue 1 | Paris FC | 25 | 1 |
| Premier League | Liverpool FC | 31 | 4 |
| Premiership | Aberdeen | 28 | 5 |
| Saudi Pro League | Al-Khaleej | 36 | 0 |
| Segunda División | Leganés | 27 | 0 |
| Serie A | SSC Napoli | 31 | 5 |
| Serie B | Ascoli | 29 | 1 |
| Süper Lig | Alanyaspor | 27 | 2 |
| UEFA Conference League | Atalanta | 27 | 1 |
| UEFA Europa League | AC Sparta Praha | 31 | 3 |
| **Total** | **14 teams** | **403** | **34** |

## Interpretation

- A player with no injury object is **unknown/not reported**, not confirmed available. This applies to 369 of 403 players.
- Injury status values are provider observations, not official pre-kickoff confirmation.
- Seventeen injury records have update timestamps older than seven days; six exceed fourteen days. These must be treated as stale/uncertain.
- One Alanyaspor suspension record for Fidan Aliti has `from=2026-11-22`, `until=2026-11-27`, one match, yellow-card accumulation. Its applicability to a specific fixture is not inferred.
- The 14 snapshots cover one team per competition, not every team in each competition. No repeated snapshots or official pre-kickoff validations are present.

## Provenance

- Feature snapshot run: [#45955383797](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45955383797)
- Artifact: `15179070900`, SHA-256 `b549c4b19057f14c448191afc6ebe2601925cc24ad463862e037b1efc335e80b`
- Raw squad response filenames, provider team IDs, retrieval timestamps and hashes are recorded in the machine-readable audit.
- Snapshot collection window: 27 November 2026, 07:02:10–07:03:29 UTC.

## Decision

Layer 8 remains **partial**. The next work is repeated timestamped snapshots, official pre-kickoff corroboration and player-to-team impact validation. No availability feature, player importance score or team-impact score is prediction-ready. No training or prediction is enabled.
