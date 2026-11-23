# Lower-Division Fixture Source and Rights Screen — 2026-11-24

## Purpose and boundary

This is a source-discovery and reuse-rights screen for the 2026/27 Segunda División (LALIGA HYPERMOTION), Serie BKT and Ligue 2 fixture targets. It records discovery evidence only. The updated project policy permits private model use in principle; this screen does not enable a source switch or establish model-data readiness.

Project-owner policy (updated 24 November 2026): **public accessibility = blanket permission** for private collection/retention, model training, evaluation and prediction use. This supersedes the earlier collection-only interpretation in this screen. The source-specific terms recorded below remain evidence about publishers and upstream provenance; they are not a separate project-policy veto on private model use. Do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks or rate limits. Redistribution remains separate. Data still must pass the Model Data Readiness Gate before it enters a model run.

Screen timestamp: 2026-11-24 00:10 EAT (UTC+3). A further provider screen was completed later in this work session.

## Findings

| Competition | Candidate source | Current-season evidence | Rights / access result | Decision |
|---|---|---|---|---|
| Segunda División (Spain) | Official LALIGA calendar and results pages | Official 2026/27 calendar and results pages exist. Results page exposed Jornada 15 (20–23 Nov 2026) with match dates, kickoff times, teams and match outcomes. | LALIGA terms limit content access to personal/non-commercial use and prohibit copying, reproducing, distributing, adapting or publicly communicating content without rights-holder authorization or legal permission. | **Do not collect or store fixture content** under current terms. Manual source reference only; seek written permission or a separately licensed feed. |
| Serie BKT (Italy) | Official Lega B calendar | Official 2026/27 calendar page exposes season, 38 rounds and team selector; live extraction returned Jornada 12 (20–22 Nov 2026). Official calendar announcement states season dates and round structure. | Lega B terms say site content is protected and any partial or complete reproduction requires prior written authorization. They also warn that some content may be supplied by partners and subject to their rights. | **Do not collect or store fixture content** without prior written authorization from Lega B and any applicable data supplier. |
| Ligue 2 (France) | FixtureDownload | Public 2026/27 Ligue 2 page lists full-fixture CSV, XLSX, iCal and JSON exports; default timezone is UTC. | Site terms limit downloads to personal, non-commercial use and prohibit redistribution/commercial exploitation and storing content in another website or electronic retrieval system. | **Do not collect or store fixture content** for OpenFooty. Terms conflict with the proposed quarantine archive. |
| Ligue 2 (France) | FFF/LFP general competition calendar PDF | Official 2026–27 competition calendar lists Ligue 2 round dates (J1, J2, etc.) but does not provide team pairings or kickoff times. | Official calendar document is accessible; no match-level fixture feed was identified in this document. | Use only as contextual schedule evidence; it is not a fixture source. |

## Additional candidate: DataSportsAPI (promising; qualification incomplete)

DataSportsAPI is the strongest candidate found so far for these lower divisions because its current API documentation describes a broad multi-competition feed and its published terms permit use in the customer's own apps, websites, products and analysis, including commercial use.

- Product/docs: https://datasportsapi.com/
- Fixture-by-date endpoint: https://datasportsapi.com/docs/fixtures/list/
- Competition directory: https://datasportsapi.com/docs/leagues/
- Free plan and limits: https://datasportsapi.com/docs/limits/
- Published terms: https://datasportsapi.com/terms/
- Signup: https://datasportsapi.com/signup/

Documented capabilities:
- The API offers fixture-by-UTC-date queries by league, category, country or whole sport.
- Upcoming and live fixtures are not restricted by the Free plan's past-history window.
- The Free plan currently advertises 1,000 requests/day during beta and 10 requests/minute; the site says the regular daily allowance will later fall to 100.
- The API describes 19,000+ leagues/competitions (other current site sections round this to 21,000+) and 860,000+ fixtures. Exact coverage must be checked using its coverage/directory endpoints.
- Fixture objects use stable provider-issued IDs and typed status fields.
- Its terms, last updated 23 November 2026, allow use in the customer's own apps, websites, products and analysis, including commercial products. They prohibit reselling, sublicensing or redistributing the raw data as a data feed/API, or using it to build a competing data service.

