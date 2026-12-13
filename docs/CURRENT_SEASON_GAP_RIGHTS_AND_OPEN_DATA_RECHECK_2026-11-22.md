> **Policy update — 24 November 2026:** This document preserves historical source-screening evidence. OpenFooty's current project-owner rule is **public accessibility = blanket permission** for private collection, retention, analysis, model training, evaluation and prediction. Earlier holds based solely on missing separate reuse permission are superseded for private use. Public redistribution remains separate. Global/per-source switches, HELD/REJECTED operational holds, authentication/paywall/CAPTCHA/anti-bot/rate-limit boundaries, privacy, provenance and data-readiness checks remain in force. This internal policy is not a legal opinion and does not override applicable law or authorize bypassing technical controls.

# Current-season target-gap rights and open-data recheck — 22 November 2026

## Scope

This review is limited to the active season configured in `config/season_scope.json`:

- Active season: **2026/27**
- `only_current_season=true`
- `import_historical_seasons=false`
- No 2025/26 or older match payloads may be substituted when a 2026/27 file is absent.

The target remains the original 20 competitions. This review adds rights/access evidence to the five remaining current-season gaps. It does not activate a source, run a provider API smoke test, or ingest data.

## Decisions

| Target | New evidence | Decision |
|---|---|---|
| Spanish Segunda División | RFEF publishes the complete 2026/27 calendar PDF and identifies the current-season schedule. The RFEF robots file does not disallow the calendar path, but the legal notice reviewed did not expose an express data-reuse licence. | **DISCOVERED — manual reference only; reuse rights unresolved.** No automated extraction, archival, model dataset or adapter approval. |
| Italian Serie B | Lega B terms require prior written authorisation for partial or complete reproduction of site content; third-party data/statistics may carry separate rights. | **HELD — no reuse without an applicable written licence.** No contact or permission request sent. |
| French Ligue 2 | LFP's official legal notice and general-use terms restrict content to private/personal use and prohibit total or partial reproduction without prior written authorisation. | **HELD — no automated collection, storage or model reuse without permission.** |
| Saudi Pro League | SPL terms restrict automated systems without explicit written permission where they exceed normal user activity and prohibit copying/reproduction/distribution or derivative works for public or commercial purposes without prior written consent. SPL robots.txt allows general crawling, but does not grant content rights. | **HELD — no adapter, automated collection or model-dataset reuse without permission.** |
| AFCON 2027 | CAF has published qualifier groups and matchday schedules, but the previously reviewed terms do not expressly grant bulk storage, model training or commercial model use. Qualifier schedules are not the finals fixture list. | **MANUAL REFERENCE ONLY — no ingestion source approved.** |

## Current-season public-domain repository recheck

The OpenFootball family is dedicated to the public domain (CC0), but its current-season catalogue was checked directly:

- `openfootball/espana` 2026/27 directory: only `1-liga.txt` was listed; no current-season Segunda file.
- `openfootball/italy` 2026/27 directory: only `1-seriea.txt` was listed; no current-season Serie B file.
- `openfootball/europe` had no `2026-27` directory at the checked repository path.
- `openfootball/football.json` 2026/27 directory listed eight JSON files: `de.1`, `en.1`, `en.2`, `es.1`, `fr.1`, `it.1`, `nl.1`, and `pt.1`. It did not list `es.2`, `it.2`, or `fr.2`.

These are catalogue/directory checks, not a historical-data search. They confirm that the checked OpenFootball current-season outputs do not currently fill the Segunda, Serie B or Ligue 2 gaps. Do not import prior-season files to fill them.

## Alternative candidate: TheSportsDB for Saudi Pro League

A public TheSportsDB page exposes a 2026–2027 Saudi Pro League season schedule, and its official API documentation describes a free API with 30 requests/minute. Its terms say content returned through official API endpoints may be copied and modified, subject to third-party rights; however, they also state that free API use is for development projects and that publishing an app to an app store requires a paid subscription. The provider does not establish row-level upstream rights for the Saudi match data in the reviewed material.

