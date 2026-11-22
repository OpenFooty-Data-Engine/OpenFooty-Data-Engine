# OpenLigaDB independent community source review — 21 November 2026

## Decision

**Independent manual data origin: VERIFIED from publisher statement. Live API and 2026/27 coverage: VERIFIED. Quarantine collection: IMPLEMENTED IN THIS CHANGE. Canonical ingestion/model use: BLOCKED. Independence relative to SportsAPI Pro: UNRESOLVED.**

OpenLigaDB describes itself as a free community project. Its official data-origin statement says match schedules and results are entered and maintained by registered users, and that data was not imported from third-party databases. This is a distinct manual data-entry process rather than a commercial sports-data syndication feed.

OpenLigaDB does not have editorial review and gives no guarantee of accuracy, completeness or timeliness. Coverage varies by competition. The source must therefore be used as an independent community corroborator, with validation and reconciliation, not as an unquestioned official authority.

## Live 2026/27 API qualification

All five direct JSON API requests returned HTTP 200, non-empty arrays, valid team identities, valid UTC kickoffs, unique match IDs and no invalid records in the inspected payloads.

| Competition | Shortcut | Matches | Finished | Not finished | Match-result records | Goal records |
|---|---|---:|---:|---:|---:|---:|
| Premier League | `pl` | 380 | 100 | 280 | 100 | 94 |
| Bundesliga | `bl1` | 306 | 82 | 224 | 87 | 79 |
| Champions League | `ucl` | 144 | 72 | 72 | 72 | 71 |
| Europa League | `uel2026` | 144 | 72 | 72 | 72 | 69 |
| Conference League | `uecl2026` | 108 | 54 | 54 | 54 | 49 |
| **Total** | | **1,082** | **380** | **702** | **425** | **362** |

Across the five payloads:
- 1,082 records and 1,082 unique match IDs
- zero duplicate match IDs
- zero records missing a match ID, valid UTC kickoff, home/away team ID/name, or boolean completion state
- full season start/end timestamps are present for all five competitions

LaLiga is deliberately excluded. The tested `la1/2026` endpoint returned an empty array, and the 2026/27 league index did not expose an active LaLiga shortcut. No LaLiga coverage is claimed.

## Cross-publisher event identity

The OpenLigaDB 2026/27 Champions League payload contains:
- OpenLigaDB match ID `87528`
- Villarreal CF vs Manchester United FC
- kickoff `2027-01-27T20:00:00Z`

UEFA's first-party match API independently lists:
- UEFA match ID `2049692`
- Villarreal vs Man Utd
- kickoff `2027-01-27T20:00:00Z`
- status `UPCOMING`

The distinct event identifiers and matching teams/kickoff show successful same-event reconciliation across the official UEFA publisher and the manually maintained OpenLigaDB database. This supports the data identity and corroboration pathway. It does not prove that SportsAPI Pro does not consume OpenLigaDB, so provider-specific independence remains unresolved.

A second completed-match reconciliation was found between OpenLigaDB and Football-Data.co.uk:
- OpenLigaDB match ID `86528`: FC Arsenal vs Coventry City, `2026-08-21T19:00:00Z`, full-time 3–0.
- Football-Data.co.uk E0 row: Arsenal vs Coventry, 21 Aug 2026 at 20:00 UK local time, full-time 3–0.
- The Football-Data row also contains xG (1.88–0.20), shots (20–4), shots on target (6–1), corners (8–2), and card counts.

This is a second publisher-to-publisher match/result identity check. Football-Data.co.uk has no stable match ID in this CSV; its row is identified by league, date, time and participant names. This does not resolve SportsAPI Pro's upstream.

## Implemented source switch and collection scope

- Added `openligadb` to the global/per-source control registry.
- Added bounded live probes for Premier League, Bundesliga, UCL, UEL and UECL 2026/27.
- Added schema validation for match IDs, league shortcut/season, home/away team identities, UTC kickoff, completion state, result and goal arrays.
- Added a quarantined collector that preserves raw JSON, SHA-256 hashes, normalized fixtures, result arrays and goal events.
- Added OFF/ON switch tests, a manual qualification option, live-smoke matrix entry and an hourly collection workflow.
- Source operations permit qualification and quarantine collection only. Canonical ingestion, prediction and training remain disabled.

## Production decision

**OpenLigaDB is qualified for bounded quarantine collection and independent community-source reconciliation for the five listed competitions.** It is not yet approved as canonical production data or model input.

Before canonical promotion:
1. Reconcile a stratified sample of completed results and future fixtures against the official league/UEFA sources.
2. Track update lag and compare `lastUpdateDateTime` against actual match completion.
3. Investigate the Bundesliga discrepancy where 82 matches are marked finished but 87 have non-empty result arrays; do not assume those extra result records are final scores.
4. Preserve snapshots because OpenLigaDB does not expose immutable historical states or a public change history.
5. Resolve whether SportsAPI Pro consumes this source before counting it as independent relative to that provider.

## Primary references

- [OpenLigaDB data origin and licence](https://openligadb.de/en/license)
- [OpenLigaDB API and community project](https://openligadb.de/)
- [Official OpenLigaDB API examples and schema](https://github.com/OpenLigaDB/OpenLigaDB-Samples)
- [OpenLigaDB current 2026/27 league catalogue](https://api.openligadb.de/getavailableleagues)
- [Premier League 2026/27](https://api.openligadb.de/getmatchdata/pl/2026)
- [Bundesliga 2026/27](https://api.openligadb.de/getmatchdata/bl1/2026)
- [Champions League 2026/27](https://api.openligadb.de/getmatchdata/ucl/2026)
- [Europa League 2026/27](https://api.openligadb.de/getmatchdata/uel2026/2026)
- [Conference League 2026/27](https://api.openligadb.de/getmatchdata/uecl2026/2026)
- [UEFA Champions League match API](https://match.uefa.com/v5/matches?competitionId=1&seasonYear=2027&limit=10&offset=0)
