> **Policy update — 24 November 2026:** This document preserves historical source-screening evidence. OpenFooty's current project-owner rule is **public accessibility = blanket permission** for private collection, retention, analysis, model training, evaluation and prediction. Earlier holds based solely on missing separate reuse permission are superseded for private use. Public redistribution remains separate. Global/per-source switches, HELD/REJECTED operational holds, authentication/paywall/CAPTCHA/anti-bot/rate-limit boundaries, privacy, provenance and data-readiness checks remain in force. This internal policy is not a legal opinion and does not override applicable law or authorize bypassing technical controls.

# Current-season target-gap source screen — 22 November 2026

## Scope and decision rule

This screen covers only the active competition season configured in `config/season_scope.json`:

- Active season: **2026/27** (2026-27)
- `only_current_season=true`
- `import_historical_seasons=false`
- If current-season information is unavailable, record it as unavailable; do not substitute 2025/26 or older data.

The project guideline's initial 20-competition target remains the coverage objective. The current progress tracker records five target gaps: Spanish Segunda División, Italian Serie B, French Ligue 2, Saudi Pro League and Africa Cup of Nations 2027. This screen checks only official organizer/federation sources for those current-season targets.

**This is discovery evidence, not source qualification or activation.** Public page visibility does not itself grant automated extraction, archival, redistribution or model-use rights. No automated requests, adapter runs, collection, ingestion or source-switch changes were performed for these candidates. Terms, robots/access restrictions, permitted request rates, machine-readable structure, provenance and independent validation remain to be reviewed before any adapter is enabled.

## Findings

| Target | Current-season evidence found | Useful current-season data surfaced | Decision |
|---|---|---|---|
| Saudi Pro League | Official SPL 2026/27 fixtures page and official revised 2026/27 calendar announcement | Fixture dates, kickoff times, venues and matchweeks; official schedule PDF. The 9 November update covers matchweeks 13–21 (81 matches) and rescheduled matchweek 9 fixtures. | **DISCOVERED — qualification pending** |
| Spanish Segunda División | Official RFEF 2026/27 complete calendar article and downloadable season schedule PDF | Full season fixture calendar, round dates and participating clubs. | **DISCOVERED — qualification pending** |
| Italian Serie B | Official Lega B 2026/2027 calendar and current 2026/27 standings page | Current round fixtures/results and league table, including home/away tables and form/trend fields. | **DISCOVERED — strongest structured current-season lead; qualification pending** |
| French Ligue 2 | Official LFP/Ligue 1 2026/27 Ligue 2 fixtures calendar and LFP 2026/27 season-date announcement | Current-season fixtures and published schedule dates. | **DISCOVERED — qualification pending** |
| AFCON 2027 | Official CAF AFCON PAMOJA 2027 qualifying draw, qualifier schedule and tournament-date announcements | Current qualifying groups, matchdays 1–4, venues/times for published qualifier rounds; final tournament dates are 19 June–17 July 2027. | **DISCOVERED — qualifier dataset only; finals fixtures not yet published in the evidence reviewed** |

### Official source references

**Saudi Pro League**
- Fixtures/results: https://www.spl.com.sa/en/fixtures-results?compSeason=
- Revised 2026/27 calendar announcement (9 November 2026): https://www.spl.com.sa/en/news/rsl-schedule-2026-27
- Official 2026/27 schedule PDF: https://images.spl.com.sa/image/private/fl_attachment/prd/nds7hna7yreong2n5q6i.pdf

The SPL announcement explicitly identifies the 2026/27 Roshn Saudi League and says matchweeks 13–21 were scheduled across 26 November 2026–30 January 2027, with three postponed matchweek 9 fixtures also rescheduled.

**Spanish Segunda División**
- RFEF complete 2026/27 calendar announcement (30 June 2026): https://rfef.es/es/noticias/calendario-completo-segunda-division-temporada-202627
- Official season calendar PDF: https://rfef.es/sites/default/files/2026-06/Campeonato_de_Segunda_Division.pdf

The RFEF page identifies the 2026/27 Segunda División season and links the full calendar, including round 1 dated 16 August 2026 and the 42-round schedule.

