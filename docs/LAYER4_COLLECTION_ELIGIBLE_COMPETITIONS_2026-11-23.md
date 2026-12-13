> **Current project-owner rule — 24 November 2026:** public accessibility = blanket permission for private internal collection, retention, analysis, training, evaluation and prediction. Source switches gate new network retrieval; record-level quality, provenance and feature checks determine what may be promoted or used. Public redistribution and commercial use remain separate. This count is collection eligibility only, not model readiness.

# Layer 4 — collection-eligible target competition count (23 November 2026)

## Decision and counting rule

**Count: 11 of 20 target competitions have a current-season fixture source whose present source-control state permits collection or quarantine collection.**

This is a narrow Layer 4 collection-eligibility count, not a claim that 11 competitions are prediction-ready, canonical-ingestion approved, fully accurate, fresh, or covered for every lifecycle state.

A target is counted only where:
1. a current-season fixture dataset or API feed is identified for that target;
2. the source-control registry currently permits `collection` or `quarantine_collection`; and
3. the source switch and collector allowlist permit that collection activity, and the collection uses normal public routes without bypassing technical access controls.

The count excludes discovery-only, technical-test-only, held, disabled, manual-reference-only and rights-unresolved sources. It also excludes a competition where the endpoint is known not to contain current upcoming fixtures.

## Counted competitions

| # | Target competition | Counted source | Current permission state | Qualification / quality caveat |
|---:|---|---|---|---|
| 1 | England — Premier League | OpenFootball JSON | `COLLECTION_APPROVED` (CC0) | Current fixture file exists; official Matchweek 12 audit found 10/10 pairings but only 2/10 date-and-clock matches. OpenLigaDB also provides quarantine observations; its local/UTC fields disagree by one hour. |
| 2 | England — Championship | OpenFootball JSON | `COLLECTION_APPROVED` (CC0) | Current-season file exists; only 6 of 24 sampled rows were covered by the EFL selected-TV official schedule, leaving 18 unverified. |
| 3 | Spain — La Liga | OpenFootball JSON | `COLLECTION_APPROVED` (CC0) | Current-season file exists; official sample found missing kickoff times and date conflicts. |
| 4 | Germany — Bundesliga | OpenFootball JSON | `COLLECTION_APPROVED` (CC0) | Current-season file exists; 9/9 sample pairings/date/clock values matched. Timezone identifiers remain absent. OpenLigaDB independently supplies quarantine observations, with one known one-day conflict in a larger sample. |
| 5 | Italy — Serie A | OpenFootball JSON | `COLLECTION_APPROVED` (CC0) | Current-season file exists; the official sample found a stale Juventus–Venezia date and a Monza–Fiorentina time conflict. Keep affected rows held. |
| 6 | France — Ligue 1 | OpenFootball JSON | `COLLECTION_APPROVED` (CC0) | Current-season file exists; 9/9 official sample pairings/date/clock values matched. Timezone identifiers remain absent. |
| 7 | Netherlands — Eredivisie | OpenFootball JSON | `COLLECTION_APPROVED` (CC0) | Current-season file exists; small official date/clock sample passed, but timezone identifiers and full-season validation remain open. |
| 8 | Portugal — Primeira Liga | OpenFootball JSON | `COLLECTION_APPROVED` (CC0) | Current-season file exists, but the 7-row official Matchday 12 comparison found 0/7 ordered pairings matching. Keep this competition's observations held from downstream use pending revalidation. |
| 9 | Germany — 2. Bundesliga | OpenLigaDB | `QUARANTINE_ONLY` (ODbL; quarantine collection only) | 63/63 sampled ordered pairings matched the official DFL season schedule; all dates fell within official matchday windows. Exact kickoffs and lifecycle states are not fully verified. |
| 10 | Europe — UEFA Europa League | OpenLigaDB | `QUARANTINE_ONLY` (ODbL; quarantine collection only) | 18/18 Matchday 5 pairings and UTC kickoffs matched UEFA; sample rows were last updated 14 September, so freshness/full-season completeness remain unproven. |
| 11 | Europe — UEFA Conference League | OpenLigaDB | `QUARANTINE_ONLY` (ODbL; quarantine collection only) | 18/18 Matchday 4 pairings and UTC kickoffs matched UEFA; sample rows were last updated 12 October, so freshness/full-season completeness remain unproven. |

