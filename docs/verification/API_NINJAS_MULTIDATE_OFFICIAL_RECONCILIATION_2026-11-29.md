# API Ninjas three-date trial — official schedule reconciliation

**Evidence date:** 29 November 2026  
**Trial:** [GitHub Actions run #46254178945](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46254178945)  
**Raw artifact:** [api-ninjas-multidate-trial-46254178945](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46254178945/artifacts/15307805002)  
**Follow-up:** [Issue #952](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/952)  
**Diagnostic change:** [PR #953](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/953), merged as `d3a1b0778449d29092625b86d13df5d36a2bc3cd`.

## Executive result

The bounded trial queried 21 competition codes over provider-local dates 30 November, 1 December and 2 December 2026. It made 63 requests, all HTTP 200, and returned 34 unique provider fixture IDs across eight non-empty competitions: 30 `scheduled` and four `canceled`.

Independent official schedule checks support all 34 team pairings. They reveal two material qualification defects:

1. **Beşiktaş–Galatasaray is one day late in API Ninjas.** TFF lists the match on 29 November 2026 at 21:00 Türkiye time; API Ninjas returns 30 November 2026 at 18:00Z (21:00 local). The UTC kickoff is 24 hours later than the official record. This fixture must not count in the 30 November–2 December target window.
2. **FC Dallas–Portland Timbers has stale lifecycle status.** MLS confirms Dallas won Game 2 and swept the series, so the conditional 2 December Game 3 was no longer required. API Ninjas still reports that fixture as `scheduled`.

The four `original_date` differences are not errors in the current kickoff date: LaLiga's official records show those fixtures were rescheduled/advanced. The current report's `date_mismatches=0` only compares the provider's `date` field to the query date; it does not compare the kickoff instant with independent official schedules.

After excluding the one off-window Turkish fixture and the one unnecessary MLS conditional Game 3, **28 fixtures remain genuinely scheduled within the requested dates** in this sample. This is not a representative sample of API Ninjas' overall coverage.

<badge>QUARANTINE ONLY — NOT PROMOTED</badge>

No canonical ingestion, production provider-priority change, prediction use, training, ledger write or model setting change is authorized by this report.

## Trial totals

| Measure | Result |
|---|---:|
| Competition codes queried | 21 |
| Provider-local dates queried | 30 Nov, 1 Dec, 2 Dec 2026 |
| Requests | 63 / 63 HTTP 200 |
| Unique provider fixture IDs | 34 |
| Returned statuses | 30 scheduled; 4 canceled |
| Duplicate provider fixture IDs across queries | 0 |
| Missing provider fixture IDs | 0 |
| Missing home/away team IDs | 0 |
| Missing/non-UTC kickoff strings | 0 |
| Formal provider-date/query-date mismatches | 0 |
| Independently confirmed pairings | 34 / 34 |
| Independent date/kickoff conflicts | 1 (Beşiktaş–Galatasaray) |
| Stale conditional lifecycle records | 1 (FC Dallas–Portland) |

The 0 formal provider-date mismatches are not proof of date correctness. The code compares `row.date` with the requested date; it does not compare the UTC kickoff with the official event record. PR #953 adds explicit `original_date` and fixture-ID date-token diagnostics while retaining the existing mismatch calculation unchanged.

## Record-level reconciliation

Kickoff values below are the API Ninjas raw UTC `start_time` values. Official sources may publish local time; conversions are applied only where the source timezone is explicit.

| # | Competition | Provider fixture ID | Pairing | API kickoff (UTC) | API status | Independent official result |
|---:|---|---|---|---|---|---|
| 1 | Premier League | `epl-20261201-ips-cov` | Coventry City – Ipswich Town | 2026-12-01 20:00 | scheduled | Confirmed; PL official 1 Dec 20:00 GMT [PL] |
| 2 | Premier League | `epl-20261202-cry-che` | Chelsea – Crystal Palace | 2026-12-02 19:30 | scheduled | Confirmed; PL official 2 Dec 19:30 GMT [PL] |
| 3 | Premier League | `epl-20261202-lee-mnc` | Manchester City – Leeds United | 2026-12-02 19:30 | scheduled | Confirmed; PL official 2 Dec 19:30 GMT [PL] |
| 4 | Premier League | `epl-20261202-nfo-hul` | Hull City – Nottingham Forest | 2026-12-02 19:30 | scheduled | Confirmed; PL official 2 Dec 19:30 GMT [PL] |
| 5 | Premier League | `epl-20261202-sun-liv` | Liverpool – Sunderland | 2026-12-02 19:30 | scheduled | Confirmed; PL official 2 Dec 19:30 GMT [PL] |
| 6 | Premier League | `epl-20261202-ars-bre` | Brentford – Arsenal | 2026-12-02 20:15 | scheduled | Confirmed; PL official 2 Dec 20:15 GMT [PL] |
| 7 | Premier League | `epl-20261202-bha-bou` | AFC Bournemouth – Brighton & Hove Albion | 2026-12-02 20:15 | scheduled | Confirmed; PL official 2 Dec 20:15 GMT [PL] |
| 8 | Premier League | `epl-20261202-eve-avl` | Aston Villa – Everton | 2026-12-02 20:15 | scheduled | Confirmed; PL official 2 Dec 20:15 GMT [PL] |
| 9 | Premier League | `epl-20261202-man-new` | Newcastle United – Manchester United | 2026-12-02 20:15 | scheduled | Confirmed; PL official 2 Dec 20:15 GMT [PL] |
| 10 | LaLiga | `laliga-20261129-get-esp` | Espanyol – Getafe | 2026-11-30 20:00 | scheduled | Confirmed; LaLiga official 30 Nov 20:00 (English page); `original_date=29 Nov` is prior date [LL1] |
| 11 | LaLiga | `laliga-20270207-rma-rso` | Real Sociedad – Real Madrid | 2026-12-02 18:00 | scheduled | Confirmed; LaLiga official 2 Dec, Matchday 23; `original_date=7 Feb 2027` and ID token are the advanced round's original date [LL2] |
| 12 | LaLiga | `laliga-20270207-atm-bar` | Barcelona – Atlético de Madrid | 2026-12-02 20:30 | scheduled | Confirmed; LaLiga official 2 Dec, Matchday 23; `original_date=7 Feb 2027` and ID token are the advanced round's original date [LL3] |
| 13 | LaLiga Hypermotion | `laliga2-20261129-cel-ovi` | Real Oviedo – Celta Fortuna | 2026-11-30 19:30 | scheduled | Confirmed; LaLiga official 30 Nov 19:30 (English page); `original_date=29 Nov` is prior date [LL4] |
| 14 | Serie A | `seriea-20261130-ata-lec` | Lecce – Atalanta | 2026-11-30 17:30 | scheduled | Confirmed; Lega Serie A official 30 Nov 18:30 Italy time [SA] |
| 15 | Serie A | `seriea-20261130-mil-cag` | Cagliari – AC Milan | 2026-11-30 19:45 | scheduled | Confirmed; Lega Serie A official 30 Nov 20:45 Italy time [SA] |
| 16 | Serie B | `serieb-20261130-ave-cat` | Catanzaro – US Avellino | 2026-11-30 19:30 | scheduled | Confirmed; Lega B official 30 Nov 20:30 Italy time [SB] |
| 17 | Primeira Liga | `primeiraliga-20261130-fcf-slb` | Benfica – FC Famalicão | 2026-11-30 20:15 | scheduled | Confirmed; Benfica official calendar, 30 Nov 20:15 Portugal time [PT1] |
| 18 | Primeira Liga | `primeiraliga-20261130-scb-cpac` | Casa Pia – Braga | 2026-11-30 20:15 | scheduled | Confirmed; Liga Portugal official Matchday 12 media kit, 30 Nov 20:15 [PT2] |
| 19 | Süper Lig | `superlig-20261130-trab-goz` | Göztepe – Trabzonspor | 2026-11-30 16:00 | scheduled | Confirmed; TFF official 30 Nov 19:00 Türkiye time [TR1] |
| 20 | Süper Lig | `superlig-20261130-gal-bes` | Beşiktaş – Galatasaray | 2026-11-30 18:00 | scheduled | **Date/kickoff conflict.** TFF official match page says 29 Nov 21:00 Türkiye time (29 Nov 18:00Z), 24 hours earlier [TR2] |
| 21 | MLS playoffs | `mls-20261202-phi-ne` | New England Revolution – Philadelphia Union | 2026-12-03 00:00 | scheduled | Conditional Game 3 confirmed and actually required after Game 2 split [MLS-S, MLS-N] |
| 22 | MLS playoffs | `mls-20261202-clb-mia` | Inter Miami CF – Columbus Crew | 2026-12-03 00:30 | canceled | Conditional Game 3 not required; Columbus swept series [MLS-S, MLS-MI] |
| 23 | MLS playoffs | `mls-20261202-cin-nsh` | Nashville SC – FC Cincinnati | 2026-12-03 01:00 | canceled | Conditional Game 3 not required; Cincinnati swept series [MLS-S, MLS-NS] |
| 24 | MLS playoffs | `mls-20261202-clt-chi` | Chicago Fire FC – Charlotte FC | 2026-12-03 01:00 | canceled | Conditional Game 3 not required; Charlotte swept series [MLS-S, MLS-CF] |
| 25 | MLS playoffs | `mls-20261202-lafc-stl` | St. Louis CITY SC – LAFC | 2026-12-03 01:00 | scheduled | Conditional Game 3 confirmed and actually required after Game 2 split [MLS-S, MLS-STL] |
| 26 | MLS playoffs | `mls-20261202-por-dal` | FC Dallas – Portland Timbers | 2026-12-03 01:00 | scheduled | **Stale lifecycle status.** Dallas swept Portland in Game 2; Game 3 was not required [MLS-S, MLS-DAL] |
| 27 | MLS playoffs | `mls-20261202-rsl-van` | Vancouver Whitecaps – Real Salt Lake | 2026-12-03 02:00 | canceled | Conditional Game 3 not required; Vancouver swept series [MLS-S, MLS-VAN] |
| 28 | MLS playoffs | `mls-20261202-hou-sj` | San Jose Earthquakes – Houston Dynamo FC | 2026-12-03 03:00 | scheduled | Conditional Game 3 confirmed and actually required after Game 2 split [MLS-S, MLS-SJ] |
| 29 | Scottish Premiership | `scottishpremiership-20261202-abe-hom` | Heart of Midlothian – Aberdeen | 2026-12-02 19:45 | scheduled | Confirmed; official Aberdeen fixtures [SP1] |
| 30 | Scottish Premiership | `scottishpremiership-20261202-cel-dun` | Dundee – Celtic | 2026-12-02 19:45 | scheduled | Confirmed; SPFL official league fixtures [SP2] |
| 31 | Scottish Premiership | `scottishpremiership-20261202-dun-ran` | Rangers – Dundee United | 2026-12-02 19:45 | scheduled | Confirmed; official Rangers fixtures [SP3] |
| 32 | Scottish Premiership | `scottishpremiership-20261202-hibs-kil` | Kilmarnock – Hibernian | 2026-12-02 19:45 | scheduled | Confirmed; official Hibernian fixtures [SP4] |
| 33 | Scottish Premiership | `scottishpremiership-20261202-mot-falk` | Falkirk – Motherwell | 2026-12-02 19:45 | scheduled | Confirmed; official Falkirk fixtures [SP5] |
| 34 | Scottish Premiership | `scottishpremiership-20261202-stm-stj` | St Johnstone – St Mirren | 2026-12-02 19:45 | scheduled | Confirmed; official St Johnstone club notice and match centre [SP6] |

## Official evidence register

- **[PL] Premier League:** [December fixture amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-premier-league-matches-in-december).
- **[LL1] Espanyol–Getafe:** [LaLiga official match page](https://www.laliga.com/en-GB/match/temporada-2026-2027-laliga-ea-sports-rcd-espanyol-de-barcelona-getafe-cf-14).
- **[LL2] Real Sociedad–Real Madrid:** [LaLiga official match page](https://www.laliga.com/en-GB/match/temporada-2026-2027-laliga-ea-sports-real-sociedad-real-madrid-23).
- **[LL3] Barcelona–Atlético:** [LaLiga official match page](https://www.laliga.com/en-GB/match/temporada-2026-2027-laliga-ea-sports-fc-barcelona-atletico-de-madrid-23).
- **[LL4] Real Oviedo–Celta Fortuna:** [LaLiga official match page](https://www.laliga.com/en-GB/match/temporada-2026-2027-laliga-hypermotion-real-oviedo-rc-celta-fortuna-16).
- **[SA] Serie A:** [Lega Serie A referee appointments for Matchday 13](https://en.legaseriea.it/serie-a/news/the-referees-for-the-13th-round-x6016).
- **[SB] Serie B:** [Lega B official 2026/27 calendar](https://www.legab.it/seriebkt/calendario/2026-2027/stagione-regolare/avellino).
- **[PT1] Benfica–Famalicão:** [SL Benfica official calendar](https://www.slbenfica.pt/en-us/futebol/calendario).
- **[PT2] Casa Pia–Braga:** [Liga Portugal official Matchday 12 media kit](https://ligaportugal.pt/backoffice/assets/Casa_Pia_AC_SC_Braga_Jornada_12_dc969f8e70.pdf).
- **[TR1] Göztepe–Trabzonspor:** [TFF official match detail](https://tff.org/Default.aspx?macId=317896&pageId=29).
- **[TR2] Beşiktaş–Galatasaray:** [TFF official match detail](https://tff.org/Default.aspx?macId=317899&pageId=29).
- **[MLS-S] All conditional MLS Game 3 fixtures:** [MLS official Round One schedule](https://www.mlssoccer.com/news/mls-announces-schedule-for-audi-2026-mls-cup-playoffs-round-one-best-of-3-series).
- **[MLS-N] New England–Philadelphia:** [MLS official Game 2 result and Game 3 confirmation](https://mlssoccer.com/playoffs/2026/news/philadelphia-union-respond-with-game-2-win-vs-new-england-revolution).
- **[MLS-MI] Inter Miami–Columbus:** [MLS official series sweep report](https://mlssoccer.com/playoffs/2026/news/columbus-crew-oust-leo-messi-inter-miami-in-playoff-shocker).
- **[MLS-NS] Nashville–Cincinnati:** [MLS official series sweep report](https://mlssoccer.com/playoffs/2026/news/fc-cincinnati-complete-stunning-sweep-of-shield-winners-nashville-sc).
- **[MLS-CF] Chicago–Charlotte:** [MLS official series sweep report](https://mlssoccer.com/playoffs/2026/news/charlotte-fc-top-chicago-fire-for-series-sweep).
- **[MLS-STL] St. Louis–LAFC:** [MLS official Game 2 result](https://mlssoccer.com/playoffs/2026/news/son-heung-min-denis-bouanga-lead-lafc-to-decisive-game-2-win-vs-st-louis).
- **[MLS-DAL] Dallas–Portland:** [MLS official series sweep report](https://www.mlssoccer.com/playoffs/2026/news/fc-dallas-down-portland-timbers-in-pks-to-complete-round-one-sweep).
- **[MLS-VAN] Vancouver–Real Salt Lake:** [MLS official series sweep report](https://mlssoccer.com/playoffs/2026/news/vancouver-whitecaps-complete-round-one-sweep-of-real-salt-lake).
- **[MLS-SJ] San Jose–Houston:** [MLS official Game 2 result](https://mlssoccer.com/playoffs/2026/news/houston-dynamo-hope-game-2-heroics-can-propel-us-further).
- **[SP1] Hearts–Aberdeen:** [SPFL official Aberdeen fixtures](https://spfl.co.uk/clubs/aberdeen/fixtures).
- **[SP2] Dundee–Celtic:** [SPFL official Premiership fixtures](https://spfl.co.uk/league/premiership/fixtures).
- **[SP3] Rangers–Dundee United:** [SPFL official Rangers fixtures](https://spfl.co.uk/clubs/rangers/fixtures).
- **[SP4] Kilmarnock–Hibernian:** [SPFL official Hibernian fixtures](https://spfl.co.uk/clubs/hibernian/fixtures).
- **[SP5] Falkirk–Motherwell:** [SPFL official Falkirk fixtures](https://spfl.co.uk/clubs/falkirk/fixtures).
- **[SP6] St Johnstone–St Mirren:** [St Johnstone official match notice and match centre](https://perthstjohnstonefc.co.uk/news/article/st-mirren-h-hospitality-deal).

## Lifecycle interpretation

The eight MLS entries are conditional best-of-three Game 3s, not ordinary league fixtures. MLS published all eight as “if necessary” on 2 December. Game 2 outcomes show that four series were swept and four went to a deciding third game; API Ninjas correctly marks four conditional fixtures canceled but leaves FC Dallas–Portland scheduled despite Dallas completing a sweep. This is a concrete lifecycle freshness defect.

The API `updated_at` value for FC Dallas–Portland was 17 November 2026, before Game 2 on 28 November. Several other scheduled MLS Game 3 records also retain 17 November timestamps; their statuses happened to remain correct because those series were tied after Game 2. The timestamps therefore need to be assessed alongside the event's actual lifecycle, not treated as proof of current status.

## Qualification decision

**Technical collection: passed. Full provider qualification: not passed. Production promotion: not authorized.**

Remaining acceptance gates include:
1. Reconcile and resolve the TFF Beşiktaş–Galatasaray one-day kickoff conflict with the provider.
2. Test lifecycle changes through repeated snapshots of the same ordinary fixtures, not only conditional playoff fixtures.
3. Qualify at least 30 completed results against official scores.
4. Complete identity crosswalk approval for all relevant competition/team IDs.
5. Establish provider coverage, pagination, freshness and date semantics across a broader window and more dates.
6. Preserve raw values, provider IDs, response hashes and corrections as overlays; do not silently rewrite source observations.

No canonical data, source priority, model features, predictions, training, ledger records or model weights were changed by this reconciliation.
