# Non-African worldwide competition inventory — 2026-11-18

## Purpose and rules

This is the first expanded catalogue to replace the narrow 19-target non-African list. It is a discovery and qualification inventory, not a claim that every listed competition has usable data.

- New expansion covers Europe, South America, Asia, North America, Oceania and international competitions.
- African domestic leagues and African continental competitions are excluded from new expansion. Existing African records are preserved.
- International global competitions (World Cup, Euros, Copa América, etc.) remain in scope even though teams from Africa may participate.
- Same-family repositories are not independent corroboration. OpenFootball JSON, Football.TXT and regional repositories count as one source family.
- "Advertised" and "documented" are not the same as live payload coverage.
- No competition is prediction-ready from discovery evidence alone.

## Status vocabulary

| Status | Meaning |
|---|---|
| File discovered | A specific season file exists in a public repository; counts and freshness still need audit. |
| File measured | Actual row/result counts were measured; rights, independent reconciliation and freshness may still fail. |
| API documented | Official API docs expose the competition/endpoint; no live payload coverage is implied. |
| Provider catalogue only | Provider advertises the competition/league; no actual payload verified. |
| Historical candidate | Historical dataset appears to include the competition; rights and integrity still need checks. |
| No qualified source found | No source in this audit has met the discovery threshold for this competition. |
| Held / rejected | Known rights, freshness, completeness or integrity blocker prevents use. |

## Europe

| Country / scope | Competition target | Current discovery evidence | Status / next gate |
|---|---|---|---|
| England | Premier League | OpenFootball JSON 2026/27; OpenLigaDB; StrikerAPI | File measured; latest scored date 2026-09-20, 59 days stale; OpenLigaDB has known score conflict. |
| England | Championship | OpenFootball JSON 2026/27; StrikerAPI | File measured; 88/552 scored, latest 2026-09-20; stale. |
| England | League One | OpenFootball historical JSON; Fjelstul English DB | Historical candidate; no qualified current-season feed confirmed. |
| England | League Two | OpenFootball historical JSON; Fjelstul English DB | Historical candidate; no qualified current-season feed confirmed. |
| England | National League | OpenFootball historical text | Historical file discovery only; current feed not confirmed. |
| Spain | LaLiga | OpenFootball JSON 2026/27; OpenLigaDB; StrikerAPI | File measured; 64/380 scored, latest 2026-09-20; OpenLigaDB sample has contamination. |
| Spain | Segunda División | Historical OpenFootball files; Fjelstul not in scope | No qualified current-season source found. |
| Germany | Bundesliga | OpenFootball JSON 2026/27; OpenLigaDB; StrikerAPI | File measured; 33/306 scored, latest 2026-09-20; stale. |
| Germany | 2. Bundesliga | OpenLigaDB; historical OpenFootball | OpenLigaDB candidate; independent full-competition reconciliation incomplete. |
| Germany | 3. Liga | OpenFootball historical files; schochastics | Historical candidate; exact competition membership and current feed not verified. |
| Italy | Serie A | OpenFootball JSON 2026/27; StrikerAPI | File measured; 50/380 scored, latest 2026-09-20; stale. |
| Italy | Serie B | Historical OpenFootball files; schochastics | No qualified current-season source found. |
| France | Ligue 1 | OpenFootball JSON 2026/27; StrikerAPI | File measured; 41/306 scored, latest 2026-09-20; stale. |
| France | Ligue 2 | Historical OpenFootball files; schochastics | No qualified current-season source found. |
| Netherlands | Eredivisie | OpenFootball JSON 2026/27; StrikerAPI | File measured; 62/306 scored, latest 2026-09-20; stale. |
| Netherlands | Eerste Divisie | Historical OpenFootball files; schochastics | No qualified current-season source found. |
| Portugal | Primeira Liga | OpenFootball JSON 2026/27; StrikerAPI | File measured; 58/306 scored, latest 2026-09-20; stale. |
| Portugal | Liga Portugal 2 | Historical OpenFootball files; schochastics | No qualified current-season source found. |
| Scotland | Premiership | OpenFootball text; StrikerAPI | Current file candidate is stale; latest result 2026-09-20 in prior audit? Re-measure before use. |
| Belgium | Pro League | schochastics; football-data.co.uk | Historical candidate; exact current coverage not verified. |
| Austria | Bundesliga | OpenFootball historical/current files; schochastics | Candidate only; season freshness and completeness not audited. |
| Denmark | Superliga | OpenFootball historical files; schochastics | Candidate only; season freshness and completeness not audited. |
| Norway | Eliteserien | OpenFootball historical files; schochastics | Candidate only; season freshness and completeness not audited. |
| Sweden | Allsvenskan | OpenFootball historical files; schochastics | Candidate only; season freshness and completeness not audited. |
| Poland | Ekstraklasa | OpenFootball historical files; schochastics | Candidate only; season freshness and completeness not audited. |
| Greece | Super League | schochastics; broad SportStatsAPI catalogue; exact league presence not verified | Historical/provider-catalogue candidate only. |
| Türkiye | Süper Lig | OpenFootball text | Stale file candidate; no qualified live feed. |
| Europe | UEFA Champions League | OpenLigaDB; OpenFootball; StrikerAPI | OpenLigaDB candidate with duplicate halftime anomaly; reconcile all results. |
| Europe | UEFA Europa League | OpenLigaDB; OpenFootball; StrikerAPI | OpenLigaDB has a quarantined conflicting full-time result. |
| Europe | UEFA Conference League | OpenLigaDB; OpenFootball; StrikerAPI | OpenLigaDB has duplicate halftime anomaly. |
| Europe | Domestic cups (FA Cup, DFB-Pokal, Copa del Rey, Coppa Italia, Coupe de France) | Historical datasets and provider catalogues | Target list only; no competition-by-competition current feed verification. |