OpenLigaDB also has Premier League and Bundesliga observations, but these overlap targets already counted through OpenFootball and therefore do not increase the unique competition total.

## Explicit exclusions

- **UEFA Champions League / OpenLigaDB:** the corrected `ucl2026` endpoint returned only 32 records, all in group 1, with no future-date candidates after 23 November. It is not counted as a current upcoming-fixture feed.
- **ESPN:** the 24 November qualification expanded the adapter to five competitions. Its 40-fixture sample passed 40/40 ordered pairings and kickoff instants across Premier League, Ligue 1, Primeira Liga, Spanish Segunda and Italian Serie B. The source remains QUARANTINE_ONLY. Segunda and Serie B were already within the 17 Open-matchday targets, so this adds an independent source but does not change the unique target count. Ligue 2 remains excluded because exact dates/times conflict with the official LFP calendar.
- **Open-matchday:** re-enabled for private quarantine collection under the public-accessibility blanket-permission policy; it remains an aggregator and its upstream declarations are provenance metadata, not independent corroboration.
- **OpenFootAPI, TheSportsDB and SportStatsAPI:** technical-test/discovery-only because source lineage, lifecycle semantics or fixture completeness remain unresolved. SportsEvents24 and the TopMarx SPL mirror are enabled for Saudi quarantine collection, but their data remains quality/provenance limited.
- **Spanish Segunda and Italian Serie B:** ESPN `esp.2` and `ita.2` now pass full-round official schedule reconciliation and are enabled for private quarantine collection. Open-matchday also provides quarantine fixtures. **French Ligue 2:** ESPN `fra.2` has 9/9 ordered pairings but exact dates/times remain unresolved against the official LFP calendar; do not enable it yet. The inspected Football-Data.co.uk files contain completed results only.
- **Saudi Pro League:** SportsEvents24's public API and the TopMarx/spl public mirror are enabled for private quarantine collection; freshness, lifecycle semantics and row-level lineage remain unresolved.
- **FIFA World Cup 2026:** completed; no upcoming fixtures expected.
- **AFCON 2027:** finals schedule not yet published; qualifier fixtures are not finals fixtures.

## Operational boundaries

- OpenFootball's CC0 status permits collection, but does not cure missing/stale results, missing timezone metadata, wrong dates/times or incorrect pairings. Preserve the source observations and their conflicts; do not silently correct or promote them.
- OpenLigaDB remains `QUARANTINE_ONLY`. Preserve attribution and comply with ODbL 1.0 share-alike requirements if a modified database is redistributed. Canonical production ingestion, model training and prediction remain blocked pending separate production/model readiness gates.
- ESPN, Open-matchday and the Saudi public feeds are active for private quarantine collection only. OpenFootAPI, TheSportsDB, SportStatsAPI and token-gated feeds remain technical-test/discovery-only or inactive; no production model source is enabled by this count.
- No API keys, paid trials, subscriptions, secrets, provider contacts or deployments were used or changed for this count.

## Conclusion

The evidence supports **11/20 collection-eligible target competitions** under the rule above. It does **not** support 11/20 verified or prediction-ready competitions. Layer 4 remains **IN PROGRESS** until fixture identity/kickoff accuracy, freshness, provenance, duplicate handling, change detection and scheduled/postponed/cancelled lifecycle coverage meet the project's acceptance criteria.

Evidence references:
- `docs/TARGET_SOURCE_COVERAGE_MATRIX_2026-11-18.md`
- `docs/PROGRESS_TRACKER.md` (23 November 2026 source and fixture audits)
- `docs/LAYER4_CURRENT_SEASON_SOURCE_RIGHTS_2026-11-23.md`
- `docs/ESPN_FIXTURE_SOURCE_QUALIFICATION_2026-11-24.md`
- `docs/LAYER4_OPENLIGADB_UEFA_ENDPOINT_RECHECK_2026-11-23.md`
- `config/source_controls.json`


## Superseding project-owner decision — public accessibility blanket permission (23 November 2026)

The project owner has directed that public accessibility is blanket permission for OpenFooty use. This supersedes the earlier exclusion of Open-matchday based solely on its upstream published terms. The source is re-enabled for quarantine collection only; the existing technical no-bypass rule remains in force.

