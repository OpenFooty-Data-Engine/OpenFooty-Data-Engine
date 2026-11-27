# DataSportsAPI UEFA Europa League standings — official comparison — 27 November 2026

## Result

**20/20 sampled rows exact across nine fields**, with zero conflicts. The sample covers the official top eight and bottom twelve after matchday five; the middle sixteen rows are not included.

| Sample | Rows | Exact | Fields per row | Scalar field values |
|---|---:|---:|---:|---:|
| Top eight | 8 | 8 | 9 | 72 |
| Bottom twelve | 12 | 12 | 9 | 108 |
| **Total** | **20** | **20** | **9** | **180** |

Fields: position, played, wins, draws, losses, goals for, goals against, goal difference and points.

## Official sources and timing

- [UEFA 2026/27 Europa League fixtures, results and league-phase table](https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-the-league-phase-fixtures-and-re/), published 26 November 2026; table after matchday five.
- [UEFA league-phase standings and tie-break explanation](https://www.uefa.com/uefaeuropaleague/news/02a9-219e607cbaee-b25232b1c986-1000--europa-league-league-phase-standings-how-teams-level-on-/), 26 November 2026.
- Provider snapshot: [run #45955383797](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45955383797), artifact 15179070900, generated 27 November 2026 at 06:59:31 UTC.

## Limitations

- The official comparison is a stratified partial-table check, not a full 36-row audit.
- The official page is dated 26 November and the provider snapshot is from 27 November; no exact publisher timestamp was exposed.
- This does not establish provider upstream independence or model feature readiness.

Raw provider response URL, retrieval timestamp and SHA-256 are recorded in the machine-readable audit. No raw provider values were corrected or overwritten. No canonical ingestion, training, prediction or feature activation follows from this audit.
