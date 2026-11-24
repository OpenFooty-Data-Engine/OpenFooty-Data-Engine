# Layer 4 — official schedule source screen (23 November 2026)

## Purpose

This is a discovery and qualification note produced without Firecrawl. Public GitHub repository files were inspected through the connected GitHub integration; official league pages were checked through ordinary public web search. No access controls, login walls, CAPTCHAs, anti-bot measures, rate limits or technical restrictions were bypassed.

This note does not activate any source, authorize automated collection, or change the Layer 4 collection-eligibility count.

## New/strengthened official schedule leads

| Target | Official source | Evidence found | Current decision |
|---|---|---|---|
| Spain — Segunda División (LALIGA HYPERMOTION) | https://www.laliga.com/en-GB/laliga-hypermotion/calendar and https://www.laliga.com/en-US/laliga-hypermotion/results | Official 2026/27 calendar page and results page are live. The official competition page displayed the 23 November 2026 AD Ceuta–UD Almería fixture at 19:30 local time; the results page exposes matchday, date, time and ordered teams and warns that dates/times may change. | DISCOVERED — official manual reference. No automated collection or retention approval established. |
| Italy — Serie BKT | https://www.legab.it/seriebkt/calendario | Official 2026/27 calendar is live. The page displayed Matchday 12 results and Matchday 13 upcoming fixtures, including Cesena–Ascoli on 24 November 2026 at 20:00. | DISCOVERED — official manual reference. No automated collection or retention approval established. |
| France — Ligue 2 BKT | https://www.lfp.fr/article/ligue-2-bkt-le-calendrier-de-la-saison-2026-2027 and https://www.lfp.fr/assets/L2_BKT_2627_CALENDRIER_1_b72bdd1ad8.pdf | LFP publishes the complete 34-matchday 2026/27 schedule and a downloadable official calendar. Its 23 November update also records later rescheduled fixtures; the official notice identifies FC Nantes–Grenoble on 23 November at 20:45. | DISCOVERED — official manual reference. No automated collection or retention approval established. |
| Saudi Arabia — Saudi Pro League | https://www.spl.com.sa/en/fixtures-results and https://www.spl.com.sa/en/news/spl-announces-2026-27-rsl-fixture-schedule | Official SPL fixture/results page is public. The league announced a 306-match, 34-round 2026/27 schedule running 13 August 2026 to 29 May 2027. | DISCOVERED / HELD for automated collection. SPL terms restrict automated systems without explicit written permission and restrict copying/reproduction/distribution without prior written consent. |

### Saudi Fantasy API mirror — technical findings, not an approved feed

The public GitHub repository https://github.com/TopMarx/spl describes its data as fetched from the official Fantasy Saudi Pro League API at https://en.fantasy.spl.com.sa/api/. Its MIT licence applies to code and tooling only; the repository's Data Notice says the underlying data remains the property of the Saudi Pro League and its data providers and is subject to the league API's terms.

The public `latest/spl-fixtures.json` snapshot was structurally inspected through GitHub:
- 306 fixture records for the 2026 season;
- 201 records had kickoff timestamps later than 23 November 2026;
- zero missing kickoff timestamps;
- zero duplicate fixture IDs;
- 18 team records in the published teams CSV;
- the repository's fetch manifest reported a completed run at 2026-11-21 02:34:22 UTC.

The published `latest/spl-bootstrap.json` file was empty at inspection time. The repository's CSV fixture/team files and season fixture JSON were present. The fixture JSON contains Fantasy-game fields and provisional match states; it is not an official league schedule export. The manifest is two days old at review time.

**Decision:** do not adopt this mirror or call the Fantasy API. SPL website terms (updated 31 July 2025) prohibit automated systems such as robots/spiders without explicit written permission and prohibit copying, reproducing, publishing, transmitting or distributing SPL content without prior written consent. The mirror's MIT code licence does not grant rights in the underlying football data. Keep this as a discovery/technical-quality lead only; do not retain new payloads, schedule recurring calls, ingest canonically, redistribute, train or predict from it.

## Revised interpretation of the remaining coverage gaps

- Segunda, Serie B and Ligue 2 now each have identifiable official current-season schedule pages. That improves source discovery and provides a manual ground-truth reference for validating candidate feeds; it does not by itself provide an automated, reusable feed.
- Saudi has an official public schedule and a technically complete-looking community mirror, but the league's terms make automated retrieval/reuse permission a blocker absent written permission.
- AFCON 2027 finals fixtures remain unpublished as of this review. CAF's public information describes the qualifying schedule and confirms the tournament dates (19 June–17 July 2027), but qualifier fixtures must not be substituted for finals fixtures.
- FIFA World Cup 2026 is completed and is not a missing upcoming-fixture schedule.

## Count and control impact

No source switch, source status, allowed-operation list, source adapter, canonical dataset or prediction input was changed. The existing Layer 4 collection-eligibility count remains **11/20**. The existing discovery accounting remains **19/20 candidate leads**; these official pages strengthen source references for the three second divisions and Saudi but do not qualify them for automated collection. Layer 4 remains **IN PROGRESS**.

## Sources

- LALIGA HYPERMOTION calendar: https://www.laliga.com/en-GB/laliga-hypermotion/calendar
- LALIGA HYPERMOTION results and schedule-change notice: https://www.laliga.com/en-US/laliga-hypermotion/results
- Lega B official calendar: https://www.legab.it/seriebkt/calendario
- LFP 2026/27 Ligue 2 schedule: https://www.lfp.fr/article/ligue-2-bkt-le-calendrier-de-la-saison-2026-2027
- LFP official full calendar PDF: https://www.lfp.fr/assets/L2_BKT_2627_CALENDRIER_1_b72bdd1ad8.pdf
- Saudi Pro League fixtures/results: https://www.spl.com.sa/en/fixtures-results
- Saudi Pro League 2026/27 schedule announcement: https://www.spl.com.sa/en/news/spl-announces-2026-27-rsl-fixture-schedule
- Saudi Pro League terms and conditions: https://www.spl.com.sa/en/terms-and-conditions
- Fantasy SPL mirror repository and data notice: https://github.com/TopMarx/spl
- CAF AFCON 2027 tournament/qualifier information: https://www.cafonline.com/afcon2025/news/everything-you-need-to-know-about-totalenergies-caf-afcon-pamoja-2027
