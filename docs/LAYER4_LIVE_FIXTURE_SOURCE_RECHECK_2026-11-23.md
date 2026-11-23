# Layer 4 — Live fixture-source recheck (23 November 2026)

## Result

Firecrawl was unavailable, so the source checks were completed through an alternative browser/research connector using direct public API endpoints. No Firecrawl retry was needed.

**OpenLigaDB is retained as a useful fixture-observation source for the Premier League and Bundesliga. WorldCup26 is rejected for fixture scheduling after a direct date-accuracy failure.**

## OpenLigaDB: keep, with explicit field and conflict handling

### Premier League, Matchweek 12

- 10 fixture records returned.
- 10/10 ordered home/away pairings match the official Premier League list.
- 10/10 fixture dates match.
- The official reference explicitly publishes eight kickoff times; OpenLigaDB's UTC kickoff matches all 8/8.
- The official reference does not publish exact kickoff times for Leeds United–Coventry City and Manchester United–Brentford in that article, so those two times remain unverified rather than assumed.

**Important time-field issue:** all ten OpenLigaDB `matchDateTime` values are one hour ahead of `matchDateTimeUTC`, even though the source labels the timezone `GMT Standard Time`. The collector should use the timezone-aware `matchDateTimeUTC` field and flag the local-time discrepancy. It must not silently treat the local field as authoritative.

Official comparison: [Premier League 2026/27 fixture list](https://premierleague.com/en/news/4675097/all-380-fixtures-released-for-2026-27-premier-league-season).

### Bundesliga, Matchdays 12–18

- 63 records retrieved across seven matchdays.
- 63/63 ordered home/away pairings match the official DFL schedule.
- 62/63 kickoff date/time values match.
- One conflict must remain flagged:

| Match ID | Fixture | OpenLigaDB | Official DFL |
|---:|---|---|---|
| 83298 | FC Schalke 04 vs SV Werder Bremen | 13 Jan 2027, 20:30 | 14 Jan 2027, 20:30 |

Do not automatically correct this row. Preserve the source observation and mark its kickoff as conflicting until a fresh source update or manual adjudication resolves it.

Official comparison: [DFL Bundesliga Matchdays 12–18 schedule](https://cdn.bundesligamedia.com/mailfiles/88/88b76cf3-956b-48c7-9321-045a3a6e309a/BL_Spieltage%2012-18.pdf).

### Status limitation

OpenLigaDB exposes `matchIsFinished`. A value of `true` identifies a completed match; `false` does not tell us whether a match is scheduled, postponed, cancelled or currently live. Do not infer those states from the boolean.

## WorldCup26: reject for fixture scheduling

A fresh query to its Premier League scoreboard for 28 November returned ten Matchweek 12 fixtures, all assigned to 28 November at 15:00 UTC.

The official schedule places those ten fixtures across 27, 28 and 29 November, with different kickoff times. Seven of the ten returned date/time assignments therefore conflict with the official schedule.

Although the endpoint supplies a `STATUS_SCHEDULED` status field, the incorrect date/time data makes it unsuitable as a fixture-schedule source. It is rejected for this purpose.

## What this means for the collector

1. Keep the existing OpenLigaDB collection path for Premier League and Bundesliga fixture observations.
2. Use `matchDateTimeUTC` as the preferred kickoff field.
3. Flag the EPL local/UTC inconsistency.
4. Flag Bundesliga match 83298; never silently correct it.
5. Keep the other OpenLigaDB competitions unqualified until separately checked.
6. Do not use OpenLigaDB's `matchIsFinished=false` as a scheduled/postponed/cancelled/live status.
7. Reject WorldCup26 for fixture dates and kickoffs.

The existing OpenLigaDB adapter and daily snapshot-diff path already exist in the repository. This report adds fresh source evidence; it does not claim the source's entire catalogue is validated, and it does not mark Layer 4 complete.

## Machine-readable evidence

See `diagnostics/layer4_live_fixture_source_recheck_2026-11-23.json`.
