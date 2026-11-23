# Lower-Division Fixture Source and Rights Screen — 2026-11-24

## Purpose and boundary

This is a source-discovery and reuse-rights screen for the 2026/27 Segunda División (LALIGA HYPERMOTION), Serie BKT and Ligue 2 fixture targets. It does not authorize production ingestion, model use, prediction, redistribution or a source-control switch.

Project-owner policy: **public accessibility = blanket permission** for private quarantine collection only where technically accessible and where no explicit publisher reuse restriction applies. This policy does not override a source's published terms, third-party rights, technical access controls, authentication, rate limits or robots restrictions. Rights and model eligibility remain separate gates.

Screen timestamp: 2026-11-24 00:10 EAT (UTC+3).

## Findings

| Competition | Candidate source | Current-season evidence | Rights / access result | Decision |
|---|---|---|---|---|
| Segunda División (Spain) | Official LALIGA calendar and results pages | Official 2026/27 calendar and results pages exist. Results page exposed Jornada 15 (20–23 Nov 2026) with match dates, kickoff times, teams and match outcomes. | LALIGA terms limit content access to personal/non-commercial use and prohibit copying, reproducing, distributing, adapting or publicly communicating content without rights-holder authorization or legal permission. | **Do not collect or store fixture content** under current terms. Manual source reference only; seek written permission or a separately licensed feed. |
| Serie BKT (Italy) | Official Lega B calendar | Official 2026/27 calendar page exposes season, 38 rounds and team selector; live extraction returned Jornada 12 (20–22 Nov 2026). Official calendar announcement states season dates and round structure. | Lega B terms say site content is protected and any partial or complete reproduction requires prior written authorization. They also warn that some content may be supplied by partners and subject to their rights. | **Do not collect or store fixture content** without prior written authorization from Lega B and any applicable data supplier. |
| Ligue 2 (France) | FixtureDownload | Public 2026/27 Ligue 2 page lists full-fixture CSV, XLSX, iCal and JSON exports; default timezone is UTC. | Site terms limit downloads to personal, non-commercial use and prohibit redistribution/commercial exploitation and storing content in another website or electronic retrieval system. | **Do not collect or store fixture content** for OpenFooty. Terms conflict with the proposed quarantine archive. |
| Ligue 2 (France) | FFF/LFP general competition calendar PDF | Official 2026–27 competition calendar lists Ligue 2 round dates (J1, J2, etc.) but does not provide team pairings or kickoff times. | Official calendar document is accessible; no match-level fixture feed was identified in this document. | Use only as contextual schedule evidence; it is not a fixture source. |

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

1. Keep all three target competitions outside the current quarantine-collection count until a source with compatible reuse terms is found or written permission is obtained.
2. Continue searching for current-season public feeds that explicitly permit automated retrieval and private storage, preferably CC0 or a clear open-data licence.
3. If a new source is only publicly viewable under restrictive terms, record it as a discovery/reference source; do not turn public visibility into permission to reproduce or archive its content.
4. Do not change prediction inputs, canonical ingestion or source-control switches based on this screen.

## Qualification status

- Segunda División: **source found; reuse restricted; no collection approved**.
- Serie BKT: **source found; reproduction requires prior written permission; no collection approved**.
- Ligue 2: **third-party current-season schedule found; terms prohibit the proposed storage/reuse; official general calendar lacks match-level pairings; no collection approved**.
- Open-data alternatives: **current-season lower-division coverage not found in the inspected repositories**.

This is a dated screening result, not a legal opinion. Recheck source terms and current-season availability before any future qualification decision.