## South America

| Country / scope | Competition target | Current discovery evidence | Status / next gate |
|---|---|---|---|
| Brazil | Série A | OpenFootball 2026; schochastics; BrazilianFootball/Data; SportStatsAPI catalogue | File measured: 277/380 scored in the later Football.TXT snapshot (commit 2026-10-20) vs 261/380 in the older JSON snapshot (commit 2026-09-22); 16 0-0 results are absent from JSON. Latest scored date is 2026-09-20 (59 days stale); BrazilianFootball rights unresolved. |
| Brazil | Série B | OpenFootball 2025; BrazilianFootball/Data; schochastics | File measured: 57/380 scored; stale/incomplete. |
| Brazil | Série C | BrazilianFootball/Data; schochastics | Historical candidate; data rights and incomplete seasons unresolved. |
| Brazil | Série D | BrazilianFootball/Data; schochastics | Historical candidate; data rights and incomplete seasons unresolved. |
| Brazil | Copa do Brasil | OpenFootball 2025; BrazilianFootball/Data | Historical/current-season file candidate; BrazilianFootball data rights unresolved. |
| Argentina | Primera División | OpenFootball 2025; StrikerAPI; schochastics | File measured: 240/240 scored, latest 2025-05-04; old season. |
| Uruguay | Primera División | Historical schochastics / possible provider catalogue | No verified current-season source found. |
| Chile | Primera División | Historical schochastics / possible provider catalogue | No verified current-season source found. |
| Colombia | Primera A | OpenFootball 2025; schochastics | File measured: 167/200 scored, latest 2025-03-27; stale/incomplete. |
| Ecuador | LigaPro Serie A | OpenFootball 2025; schochastics | File measured: 86/240 scored, latest 2025-05-04; stale/incomplete. |
| Paraguay | Primera División | OpenFootball 2025; schochastics | File measured: 101/138 scored, latest 2025-05-04; stale/incomplete. |
| Peru | Liga 1 | Historical schochastics / provider catalogue | No verified current-season source found. |
| Bolivia | División Profesional | Historical schochastics / provider catalogue | No verified current-season source found. |
| Venezuela | Primera División | Historical schochastics / provider catalogue | No verified current-season source found. |
| South America | Copa Libertadores | OpenFootball 2026; StrikerAPI | File measured: 126/147 scored, latest 2026-05-28; stale. |
| South America | Copa Sudamericana | OpenFootball historical/2026 files | File discovery only; audit season file and results completeness. |
| South America | Copa América | Mart Jürisoo; Fjelstul World Cup database (World Cup only) and Mart Jürisoo men's international results; exact tournament record mapping still needs validation | Historical candidate; rights/identity/sample checks required. |

## Asia