Rights interpretation for this project: the published terms appear compatible with private quarantine storage and use of selected fixture fields inside OpenFooty's own application, provided OpenFooty does not resell or re-publish the raw feed. This is a provider-term assessment, not a determination of the upstream source's rights in every underlying data item; upstream attribution and restrictions still need review.

**Not yet verified:** exact provider league IDs and current-season 2026/27 fixture coverage for Segunda División, Serie BKT and Ligue 2. The public documentation exposes the API contract, but authenticated coverage/directory calls require an API key. No key was supplied or created in this screen, so no provider data was fetched and no source is activated.

Qualification status: **candidate pending credentialed coverage verification**. Do not add it to the collection-eligible count until each competition is confirmed by exact league ID, current season, upcoming fixture presence, source-native IDs, status semantics, timezone and a live payload/hash audit. Keep any eventual integration quarantine-only first.

## Open-data repository coverage check

The following public-domain OpenFootball repositories were checked at the 2026/27 season path level:

- `openfootball/espana`: historical `2-liga2.txt` files exist through 2025/26; the 2026/27 directory currently contains `1-liga.txt`, with no `2-liga2.txt` file or commit history for that path.
- `openfootball/italy`: historical `2-serieb.txt` files exist through 2025/26; the 2026/27 directory currently contains `1-seriea.txt`, with no `2-serieb.txt` file or commit history for that path.
- `openfootball/europe`: France has a 2026/27 Ligue 1 source file, but no 2026/27 Ligue 2 file. The repository has a 2025/26 Ligue 2 file.
- `regrag/france`: the CSV repository's Ligue 2 files end at 2019/20 in the inspected tree.

The OpenFootball project describes its datasets as public-domain/CC0. However, the current-season lower-division files needed for these three competitions were not present in the checked paths. Older-season coverage does not qualify as a current fixture feed.

## Source URLs

### Official competition pages
- LALIGA HYPERMOTION calendar: https://www.laliga.com/laliga-hypermotion/calendario
- LALIGA HYPERMOTION results: https://www.laliga.com/laliga-hypermotion/resultados
- LALIGA legal terms: https://www.laliga.com/informacion-legal/legal-web
- Lega B Serie BKT calendar: https://www.legab.it/seriebkt/calendario
- Lega B terms: https://www.legab.it/termini-e-condizioni-duso
- FFF/LFP 2026–27 general competition calendar: https://media.fff.fr/uploads/files/db509044d79863d25e097a847f53638a.pdf

### Third-party and open-data candidates
- FixtureDownload Ligue 2 2026/27: https://fixturedownload.com/?page=2
- FixtureDownload terms: https://fixturedownload.com/terms
- OpenFootball Spain: https://github.com/openfootball/espana
- OpenFootball Italy: https://github.com/openfootball/italy
- OpenFootball Europe: https://github.com/openfootball/europe
- Regrag France CSV archive: https://github.com/regrag/france
- OpenFootball football.json README: https://github.com/openfootball/football.json/blob/master/README.md

## Next actions

1. Keep official LALIGA, Lega B and FixtureDownload content outside quarantine collection unless their required permissions are obtained.
2. Obtain a DataSportsAPI Free key through the provider's signup flow, then verify exact league IDs, season IDs and upcoming fixture coverage for all three competitions. Store the key only as a GitHub Actions secret; never place it in source, reports or chat.
3. Audit returned fixtures for currentness, timezone, stable IDs, status semantics, duplicates, payload size and upstream provenance. Enforce 10 requests/minute and the documented daily quota; no retry loops on rate limits.
4. Keep any DataSportsAPI integration quarantine-only until its qualification report and tests pass. Do not redistribute raw API payloads or expose a raw-data feed.
5. Do not change prediction inputs, canonical ingestion or source-control switches based on this screen.

## Qualification status

- Segunda División: **official page found but reuse restricted; DataSportsAPI is a candidate pending authenticated coverage verification**.
- Serie BKT: **official page found but reproduction requires prior written permission; DataSportsAPI is a candidate pending authenticated coverage verification**.
- Ligue 2: **FixtureDownload schedule found but its terms prohibit proposed storage/reuse; official general calendar lacks match-level pairings; DataSportsAPI is a candidate pending authenticated coverage verification**.
- Open-data alternatives: **current-season lower-division coverage not found in the inspected repositories**.

This is a dated screening result, not a legal opinion. Recheck source terms and current-season availability before any future qualification decision.
