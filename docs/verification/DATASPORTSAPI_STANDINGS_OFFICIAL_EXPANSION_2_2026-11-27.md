# DataSportsAPI standings — additional official comparisons — 27 November 2026

## Result

**18/18 sampled rows exact across two competitions**, with deliberately limited field scope.

| Competition | Rows | Exact | Fields compared | Official table coverage |
|---|---:|---:|---|---|
| Scottish Premiership | 12 | 12 | Position, played, goal difference, points | Full 12-team table |
| Saudi Pro League | 6 | 6 | Position, points, played, wins, draws, losses, goal difference | Top six only |
| **Total** | **18** | **18** | — | — |

## Official sources and timing

- **Scottish Premiership — SPFL:** [Official Premiership table](https://spfl.co.uk/league/premiership/table). The page states it was updated at 25 November 2026, 21:51 UTC. The provider snapshot was retrieved 27 November 2026 at 07:01:27 UTC. This is a recent pre-snapshot comparison, not a timestamp-locked same-day audit. The official page exposes position, played, goal difference and points; it does not expose W/D/L or GF/GA in this table.
- **Saudi Pro League — SPL:** [Official league page and standings](https://www.spl.com.sa/en/index). The official page exposes the top six with position, points, played, W/D/L and goal difference. Its as-of timestamp is not exposed; the remaining 12 teams were not compared.

## Provenance

- Provider snapshot: [run #45955383797](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45955383797), artifact 15179070900.
- Raw standings response URLs, UTC retrieval timestamps, response sizes and SHA-256 hashes are preserved in the machine-readable audit.
- No provider values were corrected or overwritten.

Machine-readable evidence: [`data/verification/datasportsapi_standings_official_expansion_2_2026-11-27.json`](../../data/verification/datasportsapi_standings_official_expansion_2_2026-11-27.json).

## Limitations

- These comparisons validate only the fields visible in the official tables.
- The SPFL source predates the provider snapshot by approximately 33 hours.
- The Saudi source's exact as-of time is unknown and only six of 18 teams were visible.
- This does not establish upstream independence or model feature readiness.
