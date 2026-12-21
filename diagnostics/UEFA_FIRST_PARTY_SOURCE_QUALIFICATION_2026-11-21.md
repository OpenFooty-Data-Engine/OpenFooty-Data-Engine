# UEFA first-party match API qualification — 21 November 2026

## Decision

**First-party source identity and live endpoint availability: PASS. Full production qualification: NOT YET PASSED.**

UEFA's public match API returned live 2026/27 match records for the Champions League and Conference League. The endpoint is hosted by UEFA and exposes stable UEFA match IDs, competition IDs, team IDs, kickoff timestamps, status, season and matchday/round metadata.

This is a direct competition-publisher source, not a third-party score aggregator. However, this evidence does **not** prove that SportsAPI Pro does not consume the same UEFA data. The provider-side upstream mapping remains unknown, so UEFA is not yet counted as a technically verified independent source relative to SportsAPI Pro.

## Live evidence captured

| Competition | Endpoint | HTTP | Sample match | UTC kickoff |
|---|---|---:|---:|---|
| UEFA Champions League 2026/27 | [UEFA match API](https://match.uefa.com/v5/matches?competitionId=1&seasonYear=2027&limit=10&offset=0) | 200 | `2049696` | 2027-01-27 20:00 |
| UEFA Conference League 2026/27 | [UEFA match API](https://match.uefa.com/v5/matches?competitionId=2019&seasonYear=2027&limit=10&offset=0) | 200 | `2050416` | 2026-12-17 20:00 |

The observed event records contain:
- `id`: stable UEFA match identifier
- `competition.id` and competition name
- `homeTeam.id`, `awayTeam.id`, team names and association identifiers
- `kickOffTime.dateTime`: UTC kickoff timestamp
- `status`: match status
- `seasonYear`, matchday, group and round identifiers
- `lineupStatus` and match-centre metadata where available

The team identifier namespace is reported as `FAME`. UEFA's own F.A.M.E. documentation expands this as Football Administration and Management Environment. This is an identity/administration namespace; it is not, by itself, proof that every match field is authored in that system.

## Evidence for first-party origin

1. The endpoint is hosted on UEFA's own `match.uefa.com` domain.
2. UEFA's official match centre is the publisher of the competitions and match records.
3. UEFA's [Digital API integration documentation](https://kb.analyticom.de/comet/uefa-digital-api) describes national associations importing competition and match data directly from UEFA's Digital API into the COMET competition-management system.
4. UEFA's [F.A.M.E. documentation](https://www.uefa.com/MultimediaFiles/Download/EuroExperience/uefaorg/Accreditation/01/68/43/57/1684357_DOWNLOAD.pdf) identifies F.A.M.E. as Football Administration and Management Environment.

## Current implementation

- Added `uefa` to `config/source_controls.json`.
- Added a bounded, read-only `uefa` qualification probe.
- The probe checks non-empty JSON arrays and validates match IDs, competition/team identifiers, UTC kickoff and status fields.
- It records raw-response hashes, response metadata and a compact match summary.
- Added the source to the automated live-smoke matrix and manual qualification workflow.
- Added OFF/ON mock-transport tests to prove the source switch blocks before any request and permits the expected requests when enabled.
- The source is currently allowed for **qualification only**. No collection, canonical ingestion, prediction or training has been enabled.

## Known limitations and next gates

1. The Europa League endpoint returned an empty array for the tested `competitionId=3` query. It is not included in the passing coverage claim; its competition/season mapping needs separate investigation.
2. Only the first 10 records per successful competition endpoint were inspected. Full pagination, duplicate detection across pages and complete season counts remain untested.
3. Repeated retrievals are needed to measure schedule freshness and changes to kickoff/status.
4. A stratified event-level reconciliation against official UEFA match pages and the archived SportsAPI Pro sample remains outstanding.
5. SportsAPI Pro's fixture upstream is undisclosed. UEFA is a first-party authoritative source, but its technical independence from SportsAPI Pro has not yet been established.
6. Match statistics, lineups and events require separate coverage tests; the current result qualifies fixture/schedule fields only.

## Production decision

Use UEFA as a **first-party qualification and reconciliation source** for UCL and UECL fixtures. Do not yet use it as an independent corroborator for SportsAPI Pro, do not promote it to canonical storage, and do not enable prediction or training. Those gates can be reconsidered after CI passes, full pagination is verified, and a fixture sample has been reconciled.

No SportsAPI Pro disclosure request was sent. No production provider request was made as part of this code change; the two live API checks were read-only endpoint probes.
