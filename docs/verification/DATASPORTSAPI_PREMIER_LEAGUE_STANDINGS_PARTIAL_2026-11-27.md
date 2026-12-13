# DataSportsAPI Premier League standings — partial official comparison, 27 November 2026

## Result

The DataSportsAPI 2026/27 Premier League table was compared with the top eleven rows exposed in the Premier League's official Matchweek 11 reporting page.

| Scope | Rows | Scalar values | Exact | Conflicts |
|---|---:|---:|---:|---:|
| Officially visible positions 1–11 | 11 | 44 | 44 | 0 |

Fields compared: position, played, goal difference and points. All 11 ordered positions and all 44 field values match.

## Source provenance

- Provider snapshot: DataSportsAPI feature-snapshot run [#45955383797](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45955383797), artifact 15179070900.
- Provider request: `https://api.datasportsapi.com/v2/leagues/195828/standings?season=200386&group=all`.
- Provider response retrieved: 27 November 2026, 07:01:22.763491 UTC.
- Raw response SHA-256: `6b12d663d39fd52a0c2109b65c44e885a1e743d8bb453f398ffaaee7221f8b48`.
- Official source: [Premier League Matchweek 11 live reporting — table after Saturday's games](https://www.premierleague.com/en/matchweek/2026_11/blog/saturday?tab=reporting).

## Limitations

- The official page excerpt exposes positions 1–11 only. The remaining nine provider rows were not compared; this is not a full-table validation.
- The official page does not expose a precise as-of timestamp. This is not a timestamp-locked, same-instant certification.
- Only position, played, goal difference and points were exposed in the excerpt. Wins, draws, losses, goals for and goals against were not compared.
- Provider and official team display-name variants are preserved in the machine-readable audit; this does not create canonical identity links.
- DataSportsAPI's provider-level upstream label is not per-record lineage evidence.

Machine-readable evidence: [`datasportsapi_premier_league_standings_official_partial_2026-11-27.json`](../../data/verification/datasportsapi_premier_league_standings_official_partial_2026-11-27.json).

No source promotion, canonical ingestion, feature activation, training, prediction or model-weight change follows from this partial table comparison.
