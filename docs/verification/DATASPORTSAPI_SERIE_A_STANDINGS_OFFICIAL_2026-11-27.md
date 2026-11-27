# DataSportsAPI Serie A standings — official comparison — 27 November 2026

## Result

**20/20 rows exact across nine fields; zero conflicts.** The complete 20-team Serie A 2026/27 table was compared with the official Italian-language Lega Serie A standings page.

| Rows | Exact | Conflicts | Field values compared |
|---:|---:|---:|---:|
| 20/20 | 20 | 0 | 180/180 |

Fields: position, played, wins, draws, losses, goals for, goals against, goal difference and points. All 20 teams show 12 matches played.

Official source: [Lega Serie A — Classifica](https://www.legaseriea.it/serie-a/classifica).

## Locale/cache discrepancy

Two official English-language page variants expose different values and played counts for several teams. For example:
- Inter: Italian page 12 played, 29 points, 32–17 goals; English page variant 11 played, 28 points, 28–13 goals.
- Milan: Italian page 12 played, 27 points, 28–14 goals; English page variant 11 played, 24 points, 23–13 goals.

The Italian page captured on 27 November is used because it shows the complete current 12-match table. The English variants are retained as evidence of official-site locale/cache inconsistency, not treated as an alternative truth to silently merge.

## Provenance

- Provider snapshot: [run #45955383797](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45955383797), artifact 15179070900.
- Raw file `raw/standings_Serie A_219410.raw`, retrieved 27 November 2026 at 07:01:46 UTC.
- SHA-256: `2e3dd683f2c010704f2f1a6bd4ce28724d15ff3f81a8825e8b3678939b9cb53a`.

## Limitations

The official page does not expose a precise as-of timestamp. This is a full-table comparison for one competition, not proof of full 20-competition coverage or upstream independence. No raw provider values are overwritten and no source is promoted by this audit.