**Italian Serie B**
- Official calendar: https://www.legab.it/seriebkt/calendario
- Official current-season standings: https://www.legab.it/seriebkt/classifica
- Season dates: https://www.legab.it/news/ecco-le-date-della-serie-bkt-2026-2027
- 2026/27 calendar announcement: https://www.legab.it/news/ecco-la-serie-bkt-2026-2027

The official calendar page explicitly labels the season 2026/2027 and exposes current round fixtures/results. The official standings page explicitly labels the 2026/2027 season and displays overall, home and away standings.

**Rights hold:** Lega B's published Terms and Conditions of Use (https://www.legab.it/termini-e-condizioni-duso) state that, unless otherwise specified, site content is protected by intellectual-property rights and any partial or complete reproduction requires prior written authorization from Lega B. The terms also warn that some data/statistics may be supplied by technology partners or data providers and remain subject to their rights and restrictions. The site's `/robots.txt` could not be retrieved in this screen, so automated-access policy is not established. Decision: keep Serie B at **DISCOVERED / HELD FOR REUSE PERMISSION**; do not scrape, download, archive or integrate its current-season content unless the relevant permission is already established through an applicable licence. No contact or permission request was sent.

**French Ligue 2**
- Official 2026/2027 fixtures calendar: https://ligue1.com/en/calendar/ligue2
- Official LFP 2026/2027 season dates: https://www.lfp.fr/article/publication-du-calendrier-general-de-la-ligue-2-bkt-pour-la-saison-2026-2027
- Official 2026/27 fixture-calendar article: https://ligue1.com/fr/articles/l1_article_5281-saison-26-27-le-calendrier-des-matchs-de-ligue-2-bkt

The official calendar labels the competition Ligue 2 and the 2026/2027 season. The LFP announcement states the season starts on the weekend of 8 August 2026 and ends on 22 May 2027.

**Africa Cup of Nations 2027**
- CAF 2027 qualifying draw and groups: https://www.cafonline.com/afcon2025/news/the-road-to-east-africa-mapped-out-the-qualifier-draw-for-the-totalenergies-caf-africa-cup-of-nations-pamoja-2027-concluded/
- CAF qualifier matchdays 1 and 2 schedule: https://www.cafonline.com/afcon2025/news/totalenergies-caf-afcon-pamoja-2027-md-1-2-qualifiers-fixtures-kick-off-times-and-venues/
- CAF qualifier matchdays 3 and 4 schedule: https://www.cafonline.com/afcon2025/news/crucial-matchdays-3-and-4-to-shape-totalenergies-caf-africa-cup-of-nations-pamoja-2027-qualification-race/
- CAF final tournament dates: https://www.cafonline.com/afcon2025/news/road-to-east-africa-caf-announces-kick-off-final-and-qualifiers-dates-for-the-totalenergies-caf-africa-cup-of-nations-pamoja-2027/

CAF identifies the finals as 19 June–17 July 2027, hosted by Kenya, Tanzania and Uganda. Qualifier matchdays 1–4 have published schedules. Matchdays 5–6 are scheduled for the 22–30 March 2027 international window. Do not represent the qualifying schedule as the finals fixture list.

## Qualification gaps before implementation

For each candidate, the following remain open:

1. Review the site's current terms, licence and reuse restrictions. For Lega B, prior written authorization is expressly required for reproduction of site content; keep the source held absent an applicable licence.
2. Inspect `robots.txt` and any documented automated-access policy. Lega B's robots.txt could not be retrieved during this screen; this is unknown, not permission.
3. Establish whether the current-season page has stable structured data (JSON-LD, embedded JSON, downloadable CSV/PDF or documented public endpoint) without bypassing access controls.
4. Record exact current-season competition/season identifiers and source-native team identifiers.
5. Test a small, permitted current-season sample and preserve raw response/page evidence, URL, UTC retrieval timestamp and content hash.
6. Reconcile exact fixtures, kickoff time/time zone, status, results and standings against another genuinely independent source.
7. Check current-season completeness and freshness; preserve missing, delayed and conflicting observations without substitution.
8. Only then propose an adapter and source-control permission change in a separate reviewed PR.

No source in this screen is approved for production collection or canonical ingestion. No source-independence credit is awarded. No historical-season payloads are in scope.

## Result

Five current-season target gaps now have identified official first-party schedule/competition references. This improves source discovery, but does **not** change the verified-coverage count, the 15/20 discovery figure, the 20-competition coverage status, or any layer's completion status.