| Country / scope | Competition target | Current discovery evidence | Status / next gate |
|---|---|---|---|
| Japan | J1 League | OpenFootball 2025; GOAL API catalogue; SportStatsAPI catalogue | File measured: 136/380 scored, latest 2025-04-16; stale. |
| Japan | J2 League | GOAL API / SportStatsAPI catalogues | Provider catalogue only; no payload verified. |
| South Korea | K League 1 | GOAL API / SportStatsAPI catalogues | Provider catalogue only; no payload verified. |
| South Korea | K League 2 | SportStatsAPI catalogue | Provider catalogue only; no payload verified. |
| Saudi Arabia | Saudi Pro League | OpenFootball 2024/25; GOAL API / SportStatsAPI catalogues | File measured: 267/306 scored, latest 2025-05-02; stale. |
| China | Chinese Super League | OpenFootball 2025; GOAL API / SportStatsAPI catalogues | File measured: 79/240 scored, latest 2025-05-05; stale/incomplete. |
| Kazakhstan | Premier League | OpenFootball 2025 | File measured: 14/182 scored, latest 2025-03-09; stale/incomplete. |
| India | Indian Super League | provider catalogues; exact league presence not verified | Provider catalogue only; no payload verified. |
| Qatar | Qatar Stars League | provider catalogues; exact league presence not verified | Provider catalogue only; no payload verified. |
| UAE | UAE Pro League | provider catalogues; exact league presence not verified | Provider catalogue only; no payload verified. |
| Iran | Persian Gulf Pro League | provider catalogues; exact league presence not verified | Provider catalogue only; no payload verified. |
| Asia | AFC Champions League Elite / AFC Cup | Provider catalogues; international historical datasets | No usable current fixture/result feed verified. |
| Asia | AFC Asian Cup | Proyecto Libero / international datasets | Historical tournament candidate; source-level rights and completeness review required. |

## North America

| Country / scope | Competition target | Current discovery evidence | Status / next gate |
|---|---|---|---|
| USA | MLS | ASA API; OpenFootball 2025; StrikerAPI; SportStatsAPI | ASA API documented but live payload probe blocked; OpenFootball 164/510 scored, latest 2025-05-04 (stale). |
| USA | NWSL | ASA API; StrikerAPI | ASA API documented; no live payload counts. |
| USA | USL Championship | ASA API | API documented; no live payload counts. |
| USA | USL League One | ASA API | API documented; no live payload counts. |
| USA | USL Super League | ASA API | API documented; no live payload counts. |
| USA | MLS Next Pro | ASA API | API documented; no live payload counts. |
| Mexico | Liga MX | OpenFootball 2024/25; StrikerAPI | File measured: 340/340 scored, latest 2025-05-25; old season. |
| Mexico | Liga de Expansión MX | OpenFootball historical files | Historical file discovery only; no current feed verified. |
| Canada | Canadian Premier League | provider catalogues; exact league presence not verified | Provider catalogue only; no payload verified. |
| North America | CONCACAF Champions Cup | OpenFootball 2025 | File measured: 50/51 scored, latest 2025-05-01; stale. |
| North America | Leagues Cup / Gold Cup / CONCACAF Nations League | Provider catalogues; international datasets | Discovery only; rights and current payload coverage not verified. |

## Oceania

| Country / scope | Competition target | Current discovery evidence | Status / next gate |
|---|---|---|---|
| Australia | A-League Men | OpenFootball 2024/25; SkillCorner 10-match benchmark; SportStatsAPI catalogue | File measured: 169/176 scored, latest 2025-05-04; stale. SkillCorner is not a full results source. |
| Australia | A-League Women | SportStatsAPI catalogue | Provider catalogue only; no payload verified. |
| New Zealand | National League | provider catalogue claims; exact league membership not verified | Provider catalogue only; no payload verified. |
| Oceania | OFC Champions League | Provider catalogues / international historical data | No usable current feed verified. |

## International competitions

