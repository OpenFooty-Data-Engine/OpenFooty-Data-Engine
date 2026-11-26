# ESPN UEFA secondary competition fixture probes

## Purpose

Qualify ESPN's currently unenabled UEFA Europa League and UEFA Conference League scoreboard slugs against four official 2026/27 league-phase matchday schedules.

- `uefa.europa`: Matchday 6, 10 December 2026; Matchday 7, 21 January 2027.
- `uefa.europa.conf`: Matchday 5, 10 December 2026; Matchday 6, 17 December 2026.
- 18 fixtures per matchday; 72 official fixtures total.
- Four date-scoped ESPN requests, one per competition/date pair.

## Official schedule sources

- UEFA Europa League: https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-the-league-phase-fixtures-and-results/
- UEFA Conference League: https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--2026-27-conference-league-all-the-league-phase-fixtures/

Both pages state kick-off times in CET unless otherwise noted. The reference fixture file records the official ordered pairings and local kick-off times, then converts using Europe/Brussels for the relevant dates.

## Identity and time validation

- Checks ESPN event ID, ordered home/away team IDs and display names, exact UTC kickoff, `timeValid`, scheduled lifecycle status, duplicate IDs and duplicate natural keys.
- Team-name differences are handled only through an explicit competition-scoped ESPN display-name to UEFA official-name alias map. No fuzzy matching or home/away reversal is used.
- The original ESPN display names and IDs are preserved alongside the official fixture comparison.

## Probe boundaries

- Uses the existing ESPN source-control switch before each network request.
- Four requests only; no retries.
- Raw payloads, response metadata and hashes are retained in the private source archive; report is published to diagnostics-reports.
- No production adapter allowlist change is made. Both slugs remain candidate-only pending further matchday/season and lifecycle evidence.
- No canonical ingestion, training or prediction.

A pass qualifies only these 72 fixtures. It does not certify all Europa/Conference fixtures, all seasons, postponed/cancelled/live/completed status transitions, or independent result accuracy.
