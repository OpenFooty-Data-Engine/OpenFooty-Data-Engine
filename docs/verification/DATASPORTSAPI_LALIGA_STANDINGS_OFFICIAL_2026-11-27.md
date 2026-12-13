# DataSportsAPI LALIGA standings — official comparison — 27 November 2026

## Result

**20/20 rows exact across nine fields; zero conflicts.** The full LALIGA EA SPORTS 2026/27 table was compared with the official Spanish-language main standings page.

| Rows | Exact | Conflicts | Field values compared |
|---:|---:|---:|---:|
| 20/20 | 20 | 0 | 180/180 |

Fields: position, played, wins, draws, losses, goals for, goals against, goal difference and points. The official table shows Athletic Club and Rayo Vallecano on 12 matches; the other teams have 13.

Official source: [LALIGA — Clasificación](https://www.laliga.com/laliga-easports/clasificacion).

## Locale/cache discrepancy

Some official locale/parameter variants expose different played counts and/or values for Atlético Madrid, Levante, Getafe and Elche. For example:
- Atlético: Spanish main page 13 played, 31 points, 26–10 goals; another official variant 12 played, 28 points, 23–10 goals.
- Levante: Spanish main page 13 played, 12 points, 17–22 goals; another official variant 12 played, 11 points, 16–21 goals.

The Spanish main table is used as the comparison baseline. Other variants are retained as evidence of official-site locale/cache inconsistency, not merged into the same snapshot.

## Provenance

- Provider snapshot: [run #45955383797](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45955383797), artifact 15179070900.
- Raw file `raw/standings_La Liga_172814.raw`, retrieved 27 November 2026 at 07:01:09 UTC.
- SHA-256: `6634cffe8ebe24dd4e0c2dbb2a501149452567efe653d17d9599ff50c3bdfb67`.

## Limitations

The official page does not expose an exact retrieval timestamp. This is a full-table comparison for one competition, not proof of 20-competition coverage or upstream independence. No raw provider values are overwritten and no source is promoted by this audit.