| Competition target | Current discovery evidence | Status / next gate |
|---|---|---|
| FIFA Men's World Cup | OpenFootball; Proyecto Libero; Fjelstul World Cup; Mart Jürisoo | Fjelstul matches file internally checked: 1,248 matches through 2022; Mart Jürisoo raw results file has 49,520 men's international records through 2026-07-19, including 2026 World Cup. Rights and independent reconciliation still required. |
| FIFA Women's World Cup | Fjelstul World Cup; international datasets | Fjelstul matches file contains 8 editions (1991–2019), not the README's stated 9; no 2023 edition in the audited file. Rights and independent validation required. |
| UEFA European Championship | Proyecto Libero; OpenFootball; Mart Jürisoo | Historical tournament candidate; upstream sheet rights must be checked. |
| Copa América | Mart Jürisoo; international datasets | Historical candidate; rights/identity checks required. |
| AFC Asian Cup | Mart Jürisoo international results may contain tournament records; exact record coverage not yet mapped | Historical candidate; source-level rights review required. |
| CONCACAF Gold Cup | Mart Jürisoo; international datasets | Historical candidate; independent tournament file not yet qualified. |
| UEFA Nations League | OpenFootball / provider catalogues | No complete current source verified. |
| International senior friendlies | Mart Jürisoo (men's); current provider catalogues | Historical men's results candidate; no broad future fixtures feed verified. |
| FIFA Club World Cup | Provider catalogue only; exact competition membership and season payload not verified | Current and historical coverage requires separate audit. |
| Women's international fixtures/results | Separate women's results datasets and provider catalogues | No comprehensive independent source qualified yet. |

## Coverage interpretation and next actions

1. This catalogue has more than 70 target competitions, but most are discovery-only or historical candidates. It does **not** claim 70 usable competitions.
2. The OpenFootball family is the broadest public-domain file family identified so far, but sampled current-season files are stale. Its daily JSON build does not mean the upstream source data are refreshed daily.
3. The strongest near-term current-feed candidates are ASA for North America and SportStatsAPI for broad current-season coverage, but both need live payload/rights gates. SportStatsAPI requires an owner-approved free account/key and its current terms page has a future-dated revision anomaly.
4. StrikerAPI remains a smaller multi-region candidate with explicit model/storage terms but unresolved upstream lineage and no owner approval for account/key creation.
5. GOAL API remains rights hold because its terms disclaim rights to underlying sports data.
6. Historical breadth candidates are schochastics (1.24m matches, ODC-BY), Mart Jürisoo international results (CC0), Proyecto Libero (CC BY 4.0 compilation with source-level caveats), Fjelstul English and World Cup databases (CC BY-SA 4.0), and BrazilianFootball/Data (MIT software licence does not clearly cover match data).
7. The next ledger must attach actual source commit, file hashes, row counts, score completeness, latest result date, timezone completeness, identity anomalies, licence evidence and reconciliation results to each source/competition pair.
8. No competition in this catalogue is newly prediction-ready. The Brazil Série A 2026 cross-format mismatch is a concrete example of why same-family source files must be version-reconciled. Preserve all existing production records and model configuration.

Related tracking: [Issue #147 ASA](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/147), [#148 historical datasets](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/148), [#149 StrikerAPI](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/149), [#150 GOAL API](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/150), [#151 additional historical datasets](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/151), [#152 SportStatsAPI](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/152), [#154 expanded inventory](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/154).


## Validation-only reference: Football-Data.co.uk

The publisher's 2026/27 pages list current files for 11 European nations and 16 additional worldwide leagues, including Argentina, Brazil, China, Japan, Mexico and USA. The main data page reports an update date of 2026-11-16; its fixtures page reports the latest fixture upload as 2026-11-13.

This source is **not** a production/model source. Its free-use policy permits personal or academic research by manual download or at most light automated download twice weekly, and expressly excludes data-training projects and heavy repeated automated retrieval. It may be used only for small manual independent fixture/result checks where source acknowledgements and field lineage are preserved. It must not be used for model training, inference, prediction inputs or bulk database ingestion. No files were downloaded in this audit.

Tracking: [Issue #155](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/155).


## Broad current-feed candidate: open-matchday (rights hold)

The pinned 2026-11-18 repository build (`13a434955de865f66f95a71937205a3a286488c6`) lists 75 competitions across the catalogue and reports 9,489 results plus 8,300 upcoming fixtures. The build summary's latest-result dates put 64/75 competitions within 14 days; 11 are stale. Seven sample CSV pairs (EPL, Brazil, Argentina, Japan, China, A-League, UEFA Champions League) were parsed and matched the build summary. The samples had no duplicate date/home/away keys, missing result scores or missing time fields. Match statistics were present in the EPL sample but absent from the eight sampled stat fields in the other six samples.

This is the broadest current-season candidate discovered so far, but it is not an approved data source. The repository is a non-commercial aggregation of fixturedownload, OpenLigaDB, ESPN, football-data.co.uk, FotMob and Soccerway. Upstream terms remain applicable. Results identify a winning source, but fixture rows lack per-row source metadata and statistics do not have separate field-level lineage. The private build pipeline is unavailable. The README's 9,100+ fixture claim also differs from the build summary's 8,300.

**Decision:** discovery index only / rights hold. Do not ingest, train, infer or use for predictions until each row/field's upstream source and permitted use are established. football-data.co.uk explicitly prohibits data-training projects. See [Issue #157](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/157).


### Historical international match-file integrity update

- Fjelstul World Cup `matches.csv`: 1,248 rows across 30 tournaments (22 men's, 8 women's), 1930-07-13 to 2022-12-18. All 37 columns non-empty; no duplicate match keys; scores, margins and result flags internally consistent when penalty shootouts are handled separately. Independent FIFA reconciliation and upstream rights remain open.
- Mart Jürisoo `results.csv`: 49,520 data rows (49,521 lines including header), 1872-11-30 to 2026-07-19. The final record is Spain–Argentina in the 2026 World Cup. README reports 49,459 through 2024, a 61-row discrepancy. Full programmatic duplicate/score audit remains blocked because the large file could not be downloaded into the research runtime.


## Additional global completed-results source: Football Soccer API

The current documentation advertises a free key with yesterday's completed results across all competitions (50 requests/day, 60/minute), with provider-reported archive coverage of 1,383 competitions in 171 countries. It has stable match IDs and UTC kickoff timestamps. It does not provide future fixtures, today's results or live scores on the free tier. Its terms explicitly permit models, apps, research and storage but prohibit bulk data-feed/database redistribution. Upstream source lineage is not published in the reviewed pages; no account/key has been created. See [Issue #159](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/159).

## Additional recent historical source: Football Charts CC BY 4.0

The static dataset (DOI 10.5281/zenodo.22295583) is reported to contain 77,067 matches across 92 leagues in 42 countries from 2023-02-17 to 2026-07-05, including four women's leagues. It provides FT/HT scores and goal timing, but no xG or lineups. The publisher's site reports 76,991 rows for the Zenodo snapshot, so exact version/hash reconciliation is required. The dataset card reports 5,848 rows without goal minutes and 78 goal-minute/full-time mismatches. It is a historical dataset, not a future fixture feed. See [Issue #160](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/160).


## Additional current-season 2026/27 European Football.TXT candidates — 23 November 2026

A pinned read-only review of `openfootball/europe` at commit `63df627f3c87ce71708f016522ea236cf74332c3` found three additional 2026/27 files beyond the five-file Football.TXT candidate set already tracked by this project. The repository's `LICENSE.md` at the same commit states **CC0 1.0 Universal**.

| Country | Competition | Exact file | Fixture rows | Scored rows | Unscored rows | Rows with local kickoff time | Latest scored date | Status |
|---|---|---|---:|---:|---:|---:|---|---|
| Czech Republic | First League | `czech-republic/2026-27_cz1.txt` | 240 | 71 | 169 | 101/240 | 2026-09-20 | Measured; stale |
| Greece | Super League | `greece/2026-27_gr1.txt` | 182 | 35 | 147 | 103/182 | 2026-09-20 | Measured; stale |
| Switzerland | Super League | `switzerland/2026-27_ch1.txt` | 132 | 54 | 78 | 86/132 | 2026-09-20 | Measured; stale |

The row counts were obtained by applying the accepted Football.TXT line/date/score parsing rules from `src/openfooty/adapters/openfootball_text.py` to the pinned files. At the 2026-11-23 review date, each latest scored date is **64 days old**, failing the configured 14-day freshness gate. The parser does not supply a timezone; all kickoff timezone values remain blank. Local kickoff clock times are also missing on a material share of rows.

These three competitions are **outside the original 20-target denominator**. They extend the broader non-African discovery inventory only; they do not change the existing 15/20 target-candidate count. They belong to the same OpenFootball source family as the existing JSON and Football.TXT repositories and are not independent corroboration. Duplicate-key, conflict, official-roster and independent fixture reconciliation audits have not yet been completed.

**Decision:** current-season file candidates only; keep stale/held. No historical season was imported, no file was added to the active collection configuration, no canonical data or prediction readiness was changed, and no provider API request was made.
