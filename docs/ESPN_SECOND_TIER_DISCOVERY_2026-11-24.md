# ESPN second-tier fixture discovery — 24 November 2026

## Decision

**Discovery passed; competition qualification remains incomplete.** The public ESPN soccer scoreboard returned 2026/27 season metadata and future fixture observations for all three second-tier targets. This is not sufficient to enable those competitions in the existing ESPN quarantine collector: that adapter deliberately allowlists only competitions that have passed independent schedule reconciliation.

No source switch, production collection, canonical ingestion, training or prediction behavior is changed by this report.

## Live endpoint observations

The following public JSON endpoints were retrieved on 24 November 2026. ESPN's API is undocumented and unsupported; the endpoint observations below are treated as source evidence, not as an official league schedule.

| Target | ESPN slug / league ID | Season metadata | Observed future fixture sample | Disposition |
|---|---|---|---:|---|
| Segunda División / LALIGA 2 | `esp.2` / `3921` | 2026-27 Spanish LALIGA 2 | 1 on 27 Nov | Candidate; independent sample too small |
| Serie B | `ita.2` / `3931` | 2026-27 Italian Serie B | 6 on 24 Nov | Candidate; observed sample is incomplete versus the 10-match round |
| Ligue 2 | `fra.2` / `3926` | 2026-27 French Ligue 2 | 5 on 4 Dec | Candidate; full round reconciliation outstanding |

### Segunda División

Endpoint: https://site.api.espn.com/apis/site/v2/sports/soccer/esp.2/scoreboard?dates=20261127

Observed event:
- ESPN event ID: `401883102`
- Leganés (home) vs CD Sabadell (away)
- Kickoff: `2026-11-27T19:30Z`
- Venue: Estadio Municipal de Butarque
- Raw status: `STATUS_SCHEDULED`

Independent official comparison:
- LALIGA match page: https://iaas-public-front-pro.laliga.com/en-US/match/temporada-2026-2027-laliga-hypermotion-cd-leganes-ce-sabadell-16
- The official page shows CD Leganés vs CE Sabadell, scheduled Friday 27 November 2026 at 19:30, Estadio Ontime Butarque.
- Ordered home/away pairing, date, kickoff instant and venue identity match the ESPN sample.

Result: **1/1 sample match reconciled.** This is only a single-match spot check, not competition-level qualification.

### Serie B

Endpoint: https://site.api.espn.com/apis/site/v2/sports/soccer/ita.2/scoreboard?dates=20261124

ESPN returned six 24 November events, all with raw status `STATUS_SCHEDULED`. One independently reconciled sample:
- ESPN event ID: `401899536`
- Juve Stabia (home) vs Catanzaro (away)
- ESPN kickoff: `2026-11-24T18:00Z` (19:00 Italy local time)
- Venue: Romeo Menti di Castellammare
- Official Lega B calendar: https://www.legab.it/seriebkt/calendario/2026-2027/stagione-regolare/juve-stabia
- Official page confirms Juve Stabia vs Catanzaro on 24 November at 19:00.

Result: **1/1 sample match reconciled.** ESPN returned six fixtures for the date while the published round schedule contains ten fixtures across 24–25 November; this single-date response is not a complete matchday feed. Additional date-by-date and full-round reconciliation is required.

### Ligue 2

Endpoint: https://site.api.espn.com/apis/site/v2/sports/soccer/fra.2/scoreboard?dates=20261204

ESPN returned five future event observations for 4 December, all with raw status `STATUS_SCHEDULED`. The retrieved events included:
- Annecy vs Stade Laval — `2026-12-04T19:00Z`
- Boulogne vs Pau — `2026-12-04T19:00Z`
- Clermont Foot vs Metz — `2026-12-04T19:00Z`
- Dijon FCO vs Sochaux — `2026-12-04T19:00Z`
- Grenoble vs Guingamp — `2026-12-04T19:00Z`

Official LFP season calendar:
- https://www.lfp.fr/article/ligue-2-bkt-le-calendrier-de-la-saison-2026-2027
- The LFP publication identifies the 14th matchday as the weekend of 4 December and lists Montpellier–Nantes and Rodez–Reims as selected fixtures.
- This page is not a complete match-by-match reconciliation of all ESPN observations. No full-round pass is claimed.

Result: **Discovery only.** Retrieve and compare the full official matchday schedule before enabling the competition.

## Adapter and data-quality boundaries

The existing `src/openfooty/adapters/espn.py` allowlist remains unchanged:
- `eng.1` — Premier League
- `fra.1` — Ligue 1
- `por.1` — Primeira Liga

The second-tier slugs are intentionally not added until acceptance checks pass. Do not weaken the allowlist merely because an endpoint returns JSON.

The ESPN API documentation/reference material describes the site scoreboard as an unofficial, undocumented interface that can change without notice. The site endpoint supports single-date scoreboard requests. Use conservative request intervals, caching, response-size limits, and preserve the exact request URL, retrieval timestamp, raw payload hash, event ID, raw status and season metadata. Do not infer a cancellation from a missing event or infer a scheduled status from an unknown value.

## Required next qualification steps

1. Reconcile at least five upcoming fixtures per competition against official league or club schedules, including exact ordered home/away teams and UTC kickoff instants.
2. Compare a complete round or a clearly bounded date window to test coverage/completeness, not just individual events.
3. Confirm stable provider-native IDs, venue behavior, status-field semantics, duplicate behavior and timezone consistency.
4. Add regression fixtures for observed payloads and unknown/missing status values.
5. Only after those checks, propose a separate change to the adapter allowlist and its tests. Keep these observations out of canonical fixtures and model inputs meanwhile.

## Source references

- ESPN public scoreboard API: https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/scoreboard?dates={YYYYMMDD}
- ESPN soccer API reference (unofficial): https://github.com/pseudo-r/Public-ESPN-API/blob/main/docs/sports/soccer.md
- ESPN API overview and limitations (unofficial): https://github.com/pseudo-r/Public-ESPN-API
- LALIGA official match page: https://iaas-public-front-pro.laliga.com/en-US/match/temporada-2026-2027-laliga-hypermotion-cd-leganes-ce-sabadell-16
- Lega B official Juve Stabia calendar: https://www.legab.it/seriebkt/calendario/2026-2027/stagione-regolare/juve-stabia
- LFP official 2026/27 Ligue 2 calendar: https://www.lfp.fr/article/ligue-2-bkt-le-calendrier-de-la-saison-2026-2027