**Updated collection-eligible target count: 17/20.** Open-matchday's existing allowlisted collector covers 17 target competitions: Premier League, Championship, La Liga, Segunda División, Bundesliga, 2. Bundesliga, Serie A, Serie B, Ligue 1, Ligue 2, UEFA Champions League, UEFA Europa League, UEFA Conference League, Eredivisie, Primeira Liga, Scottish Premiership and Turkish Süper Lig. These are collection-eligible in the narrow sense that the source-control gate permits `quarantine_collection`; this is not a claim of complete, accurate, fresh or independently corroborated fixture data.

The three targets outside the collector are Saudi Pro League, FIFA World Cup and AFCON 2027. The 2026 World Cup is complete and has no upcoming fixtures; AFCON finals fixtures are awaiting publication. Saudi remains the next active coverage gap.

### Quarantine and quality boundaries

- No Open-matchday row is promoted to canonical ingestion or prediction by this decision.
- The 23 November snapshot contained 290 Segunda fixtures, 260 Serie B fixtures and 191 Ligue 2 fixtures. The first two had no zero-time placeholders in that snapshot; Ligue 2 had 90/191 zero-time placeholders (47.1%).
- The five-column CSV schema (`gw,date,time,home,away`) has no provider-native fixture ID, timezone identifier or explicit scheduled/postponed/cancelled status.
- The publisher's upstream-source declarations must be retained as provenance metadata. Open-matchday remains an aggregator, not an independent corroborating source.
- Official league calendars remain reconciliation references. Preserve conflicting or missing observations; do not silently infer kickoff times or lifecycle states.
- Collector remains capped at two runs per ISO week and 30-day private quarantine retention. No direct upstream provider requests or technical access-control bypass is permitted.

This 17/20 count replaces the earlier 11/20 count for collection eligibility only. Prediction readiness remains separately unapproved and requires field-level quality checks.


## Saudi Pro League addition — 23 November 2026

The public-accessibility blanket-permission rule is now applied to the anonymous SportsEvents24 structured API. A gated, quota-aware quarantine collector is implemented and enabled for Roshn Saudi League 2026/27 tournament ID `5473`. The collector requests a rolling seven-day window once daily, respects the provider's 100 requests/day/IP, 10 requests/minute/IP, 100 rows/page and 5,000 rows/month/IP limits, honors `Retry-After` by stopping on HTTP 429, and retains raw JSON payloads with SHA-256 in a private 30-day artifact.

The source is `QUARANTINE_ONLY`; it is not prediction-ready. Nine 26–28 November Matchweek 13 fixtures matched the official SPL revised calendar 9/9 for ordered teams, dates, UTC kickoff times and venues. A duplicate tournament catalogue ID (`158003`) returned the same nine fixtures but with null timezone-confidence; the collector uses ID `5473` only. The API's `upcoming/result` category is not an official lifecycle status, and row-level upstream lineage is absent. Lifecycle remains unknown.

**Updated Layer 4 collection-eligibility count: 18/20.** This adds Saudi Pro League to the 17 competition targets enabled for quarantine collection. FIFA World Cup 2026 is complete; AFCON 2027 finals fixtures remain unpublished. This 18/20 figure is collection eligibility only, not canonical or prediction readiness.

Evidence: `diagnostics/sportsevents24_saudi_pro_league_qualification_2026-11-23.json`, `src/openfooty/sportsevents24_quarantine.py`, and `.github/workflows/collect-sportsevents24-saudi-quarantine.yml`.


## 24 November 2026 — independent ESPN second-tier source added

The ESPN public scoreboard now has five qualified competition slugs for quarantine collection: `eng.1`, `fra.1`, `por.1`, `esp.2` and `ita.2`. The 24 November full-round checks matched 11/11 Segunda Matchday 16 fixtures against RFEF and 10/10 Serie B Matchday 13 fixtures against Lega B, including kickoff instants after timezone conversion. This provides an independent public source for two competitions already counted through Open-matchday; **the unique collection-eligible target count remains 18/20**.

Ligue 2 `fra.2` returned 9/9 official round pairings, but ESPN dates span 4, 5 and 7 December while the LFP calendar PDF lists 4 December. It remains excluded until exact date/time reconciliation is completed.

Evidence: `docs/ESPN_SECOND_TIER_DISCOVERY_2026-11-24.md`, `diagnostics/espn_second_tier_qualification_2026-11-24.json`.
