# DataSportsAPI standings — official comparison expansion — 27 November 2026

## Result

**Partial: 49 of 52 rows exact; three LaLiga Hypermotion rows require time adjudication.** The comparison adds 52 provider standings rows across three competitions to the existing official standings audit. No raw provider data was changed.

| Competition | Official rows compared | Exact | Conflicts | Provider table size |
|---|---:|---:|---:|---:|
| 2. Bundesliga | 18 | 18 | 0 | 18 |
| LaLiga Hypermotion | 22 | 19 | 3 | 22 |
| UEFA Conference League | 12 | 12 | 0 | 36 |
| **Total** | **52** | **49** | **3** | — |

## Conflict detail

| Competition | Team | Official position / played / W-D-L / GF-GA / GD / points | DataSportsAPI position / played / W-D-L / GF-GA / GD / points |
|---|---|---|---|
| LaLiga Hypermotion | Albacete BP | 19 / 15 / 4-2-9 / 14-24 / -10 / 14 | 20 / 15 / 4-1-10 / 14-25 / -11 / 13 |
| LaLiga Hypermotion | R. Sociedad B | 20 / 15 / 3-4-8 / 17-27 / -10 / 13 | 19 / 15 / 3-4-8 / 17-27 / -10 / 13 |
| LaLiga Hypermotion | AD Ceuta FC | 22 / 14 / 1-2-11 / 10-32 / -22 / 5 | 22 / 15 / 1-2-12 / 12-35 / -23 / 5 |

## Official sources

- **2. Bundesliga — DFL/Bundesliga:** [Official 2026/27 table](https://www.bundesliga.com/en/2bundesliga/table?view=basic). The official search-indexed table snapshot showed all 18 teams on 12 matches. Direct page rendering was stale and showed zero played; only the current search-indexed result was used. Publisher as-of timestamp was not exposed.
- **LaLiga Hypermotion — LALIGA:** [Official 2026/27 standings](https://www.laliga.com/en-US/laliga-hypermotion/standing). The official table snapshot showed 22 teams. Publisher as-of timestamp was not exposed; three rows differ and remain conflicts.
- **UEFA Conference League — UEFA:** [Official 2026/27 league-phase table](https://www.uefa.com/uefaconferenceleague/standings/). The available official table snapshot exposed positions 1–4, 9–12 and 25–28; only those 12 rows were compared. Publisher as-of timestamp was not exposed.

## Method

1. Compared official rank, played, wins, draws, losses, goals for, goals against, goal difference and points.
2. Compared 18/18 rows for 2. Bundesliga, 22/22 for LaLiga Hypermotion and the 12 official UEFA positions visible in the source snapshot.
3. Marked any rank or statistics difference as a conflict. No provider row was corrected or overwritten.
4. Preserved the provider request URL, retrieval timestamp, response size and SHA-256 for each raw table response.

Machine-readable evidence: [`data/verification/datasportsapi_standings_official_expansion_2026-11-27.json`](../../data/verification/datasportsapi_standings_official_expansion_2026-11-27.json).

## Limitations

- Official publisher pages did not expose exact as-of timestamps; retrieval date is recorded but no timestamp-locked claim is made.
- The Bundesliga 2 direct page rendering returned stale zero-played rows; the official search-indexed table snapshot was used, limiting independent reproduction from the URL.
- The UEFA Conference League dynamic table exposed only 12 selected positions; the other 24 rows were not compared.
- Three LaLiga Hypermotion rows differ and remain conflicts pending exact as-of/time adjudication.
- This is standings validation only, not proof of provider upstream independence or model feature readiness.
