# ESPN UEFA secondary competition fixture probe

## Purpose

Qualify two currently unenabled ESPN public scoreboard slugs against UEFA's official 2026/27 Matchday 6/5 schedule for 10 December 2026.

- `uefa.europa`: UEFA Europa League, Matchday 6 (18 fixtures).
- `uefa.europa.conf`: UEFA Conference League, Matchday 5 (18 fixtures).

## Official schedule sources

- UEFA Europa League: https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-the-league-phase-fixtures-and-results/
- UEFA Conference League: https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--2026-27-conference-league-league-phase-fixtures/

Both pages state kick-off times in CET unless otherwise noted. The reference fixture file records 36 ordered pairings and local kick-off times, then converts using Europe/Brussels for 10 December 2026.

## Probe boundaries

- Exactly two ESPN scoreboard requests, one per competition, date-scoped to 10 December 2026.
- Checks event ID, ordered team identity, UTC kickoff, `timeValid`, scheduled status, duplicate IDs and duplicate natural keys.
- Uses the existing ESPN source-control switch before each request.
- Raw payloads and hashes are retained in the private source archive; report is published to diagnostics-reports.
- No production adapter allowlist change is made. These remain candidate-only slugs until this matchday and broader rounds are independently verified.
- No canonical ingestion, training or prediction.