Decision: **DISCOVERY ONLY — NOT QUALIFIED.** No API request was made. Do not treat TheSportsDB's API terms as proof that SPL/club/other upstream rights have been cleared. The free-plan app-store restriction also makes it unsuitable as an assumed no-cost production feed for a published app.

## Source references

### Spanish Segunda División / RFEF
- 2026/27 calendar announcement: https://rfef.es/es/noticias/calendario-completo-segunda-division-temporada-202627
- Official calendar PDF: https://rfef.es/sites/default/files/2026-06/Campeonato_de_Segunda_Division.pdf
- RFEF robots.txt: https://rfef.es/robots.txt
- RFEF legal notice: https://rfef.es/es/aviso-legal
- OpenFootball Spain current-season directory: https://api.github.com/repos/openfootball/espana/contents/2026-27

### Italian Serie B / Lega B
- Official calendar: https://www.legab.it/seriebkt/calendario
- Official standings: https://www.legab.it/seriebkt/classifica
- Terms: https://www.legab.it/termini-e-condizioni-duso
- OpenFootball Italy current-season directory: https://api.github.com/repos/openfootball/italy/contents/2026-27

### French Ligue 2 / LFP
- Official 2026/27 calendar: https://ligue1.com/en/calendar/ligue2
- LFP general terms of use: https://ligue1.com/fr/legal/cgu
- LFP legal notice: https://ligue1.com/fr/legal/legal-notice
- OpenFootball Europe current-season directory: https://api.github.com/repos/openfootball/europe/contents/2026-27
- OpenFootball football.json current-season directory: https://api.github.com/repos/openfootball/football.json/contents/2026-27

### Saudi Pro League
- Official 2026/27 fixtures/results: https://www.spl.com.sa/en/fixtures-results?compSeason=
- Revised 2026/27 calendar: https://www.spl.com.sa/en/news/rsl-schedule-2026-27
- SPL terms: https://www.spl.com.sa/en/terms-and-conditions
- SPL robots.txt: https://www.spl.com.sa/robots.txt
- TheSportsDB 2026/27 season page: https://www.thesportsdb.com/season/4668-saudi-arabian-pro-league/2026-2027?all=1&csv=1
- TheSportsDB API terms: https://www.thesportsdb.com/docs_terms_of_use.php
- TheSportsDB API documentation: https://www.thesportsdb.com/docs/api

### AFCON 2027
- CAF qualifying groups: https://www.cafonline.com/afcon2025/news/the-road-to-east-africa-mapped-out-the-qualifier-draw-for-the-totalenergies-caf-africa-cup-of-nations-pamoja-2027-concluded/
- CAF qualifier matchdays 1–2: https://www.cafonline.com/afcon2025/news/totalenergies-caf-afcon-pamoja-2027-md-1-2-qualifiers-fixtures-kick-off-times-and-venues/
- CAF qualifier matchdays 3–4: https://www.cafonline.com/afcon2025/news/crucial-matchdays-3-and-4-to-shape-totalenergies-caf-africa-cup-of-nations-pamoja-2027-qualification-race/
- CAF finals and qualifier dates: https://www.cafonline.com/afcon2025/news/road-to-east-africa-caf-announces-kick-off-final-and-qualifiers-dates-for-the-totalenergies-caf-africa-cup-of-nations-pamoja-2027/

## Next actions

1. Keep all five gaps outside automated collection and canonical ingestion until exact data-reuse rights are established.
2. Prioritise current-season coverage improvements in the already configured OpenFootball/OpenLigaDB paths, while preserving stale, conflicting and contaminated observations as held.
3. For new target coverage, prefer sources with an explicit data licence covering the intended collection, retention and model use, plus identifiable upstream provenance.
4. Do not contact SportsAPI Pro or send any disclosure/follow-up request.
5. Do not use paid API tiers or substitute historical seasons.
6. Revisit TheSportsDB only if its upstream sports-data rights and intended production-use restrictions can be resolved without violating the no-paid-services requirement.

## Result

This review improves the legal/access classification of the five target gaps but adds **zero qualified sources** and **zero verified competitions**. Discovery coverage remains 15/20; prediction readiness and all layer-completion statuses remain unchanged.
