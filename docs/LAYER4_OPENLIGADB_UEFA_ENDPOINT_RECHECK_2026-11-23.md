> **Policy supersession — 24 November 2026:** The earlier statement that OpenLigaDB training/prediction use was not authorized is historical and superseded. Public accessibility grants blanket permission for private use; no source lifecycle or per-operation allowlist blocks it. The UCL endpoint's 32-row stale snapshot remains a data-coverage limitation, not a source permission hold. Validate individual rows and preserve unknown lifecycle states.

# Layer 4 — OpenLigaDB UEFA endpoint recheck (23 November 2026)

## Why this recheck was needed

The previous six-competition OpenLigaDB collector configured the Champions League shortcut as `ucl`. The live 2026 catalogue identifies the current-season competition as `ucl2026`. The former endpoint returned an empty array, which would make the six-competition collector fail before producing its quarantine snapshot.

## Live endpoint findings

| Competition | Live shortcut | Season rows | Future-date candidates | Official sample check | Disposition |
|---|---:|---:|---:|---|---|
| Champions League | `ucl2026` | 32 | 0 | No current Matchday 5 records; all 32 rows are in group 1 and last updated 27 August | Incomplete; not qualified for upcoming fixtures |
| Europa League | `uel2026` | 144 | 72 | Matchday 5: 18/18 ordered pairings and 18/18 UTC kickoffs match UEFA | Quarantine only; sample matches, but Matchday 5 rows last updated 14 September |
| Conference League | `uecl2026` | 108 | 54 | Matchday 4: 18/18 ordered pairings and 18/18 UTC kickoffs match UEFA | Quarantine only; sample matches, but Matchday 4 rows last updated 12 October |

### Champions League

- Catalogue: `ucl2026`; old `ucl` endpoint returned an empty array.
- Corrected endpoint: `https://api.openligadb.de/getmatchdata/ucl2026/2026`.
- It returned 32 records, all with `groupOrderID=1`, last updated 27 August 2026.
- It returned no future-dated records after 23 November 2026 and does not contain the official UEFA Matchday 5 schedule for 24–25 November.
- Decision: fix the shortcut so the collector no longer fails on an empty endpoint, but explicitly do not qualify this feed for upcoming UCL fixtures. Continue investigating later matchday coverage and freshness.

### Europa League

The 18 OpenLigaDB Matchday 5 fixtures for 26 November were compared with UEFA's official fixture list. All 18 ordered home/away pairings and all 18 UTC kickoff instants matched. Kickoffs were 17:45Z or 20:00Z, corresponding to UEFA's 18:45 or 21:00 CET schedule. The rows' last-update date was 14 September 2026, so this is a schedule-accuracy sample, not evidence of fresh change detection.

### Conference League

The 18 OpenLigaDB Matchday 4 fixtures for 26 November were compared with UEFA's official fixture list. All 18 ordered home/away pairings and all 18 UTC kickoff instants matched. The Kairat–Mjällby kickoff was 15:30Z; the remaining kickoffs were 17:45Z or 20:00Z, matching UEFA's published CET schedule. The rows' last-update date was 12 October 2026, so freshness and lifecycle monitoring remain unproven.

## Repository changes

- Corrected `SOURCE_ENDPOINTS["champions_league"]` to use `ucl2026`.
- Added a regression test for the exact live 2026 catalogue shortcuts for UCL, UEL and UECL.
- Kept the existing six-competition quarantine collector and all source-control restrictions unchanged.
- Added the machine-readable diagnostic at `diagnostics/layer4_openligadb_uefa_endpoint_recheck_2026-11-23.json`.

## Decision and remaining gates

OpenLigaDB remains **QUARANTINE_ONLY**. The Europa League and Conference League samples are encouraging, but they do not establish full-season completeness, ongoing freshness, postponed/cancelled/live status semantics, or repeat-run change detection. The Champions League endpoint is currently incomplete for upcoming fixtures. No canonical ingestion, prediction use, or training use is enabled. Layer 4 remains **IN PROGRESS**.

## References

- [OpenLigaDB live 2026 competition catalogue](https://api.openligadb.de/getavailableleagues/2026)
- [OpenLigaDB API documentation](https://api.openligadb.de/index.html)
- [UEFA Champions League 2026/27 fixtures](https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--2026-27-champions-league-all-the-league-phase-fixtures-a/)
- [UEFA Europa League 2026/27 fixtures](https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-the-league-phase-fixtures-and-results/)
- [UEFA Conference League 2026/27 fixtures](https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--202627-conference-league-all-the-league-phase-fixtures/)
