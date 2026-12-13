# Provisional source-family register — 21 November 2026 (updated 24 November 2026)

## Purpose and rule

This register records the **publisher identity** of public sources used in the Layer 9 temporal-anomaly review. Publisher identity is not the same as technical upstream lineage.

Every entry below currently has:

- technical upstream lineage: `unknown`
- independence status: `unknown`
- independent-family count contribution: **zero**

For the private verification ledger, use the stable `source_id` shown below and a provisional `source_family_id` of `unresolved:<source_id>`. This is a tracking placeholder, **not** a claim that the publisher is independent. If later evidence shows that two publishers consume the same upstream fixture feed, assign both the same source-family ID and keep independence unknown until the lineage is resolved. The validator now prevents one `source_id` from being split across multiple family IDs.

Do not infer technical independence from:
- different domain names;
- different page designs or CMS platforms;
- official competition authority status alone;
- separate club and league pages that may display the same upstream feed.

A source can be authoritative for a competition decision while its technical data lineage remains unknown.

## Publisher register

| Stable source ID | Publisher / role | Authority evidence | Technical upstream | Independence |
|---|---|---|---|---|
| `cfa-official` | Cyprus Football Association | Official national association fixture listing | Unknown | Unknown |
| `mlssoccer` | Major League Soccer official competition publisher | Official MLS Cup Playoffs match preview and schedule | Unknown | Unknown |
| `lega-b` | Lega Nazionale Professionisti B | Official Serie BKT 2026/27 calendar | Unknown | Unknown |
| `svenskfotboll` | Swedish Football Association | Official Allsvenskan matchday schedule and kickoff times | Unknown | Unknown |
| `kleague` | Korea Professional Football League (K League) | Official K League 1 round 36 matchweek schedule | Unknown | Unknown |
| `npfl` | Nigeria Premier Football League | Official NPFL fixture/event page | Unknown | Unknown |
| `nfsbih` | Football Federation of Bosnia and Herzegovina | Official Wwin League BH fixture listing | Unknown | Unknown |
| `bundesliga-at` | Austrian Football Bundesliga | Official ADMIRAL Bundesliga 2026/27 fixture calendar PDF | Unknown | Unknown |
| `swiss-fa` | Swiss Football Association (SFV/ASF) | Official Swiss match centre and Hoval Promotion League schedule | Unknown | Unknown |
| `afa-argentina` | Asociación del Fútbol Argentino (AFA) | Official women's football matchday schedule | Unknown | Unknown |
| `fss` | Football Association of Serbia (FSS) | Official Mozzart Bet Prva Liga 2026/27 fixtures and results | Unknown | Unknown |
| `isthmian-league` | The Pitching In Isthmian Football League | Official Isthmian League match centre | Website powered by Streamline Content; privacy notice names Pitchero as administration platform, but neither disclosure identifies the fixture-data upstream | Unknown |
| `fa-fulltime` | The Football Association Full-Time platform | Official FA Full-Time match record for Jewson Western Football League | FA-operated Full-Time system; league/club administrators set up fixtures and input results. Fixture data can also be uploaded from external systems, so the exact origin of an individual fixture remains unknown | Unknown |
| `fcbayern-u17` | FC Bayern München AG | Official U17 match schedule and match-centre fixture listing | Unknown | Unknown |
| `fussball-de` | Deutscher Fußball-Bund (DFB) / FUSSBALL.DE | Official DFB youth league match listing; explicitly provisional fixture schedule | DFBnet is the confirmed data source for FUSSBALL.DE amateur-football schedules/results under DFB's official disclosure; see the provenance note below | Unknown |
| `western-league` | Jewson Western Football League | Official Premier Division team and competition pages | Unknown | Unknown |
| `wells-city` | Wells City Football Club | Official club fixture list and contact page | Unknown | Unknown |
| `carshalton-athletic` | Carshalton Athletic FC | Official club preview and contact page | Unknown | Unknown |
| `fff-official` | Fédération Française de Football (FFF) | Official Ligue 3 Betclic J11–J15 programming and fixture schedule | Unknown | Unknown |
| `rochdale-afc` | Rochdale AFC | Official club 2026/27 first-team fixtures and results | Unknown | Unknown |
| `slgr-official` | Super League Greece | Official 2026/27 Super League U19 fixture calendar | Unknown | Unknown |
| `faf` | Federació Andorrana de Futbol (FAF) | Official Lliga Multisegur Assegurances 2026/27 competition-group schedules | Unknown | Unknown |
| `qsl-official` | Qatar Stars League | Official Doha Bank Stars League Week 9 pre-match schedule and match report | Unknown | Unknown |
| `psl` | South African Premier Soccer League | Official Carling Knockout tournament and match-centre listings | Unknown | Unknown |
| `sportpesa-league` | SportPesa League | Official SportPesa League fixture calendar for Kenya Police–APS Bomet and Nairobi United–Tusker | Unknown | Unknown |
| `witney-league` | Hartwell & Witney District League | Identifies itself as the official league website | Unknown | Unknown |
| `eps-chios` | EPS Chios | Official local football association schedule and match detail | Unknown | Unknown |
| `eps-macedonia` | EPS Macedonia | Official local football association team schedule | Unknown | Unknown |
| `eps-dodecanese` | EPS Dodecanese | Official local football association competition results | Unknown | Unknown |
| `eps-rethymnou` | EPS Rethymnou | Official local football association website | Unknown; footer identifies FutureNet Services as site/platform provider, which is not proof of match-data upstream | Unknown |
| `eps-florina` | EPS Florina | Official local football association results and schedule | Unknown | Unknown |
| `fshf-official` | Albanian Football Association (FSHF) | Official association competition reports | Unknown | Unknown |
| `eps-argolida` | EPS Argolida | Official local football association schedule/results pages | Unknown | Unknown |
| `rostera` | Rostera | Third-party fixture/schedule listing | Unknown | Unknown |
| `rethnea` | RethNea | Local sports-news reporting | Unknown | Unknown |
| `anatolh` | Anatolh | Local sports-news reporting | Unknown | Unknown |
| `insport` | INSPORT.GR | Sports-news / fixture-result listing | Unknown | Unknown |
| `sofascore` | Sofascore | Multi-competition score and fixture aggregator | Unknown | Unknown |
| `checklive` | CheckLive | Live-score aggregator | Unknown | Unknown |
| `stadiro` | Stadiro | League results and fixture aggregator | Unknown | Unknown |
| `topikoscore` | TopikoScore | Local-league match database | Unknown | Unknown |
| `ierapetra-football-blog` | Ierapetra Football blog | Non-official local football blog | Unknown | Unknown |
| `bfu-tournaments` | Bulgarian Football Union Tournaments / Vtora Liga (official federation and league schedule publisher) | Official 17th-round referee appointments for Ludogorets II–Marek: https://bfu-tournaments.com/news/siediiski-naznaceniia-mr-bit-vtora-liga-17-krieg · https://vtoraliga.bg/15352-marek-gostuva-v-razgrad-obyaven-e-sadiyskiat-naryad/ | Federation/league schedule publisher; upstream data lineage unknown | Unknown |
| `marek1915` | Marek 1915 (official club site) | Official pre-match news for the Ludogorets II away fixture: https://marek1915.com/ | Club-authored pre-match publication; technical upstream unknown | Unknown |
| `fcbansko` | FC Bansko (official club site) | Official pre-match report for the away fixture at Etropole: https://fcbansko.com/fk-bansko-bez-dvama-osnovni-futbolisti-sreshtu-etropole-v-presledvane-na-7-mi-poreden-mach-bez-zaguba/ | Club-authored pre-match publication; technical upstream unknown | Unknown |
| `360flashgramshit` | 360 Flash Gramshit / Portali Lajm24 (local news publisher) | Report of the revised Veleçiku–Gramshi venue and kickoff: https://360flashgramshit.com/fk-veleciku-kf-gramshi-ndeshja-zhvillohet-ne-gramsh-me-21-nentor-2026-ora-1300-thirrje-per-mbeshtetje-masive-ne-stadiumin-myslym-koci/ | Local news publisher; underlying schedule lineage unknown | Unknown |
| `abc-futbol` | ABC Futbol (Argentine football news publisher) | Central Argentino–Villa Cubas pre-match schedule and result report: https://abcfutbol.com.ar/2026/11/18/lautaro-cazorla-dirige-el-viernes-central-argentino-villa-cubas/ · https://abcfutbol.com.ar/2026/11/21/central-argentino-lo-dio-vuelta-y-le-gano-a-villa-cubas-2-1-en-la-banda/ | Local news publisher; schedule upstream unknown | Unknown |
| `soloascenso` | Solo Ascenso (Argentine football news publisher) | Regional Amateur semifinal schedule: https://www.soloascenso.com.ar/notas/afa/programacion-de-semifinales-y-finales-del-regional-amateur/234558 | Sports news publisher; schedule upstream unknown | Unknown |
| `ffa` | Football Federation of Armenia / Armenian Premier League (official competition publisher) | Official FC Ararat–FC BKMA match centre: https://premierleague.ffa.am/en/games/f96181 | National federation competition publisher; technical upstream unknown | Unknown |
| `fshf` | Federata Shqiptare e Futbollit (official national association) | Official Abissnet Superiore U17 2026/27 schedule: https://fshf.org/app/uploads/2026/09/Kalendari-%E2%80%93-Abissnet-Superiore-U17-%E2%80%93-Sezoni-2026-27.pdf | National association schedule; technical upstream unknown | Unknown |
| `chernomorepfc` | PFC Cherno More (official club site) | Official upcoming fixture list for Spartak Varna–Cherno More: https://chernomorepfc.bg/machove/ | Club-authored fixture list; technical upstream unknown | Unknown |
| `bermudafa` | Bermuda Football Association (official federation) | Official Premier Division fixture list: https://www.bermudafa.com/competitions/premier-division/fixtures | National association schedule; technical upstream unknown | Unknown |
| `royalgazette` | The Royal Gazette (Bermuda news publisher) | Pre-match report for Devonshire Cougars–St George's: https://www.royalgazette.com/football/sport/article/20261120/cougars-seek-response-against-struggling-st-georges/ | News publisher; underlying fixture data lineage unknown | Unknown |
| `orientepetrolero` | Club Oriente Petrolero (official club site) | Official fixture listing for Oriente–Independiente Petrolero: https://www.orientepetrolero.com.bo/ | Club-authored fixture listing; technical upstream unknown | Unknown |
| `diez` | Diez.bo (Bolivian sports news publisher) | Matchday 26 schedule report for Oriente–Independiente: https://diez.bo/oriente-petrolero/el-calendario-que-le-espera-a-oriente-en-la-recta-final-del-torneo_1794315410 | Sports news publisher quoting schedule information; upstream independence unknown | Unknown |
| `kfchoutvenne` | KFC Houtvenne (official club site) | Official fixture schedule for Houtvenne A–Sportkring Roeselare: https://kfchoutvenne.be/ | Club-authored schedule; technical upstream unknown | Unknown |
| `skroeselare` | SK Roeselare (official club site) | Official calendar confirming KFC Houtvenne–SK Roeselare: https://www.skroeselare.be/kalender | Club-authored calendar; technical upstream unknown | Unknown |
| `fkigman` | FK Igman Konjic (official club site) | Official preview for NK Jedinstvo–FK Igman, 21 November 2026: https://fkigman.com/2026/11/20/najava-nk-jedinstvo-fk-igman/ | Club-authored match preview; technical upstream unknown | Unknown |
| `proleague` | Belgian Pro League (official competition publisher) | Official Challenger Pro League match centre and KAS Eupen fixture schedule: https://www.proleague.be/wedstrijden/seizoen-2026-2027-challenger-pro-league-11-kas-eupen-vs-sporting-hasselt-974 · https://www.proleague.be/teams/kas-eupen-21/fixtures-results | Competition publisher; technical upstream feed attribution not disclosed | Unknown |
| `legentusfc` | Legentus FC (official club site) | Official match centre for Baynounah–Legentus, 21 November 2026: https://legentusfc.org/matches/2026-11-21-baynounah-sc-vs-legentus-fc/ | Club-authored match centre; no underlying fixture-feed attribution disclosed | Unknown |
| `club-marconi` | Club Marconi (official club site) | Official Marconi Stallions–Sydney Olympic event page and Group C competition listing: https://www.clubmarconi.com.au/events/australian-championship-marconi-stallions-vs-sydney-olympic/ · https://www.clubmarconi.com.au/events/australian-championship/ | Club-authored event listing; no underlying fixture-feed attribution disclosed | Unknown |
| `australian-championship` | Australian Championship competition publisher | Official Round 6 preview for Marconi Stallions–Sydney Olympic: https://australianchampionship.com.au/news/2026-australian-championship-round-6-preview | Competition publisher; technical upstream feed attribution not disclosed | Unknown |
| `the-fa` | The Football Association (England) | Official County FA directory states that County FAs are across England and lists Oxfordshire FA | National federation directory; fixture-feed upstream unknown | Unknown |
| `epo` | Hellenic Football Federation (EPO) | Official federation decisions reference EPS Chios and EPS Macedonia | National association publisher; fixture-feed upstream unknown | Unknown |

## Evidence URLs
- HKFA 2017/18 annual report (competition-management software connected to FIFA Connect implemented): https://resource.hkfa.com/upload/documents/ar1718.pdf
- AFC Competition Management System brochure (HKFA adoption; Genius Sports partnership; fixture management and publishing capabilities): https://assets.the-afc.com/migration/a/f/AFC%20Competition%20Management%20System%20Brochure.pdf
- HKFA later annual reports reviewed for continuity (2021/22–2024/25): https://resource.hkfa.com/upload/documents/ar2122.pdf · https://resource.hkfa.com/upload/documents/ar2223.pdf · https://resource.hkfa.com/upload/documents/ar2324.pdf · https://resource.hkfa.com/upload/documents/ar2425.pdf
- FSHF official Kategoria e Tretë Group B 2026/27 calendar: https://fshf.org/app/uploads/2026/10/Kategoria-e-Trete-Grupi-B-Sezoni-2026-27.pdf
- FSHF official announcement of the 2026/27 Kategoria e Tretë calendar: https://fshf.org/sq/kategoria-e-trete-2026-2027-hidhet-shorti-i-kampionatit-percaktohet-kalendari-i-ndeshjeve/

- Cyprus FA: https://www.cfa.com.cy/En/fixtures/68156121
- MLS: https://mlssoccer.com/playoffs/2026/news/fc-dallas-vs-portland-timbers-how-to-watch-stream-western-conference-round-one-game-1
- Lega B: https://www.legab.it/seriebkt/calendario/2026-2027/stagione-regolare/empoli
- Swedish FA: https://www.svenskfotboll.se/nyheter/serier/2026/09/allsvenskans-slutomgangar-spikade
- Cyprus FA Omonia Aradippou–Pafos: https://www.cfa.com.cy/Gr/fixtures/68153713
- Hartwell & Witney League: https://www.witneyfootball.co.uk/
- EPS Chios: https://www.epsxiou.gr/results/display_schedule.php?league_id=385
- EPS Macedonia: https://www.epsm.gr/table_team.asp?diorganosi=%CE%93+%CE%95%CE%A1%CE%91%CE%A3%CE%99%CE%A4%CE%95%CE%A7%CE%9D%CE%99%CE%9A%CE%97+-+2%CE%BF%CF%82+%CE%9F%CE%9C%CE%99%CE%9B%CE%9F%CE%A3&team=%CE%9C%CE%91%CE%9A%CE%95%CE%94%CE%9F%CE%9D%CE%99%CE%9A%CE%9F%CE%A3+%CE%9B%CE%97%CE%A4%CE%97%CE%A3+%CE%92
- EPS Dodecanese: https://epsdod.gr/diorganoseis/g-katigoria/?enosi_league_id=499&enosi_main_league_id=3&enosi_period=14&enosi_tab=results
- EPS Rethymnou: https://www.epsr.gr/
- EPS Florina: https://epsflorinas.gr/
- FSHF: https://fshf.org/
- EPS Argolida: https://www.epsarg.gr/
- Rostera: https://rostera.gr/
- RethNea: https://rethnea.gr/i-routina-apokta-endiaferon-sto-topiko/
- Anatolh: https://www.anatolh.com/athlitismos/ta-apotelesmata-stin-3i-agonistiki-toy-kypelloy-tis-epsl/
- INSPORT: https://www.insport.gr/article.asp?code=20853
- Sofascore: https://www.sofascore.com/football/match/agaverosc-femenil-mineros-de-zacatecas-femenil/HXwksMXwk
- CheckLive: https://checklive.com/event-mineros-de-zacatecas-femenil-agaveros-fc-femenil
- Stadiro: https://stadiro.com/leagues/mexico/liga-tdp-femenil/results/
- TopikoScore: https://topikoscore.gr/agonas/309529-as-apollon-volados-asklipiou-pas-rodou
- Ierapetra Football blog: https://ierapetra-football.blogspot.com/p/blog-page_04.html
- Legentus FC official match centre: https://legentusfc.org/matches/2026-11-21-baynounah-sc-vs-legentus-fc/
- Club Marconi official Australian Championship event: https://www.clubmarconi.com.au/events/australian-championship-marconi-stallions-vs-sydney-olympic/
- Club Marconi official Group C competition listing: https://www.clubmarconi.com.au/events/australian-championship/
- Australian Championship official Round 6 preview: https://australianchampionship.com.au/news/2026-australian-championship-round-6-preview
- Belgian Pro League official KAS Eupen–Sporting Hasselt match centre: https://www.proleague.be/wedstrijden/seizoen-2026-2027-challenger-pro-league-11-kas-eupen-vs-sporting-hasselt-974
- Belgian Pro League official KAS Eupen fixture schedule: https://www.proleague.be/teams/kas-eupen-21/fixtures-results
- KFC Houtvenne official fixture schedule: https://kfchoutvenne.be/
- SK Roeselare official calendar: https://www.skroeselare.be/kalender
- Nogometni savez Federacije BiH official WWIN Prva liga schedule: https://www.nsfbih.ba/sluzbena-lica-i-delegiranje/wwin-prva-liga-fbih
- FK Igman official match preview: https://fkigman.com/2026/11/20/najava-nk-jedinstvo-fk-igman/
- Nogometni savez Federacije BiH official Druga liga Centar schedule: https://www.nsfbih.ba/sluzbena-lica-i-delegiranje/druga-liga-fbih-centar
- Nogometni savez Federacije BiH official FK Mladost club profile: https://www.nsfbih.ba/klubovi/druga-liga-fbih-centar/687
- NFSBiH official BH Youth League Under 17 schedule: https://www.nfsbih.ba/en/competitions/football-men/bh-youth-league-under-17/
- PFC Cherno More official match list: https://chernomorepfc.bg/machove/
- Bermuda Football Association official Premier Division fixtures: https://www.bermudafa.com/competitions/premier-division/fixtures
- The Royal Gazette pre-match report: https://www.royalgazette.com/football/sport/article/20261120/cougars-seek-response-against-struggling-st-georges/
- Club Oriente Petrolero official fixture page: https://www.orientepetrolero.com.bo/
- Diez.bo official schedule coverage: https://diez.bo/oriente-petrolero/el-calendario-que-le-espera-a-oriente-en-la-recta-final-del-torneo_1794315410
- Federació Andorrana de Futbol official event listing: https://www.faf.ad/pnfg/NPcd/CAL_VisCalendario?cod_primaria=&fecha_filtrada=2026-11-21+20%3A30%3A00&codgrupo=732800&ver_evento=1&jornada=9&tipo=3&id_evento=732799#partit=ue-santa-coloma--fc-santa-coloma-b
- Federata Shqiptare e Futbollit official Abissnet Superiore U17 calendar: https://fshf.org/app/uploads/2026/09/Kalendari-%E2%80%93-Abissnet-Superiore-U17-%E2%80%93-Sezoni-2026-27.pdf
- Football Federation of Armenia official match centre: https://premierleague.ffa.am/en/games/f96181
- Asociación del Fútbol Argentino official ascenso schedule: https://www.afa.com.ar/es/posts/calendario-y-cuerpos-arbitrales-para-las-proximas-rondas-del-ascenso
- Football Federation of Armenia official First League match page: https://www.ffa.am/en/match-info/f98562
- FSHF official Kategoria e Dytë Group A calendar: https://fshf.org/app/uploads/2026/08/Kalendari-Kategoria-Dyte-Gr-A-26-27.pdf
- Local report on the Veleçiku–Gramshi venue/time revision: https://360flashgramshit.com/fk-veleciku-kf-gramshi-ndeshja-zhvillohet-ne-gramsh-me-21-nentor-2026-ora-1300-thirrje-per-mbeshtetje-masive-ne-stadiumin-myslym-koci/
- FSHF official Kategoria Superiore Femra calendar: https://fshf.org/app/uploads/2026/09/Kalendari-Superiore-i-kampionatit-te-vajzave-Edicioni-2026-2027.pdf
- ABC Futbol Central Argentino pre-match schedule: https://abcfutbol.com.ar/2026/11/18/lautaro-cazorla-dirige-el-viernes-central-argentino-villa-cubas/
- ABC Futbol Central Argentino–Villa Cubas result: https://abcfutbol.com.ar/2026/11/21/central-argentino-lo-dio-vuelta-y-le-gano-a-villa-cubas-2-1-en-la-banda/
- Solo Ascenso Regional Amateur semifinal schedule: https://www.soloascenso.com.ar/notas/afa/programacion-de-semifinales-y-finales-del-regional-amateur/234558


## Public provenance disclosures rechecked — 21 November 2026

These disclosures improve publisher-role documentation but do **not** establish independent technical upstream families for the 548-event sample.

| Publisher | Direct disclosure found | Lineage conclusion | Audit treatment |
|---|---|---|---|
| Stadiro / SportStatsAPI | Stadiro says its pages combine licensed data partners and leagues/federations. Its club-widget documentation credits SportStatsAPI; its terms identify Stadiro as operated by Modulout LLC, and the SportInsight newsroom is also published by Modulout LLC. | Stadiro and SportStatsAPI are same-operator services, not independent confirmations of one another. The underlying licensed partner/feed for any particular fixture remains undisclosed. | If both surfaces are encountered, keep them in one operator family; do not count them as two confirmations. For source-to-source independence against a league/federation, keep the underlying feed unresolved. |
| TopikoScore | Its privacy notice says player, referee and match information is sourced from publicly posted competition-organizer material such as schedules, results and match sheets. Its terms describe the displayed data as unofficial and automatically gathered/updated. | It describes a republication/transcription role, not a separately authored fixture authority. The exact source document and organizer for each fixture still need to be recorded. | For a specific match, cite the named competition organizer's original document as the primary authority and treat TopikoScore as a derivative pointer only. Do not count it as an independent confirmation of that organizer. |
| Sofascore | Its terms say platform results/statistics originate from various independent third-party sources, internal efforts or official applications. Its API FAQ says provider endpoints cannot be disclosed under partner agreements. | Explicitly multi-source, but upstream provider identity and event-to-feed mapping are undisclosed. | Keep technical lineage and independence unknown for each event; no independent-family count contribution. |
| CheckLive | Its public About page describes its own prediction, momentum and market-counting methods, but does not identify the upstream fixture/result feed. | No usable upstream attribution found in the disclosure reviewed. | Keep technical lineage and independence unknown. Do not infer that its score is independently sourced. |


| FSHF Sunday League official weekly reports | The official FSHF publications identify the 2026/27 Sunday League 9×9, Group B, and publish week-by-week schedules/results. No separate technical upstream feed is disclosed for those official reports. | FSHF is the primary competition publisher for the reviewed weekly reports; technical source lineage beyond the federation's own publication system remains unknown. | Treat FSHF-authored weekly reports as primary authority for the rows they actually publish. Do not infer that an absent fixture is nonexistent beyond the reviewed weeks; retain `not_found` with scope notes. Do not count it as technically independent of other sources without an upstream disclosure. |
| EPS Rethymnou live-score widget | The official EPSR homepage labels its live-score panel "Matches of A' EPS Rethymnou from Sofascore" and explicitly says "Fixtures provided by Sofascore". | For the embedded live-score/fixture widget, EPS Rethymnou is a presentation surface for Sofascore data, not an independent fixture feed. This does not establish that EPSR-authored match reports or administrative decisions are sourced from Sofascore. | When the evidence comes from the EPSR embedded widget, assign the Sofascore source family and do not count it as independent of Sofascore. Keep EPSR's own association reports as a distinct publisher role, but do not assume feed independence without event-level evidence. |
| Football Kenya Federation / SportPesa League site | The official footer says the site is "Powered by Ironclad Tech"; Ironclad describes its work as web platforms, mobile apps, cloud/DevOps, software and integrations. | This identifies a website/software contractor, not the upstream provider of fixture records. No fixture-feed or API attribution was found in the reviewed pages. | Keep SportPesa League fixture lineage unknown. Do not merge the league fixture source family with Ironclad Tech based only on the site footer. Sources: https://footballkenya.org/sportpesa-league/fixtures · https://ironcladtech.dev/ |
| K League official match data | The official match-detail page explicitly says supplementary match data is supplied by Bepro11 and is video-derived; it distinguishes that from official records collected in real time at the stadium. | Bepro11 is attributed for supplementary match statistics, not for the K League fixture schedule reviewed in this audit. | Do not reassign K League fixture-schedule evidence to Bepro11 or count Bepro11 as an independent fixture confirmation. Keep schedule lineage unknown. Source: https://kleague.com/match.do?gameId=54&leagueId=1&meetSeq=1&startTabNum=3&year=2026 |
| Nigeria Premier Football League broadcast services | Official NPFL news describes NPFL-Live as powered by Propel Sports and its YouTube channel as powered by Murphy Ben International (MBI). | These are live-stream/broadcast service credits; the reviewed disclosure does not attribute fixture schedule data to either company. | Keep NPFL fixture lineage unknown. Do not merge its fixture source family with Propel Sports or MBI based on broadcast credits. Source: https://npfl.com.ng/2026/09/11/table-toppers-doma-united-enyimba-set-tone-for-weekend-showdown |
| FA Full-Time fixture administration | The FA states that league/club administrators use Full-Time League Administration to set up leagues and fixtures and input results. The platform supports fixture generation, rescheduling and spreadsheet uploads. The FA removed public feed snippets from public pages after unlicensed sites scraped fixtures/results across leagues; snippets remain available to logged-in league/team admins. | Full-Time is the authoritative FA-operated system for the displayed Wells City–Sidmouth Town record, but an external spreadsheet/source may have been used to populate a specific fixture. The system-level workflow is documented; the event-specific upstream remains unknown. | Keep FA Full-Time as a distinct platform publisher, but do not claim independence from the Western League or SportsAPI Pro without event-level source-path evidence. Do not scrape bulk fixtures or reuse feed snippets without permission. Sources: https://www.thefa.com/about-football-association/full-time-faqs · https://grassrootstechnology.thefa.com/support/solutions/articles/48001158072-embedding-league-tables-fixtures-tables-full-time-feeds- · https://fulltime.thefa.com/home/features.html |
| DFBnet / FUSSBALL.DE amateur fixture data | DFB's official privacy page identifies DFB GmbH & Co. KG as DFBnet operator and FUSSBALL.DE operator, with DFBnet data published on FUSSBALL.DE. DFB's terms section 7.3 explicitly says amateur-football schedules, results and related data on FUSSBALL.DE come from the DFBnet database. FUSSBALL.DE separately describes DFBnet as its data basis. | For the sampled Berlin U17 amateur fixture, FUSSBALL.DE's technical upstream is resolved to DFBnet. This is an internal DFB-operated system and the same publisher family, not an independent external feed. It does not reveal whether SportsAPI Pro also sources DFBnet. | Keep DFBnet/FUSSBALL.DE within one DFB family and do not count the presentation site and its database as independent. DFB terms restrict database contents to private use absent permission, reserve commercial use and commercial text/data mining, and prohibit unauthorized scraping. This evidence does not grant reuse rights for ingestion or commercial prediction. Sources: https://www.dfb.de/datenschutz-im-fussball · https://www.dfb.de/nutzungsbedingungen · https://www.fussball.de/newsdetail/dfbnet-in-neuem-erscheinungsbild/-/article-id/172860 |
| Al Wasl Sports Club website | The official club website footer credits AJ Media ("Powered By AJ Media"). | This is a website/platform credit; the reviewed material does not identify AJ Media as the source of Al Wasl's fixture data. | Keep Al Wasl fixture lineage unknown. Do not merge the club schedule family with AJ Media based only on the footer. Source: https://alwaslsc.ae/matches |


### Additional source families in the 68-case public evidence packet

The following publisher families are now present in the public 68-case evidence packet. Their publisher roles are identifiable, but technical upstream lineage and independence remain **unknown** unless explicitly noted. These are publisher-family labels, not a count of independent confirmations.

| Source-family ID | Source IDs | Publisher role and evidence location | Technical lineage / independence |
|---|---|---|---|
| `unresolved:adelaideunited` | `adelaideunited` | Official Adelaide United club postponement notice for Newcastle Jets–Adelaide United: https://adelaideunited.com.au/news/ninja-a-league-women-fixture-updates/ | Club-authored notice; no underlying fixture-feed attribution disclosed; unknown |
| `unresolved:affa-pfl` | `affa`, `pfl` | Azerbaijan Football Association referee appointments and Professional Football League calendar for Şamaxı–Turan Tovuz: https://www.affa.az/index.php/news/misli-premyer-liqas-xii-turun-tyinatlar/81878 · https://pfl.az/t%C9%99qvim | Grouped as one competition-authority family for this audit; technical feed lineage remains unknown |
| `unresolved:alwasl` | `alwasl` | Official Al Wasl club match list for the U17 fixture: https://www.alwaslsc.ae/matches | Club schedule; no underlying fixture-feed attribution disclosed; unknown |
| `unresolved:ancaf-girabola` | `girabola` | Official Liga Unitel Girabola 2026/27 calendar: https://www.ligaunitelgirabola.com/competicao/2026-27?tab=calendario | Competition-organizer publisher; technical upstream unknown |
| `unresolved:ccmariners` | `ccmariners` | Official Central Coast Mariners preview: https://ccmariners.com.au/news/mariners-own-diesel-herrington-makes-socceroos-debut/ | Club-authored preview; no underlying fixture-feed attribution disclosed; unknown |
| `unresolved:csasteaua` | `csasteaua` | Official CSA Steaua ticket/replacement-date notice: https://www.csasteaua.ro/bilete-pentru-partida-steaua-chindia-targoviste/ | Club-authored notice; no underlying fixture-feed attribution disclosed; unknown |
| `unresolved:dfb` | `dfb`, `dfb-nuernberg`, `fussball-de` | Official DFB Datencenter matchweek, Nürnberg team schedule, referee appointments and FUSSBALL.DE Berlin U17 Verbandsliga team schedules: https://datencenter.dfb.de/competitions/3/seasons/current/current_matchweek?datacenter_name=datencenter · https://datencenter.dfb.de/teams/1-fc-nuernberg · https://www.fussball.de/mannschaft/sc-borsigwalde-sc-borsigwalde-berlin/-/saison/2627/team-id/011MI9VJH0000000VTVG0001VTR8C1K7 | For the FUSSBALL.DE amateur-fixture portion, DFBnet is confirmed as the upstream system. This disclosure does not establish the data path for every DFB Datencenter page or SportsAPI Pro's own upstream. |
| `unresolved:fcnantes` | `fcnantes` | Official FC Nantes postponement notice: https://www.fcnantes.com/articles/article2809.php?num=49929 | Club-authored notice relaying LFP decision; upstream schedule source not independently established |
| `unresolved:fmf-official` | `fmf-official` | Mexican Football Federation announcement of Liga TDP Femenil: https://fmf.mx/noticia/se-presento-oficialmente-la-liga-tdp-femenil_2116 | Official federation competition announcement; no match-feed lineage disclosed |
| `unresolved:frf` | `frf` | Romanian Football Federation Liga 2 round preview: https://www.frf.ro/recomandate/avancronica-etapa-14-liga-2-casa-pariurilor-liderul-chindia-merge-in-ghencea-poli-timisoara-deplasare-la-suceava/ | Official federation schedule/round publisher; technical upstream unknown |
| `unresolved:gf38` | `gf38` | Official Grenoble Foot 38 postponement notice: https://gf38.fr/fc-nantes-gf38-la-rencontre-reprogrammee-au-lundi-23-novembre-a-20h45/ | Club-authored notice relaying LFP decision; upstream schedule source not independently established |
| `unresolved:ntr-zacatecas` | `ntr-zacatecas` | NTR Zacatecas local press preview for Mineros–Agaveros: https://embed-rech-01.dialog.cm/ntrmedios/docs/09112026 | Local media publisher; no upstream fixture-feed attribution disclosed; unknown |
| `unresolved:nzs` | `nzs` | Nogometna zveza Slovenije official Koper–Aluminij preview: https://www.nzs.si/podrocja/novinarji/novice/pred-tekmo-koper-aluminij-431042 | Official national association publisher; technical upstream unknown |
| `unresolved:perthglory` | `perthglory` | Official Perth Glory A-League match preview: https://perthglory.com.au/news/alm-match-preview-refreshed-glory-ready-to-replicate-home-success-on-the-road/ | Club-authored preview; no underlying fixture-feed attribution disclosed; unknown |
| `unresolved:punch` | `punch` | PUNCH report of the NPFL Sporting Lagos–Rivers United postponement: https://punchng.com/sporting-rivers-united-clash-postponed-indefinitely/ | Secondary press report citing the NPFL's official social announcement; direct original-post capture unavailable |
| `unresolved:sportnewsafrica` | `sportnewsafrica` | SportNewsAfrica report of the Sporting Lagos–Rivers United reschedule: https://sportnewsafrica.com/en/alerts/npfl-sporting-lagos-v-rivers-united-moved-to-2-december/ | Secondary sports-news publisher; upstream announcement lineage not independently established |
| `unresolved:proleague` | `proleague` | Official Belgian Pro League match centre and KAS Eupen schedule for KAS Eupen–Sporting Hasselt: https://www.proleague.be/wedstrijden/seizoen-2026-2027-challenger-pro-league-11-kas-eupen-vs-sporting-hasselt-974 · https://www.proleague.be/teams/kas-eupen-21/fixtures-results | Official competition publisher; no technical upstream feed attribution disclosed; unknown |
| `unresolved:kfchoutvenne` | `kfchoutvenne` | Official KFC Houtvenne fixture schedule: https://kfchoutvenne.be/ | Club-authored schedule; technical upstream unknown |
| `unresolved:skroeselare` | `skroeselare` | Official SK Roeselare calendar: https://www.skroeselare.be/kalender | Club-authored calendar; technical upstream unknown |
| `unresolved:fkigman` | `fkigman` | Official FK Igman preview for NK Jedinstvo–FK Igman: https://fkigman.com/2026/11/20/najava-nk-jedinstvo-fk-igman/ | Club-authored preview; technical upstream unknown |
| `unresolved:chernomorepfc` | `chernomorepfc` | Official PFC Cherno More fixture list: https://chernomorepfc.bg/machove/ | Club publisher; upstream feed unknown |
| `unresolved:bermudafa` | `bermudafa` | Official Bermuda FA Premier Division fixtures: https://www.bermudafa.com/competitions/premier-division/fixtures | National association; technical upstream unknown |
| `unresolved:royalgazette` | `royalgazette` | Royal Gazette pre-match report for Devonshire Cougars–St George's: https://www.royalgazette.com/football/sport/article/20261120/cougars-seek-response-against-struggling-st-georges/ | News publisher; upstream data lineage unknown |
| `unresolved:orientepetrolero` | `orientepetrolero` | Official Oriente Petrolero fixture listing: https://www.orientepetrolero.com.bo/ | Club publisher; technical upstream unknown |
| `unresolved:diez` | `diez` | Diez.bo matchday 26 report: https://diez.bo/oriente-petrolero/el-calendario-que-le-espera-a-oriente-en-la-recta-final-del-torneo_1794315410 | Sports news publisher; upstream independence unknown |
| `unresolved:ffa` | `ffa` | Official Armenian Premier League match centre for FC Ararat–FC BKMA: https://premierleague.ffa.am/en/games/f96181 | National federation competition publisher; technical upstream unknown |
| `unresolved:360flashgramshit` | `360flashgramshit` | Local report of the Veleçiku–Gramshi rescheduled venue/time: https://360flashgramshit.com/fk-veleciku-kf-gramshi-ndeshja-zhvillohet-ne-gramsh-me-21-nentor-2026-ora-1300-thirrje-per-mbeshtetje-masive-ne-stadiumin-myslym-koci/ | Local news publisher; technical upstream unknown |
| `unresolved:abc-futbol` | `abc-futbol` | Central Argentino–Villa Cubas schedule and result reports: https://abcfutbol.com.ar/2026/11/18/lautaro-cazorla-dirige-el-viernes-central-argentino-villa-cubas/ · https://abcfutbol.com.ar/2026/11/21/central-argentino-lo-dio-vuelta-y-le-gano-a-villa-cubas-2-1-en-la-banda/ | Local sports publisher; technical upstream unknown |
| `unresolved:soloascenso` | `soloascenso` | Regional Amateur semifinal schedule report: https://www.soloascenso.com.ar/notas/afa/programacion-de-semifinales-y-finales-del-regional-amateur/234558 | Sports news publisher; technical upstream unknown |
| `unresolved:bfu-tournaments` | `bfu-tournaments`, `vtoraliga` | Official Bulgarian Football Union and Vtora Liga schedules: https://bfu-tournaments.com/news/siediiski-naznaceniia-mr-bit-vtora-liga-17-krieg · https://vtoraliga.bg/15352-marek-gostuva-v-razgrad-obyaven-e-sadiyskiat-naryad/ | Same federation/league schedule family; technical upstream unknown |
| `unresolved:marek1915` | `marek1915` | Official Marek 1915 club news: https://marek1915.com/ | Club publisher; technical upstream unknown |
| `unresolved:fcbansko` | `fcbansko` | Official FC Bansko pre-match report for the Etropole fixture: https://fcbansko.com/fk-bansko-bez-dvama-osnovni-futbolisti-sreshtu-etropole-v-presledvane-na-7-mi-poreden-mach-bez-zaguba/ | Club publisher; technical upstream unknown |
| `unresolved:uaefa` | `uaefa` | UAE Football Association official club/competition page: https://www.uaefa.ae/en/club/2 | Official federation publisher; no technical feed attribution disclosed; unknown |
| `unresolved:legentusfc` | `legentusfc` | Official Legentus FC match centre for Baynounah–Legentus: https://legentusfc.org/matches/2026-11-21-baynounah-sc-vs-legentus-fc/ | Club-authored match centre; no underlying fixture-feed attribution disclosed; unknown |
| `unresolved:club-marconi` | `club-marconi` | Official Club Marconi event page and Group C listing: https://www.clubmarconi.com.au/events/australian-championship-marconi-stallions-vs-sydney-olympic/ · https://www.clubmarconi.com.au/events/australian-championship/ | Club-authored event listing; no underlying fixture-feed attribution disclosed; unknown |
| `unresolved:australian-championship` | `australian-championship` | Official Australian Championship Round 6 preview: https://australianchampionship.com.au/news/2026-australian-championship-round-6-preview | Competition publisher; no technical upstream feed attribution disclosed; unknown |
| `unresolved:united-fc` | `united-fc` | Official United FC fixture schedule: https://utdfc.ae/en/matches/upcoming | Club-authored schedule; no underlying fixture-feed attribution disclosed; unknown |
| `unresolved:mlssoccer` | `mlssoccer` | Official MLS Cup Playoffs FC Dallas–Portland preview: https://mlssoccer.com/playoffs/2026/news/fc-dallas-vs-portland-timbers-how-to-watch-stream-western-conference-round-one-game-1 | Official competition publisher; technical upstream unknown |
| `unresolved:lega-b` | `lega-b` | Official Serie BKT 2026/27 Empoli calendar: https://www.legab.it/seriebkt/calendario/2026-2027/stagione-regolare/empoli | Official competition organizer; technical upstream unknown |
| `unresolved:svenskfotboll` | `svenskfotboll` | Swedish FA Allsvenskan final-round schedule: https://www.svenskfotboll.se/nyheter/serier/2026/09/allsvenskans-slutomgangar-spikade | Official national association publisher; technical upstream unknown |
| `unresolved:kleague` | `kleague` | Official K League 1 2026 round 36 schedule for Jeonbuk Hyundai Motors–FC Seoul: https://kleague.com/news_view.do?category=league&orderBy=seq&page=1&seq=96834&viewOption=album | Official league publisher; technical upstream unknown |
| `unresolved:npfl` | `npfl` | Official NPFL event page for Bendel Insurance–Doma United, listing 22 Nov 2026 at 16:00: https://npfl.com.ng/event/bendel-insurance-fc-vs-doma-united-fc-2/ | Official league publisher; technical upstream unknown |
| `unresolved:nfsbih` | `nfsbih` | Official Wwin League BH fixture listing for FK Radnik–FK Velež, 21 Nov 2026 at 16:00 local: https://nfsbih.ba/en | Official national federation publisher; technical upstream unknown |
| `unresolved:bundesliga-at` | `bundesliga-at` | Official ADMIRAL Bundesliga Round 13 calendar: Grazer AK 1902–SK Rapid, 21 Nov 2026 at 19:30 CET: https://cdn.bundesliga.at/downloads/2026-09-01/ADMIRAL-Bundesliga_Spielplan_Grunddurchgang_2026-27_bis-Runde-16.pdf | Official competition organizer; technical upstream unknown |
| `unresolved:swiss-fa` | `swiss-fa` | Official Swiss match centre for FC Basel 1893 U-21–FC Paradiso (match 104647), current date 22 Nov 2026 at 15:30 CET; official reschedule history notes old date 21 Nov: https://matchcenter.football.ch/default.aspx?oid=2&lng=1&v=777819 · https://www.football.ch/fr/asf/breitenfussball/beach-soccer/statistiques-et-resultats.aspx/oid-3/s-2027/ln-0/ls-25789/sg-70226/a-mna/ | Official national association publisher; technical upstream unknown |
| `unresolved:afa-argentina` | `afa-argentina` | Official AFA women's football fifth-date schedule listing Gimnasia–Independiente for 21 Nov 2026 at 11:00 Argentina local: https://www.afa.com.ar/441/posts/futbol-femenino-cronograma-para-la-quinta-fecha | Official national association publisher; technical upstream unknown; page published 27 Apr 2026 so kickoff remains uncertain |
| `unresolved:fss` | `fss` | Official FSS First League 2026/27 current fixture list, including GFK Dubočica–OFK Vršac on 22 Nov 2026: https://fss.rs/takmicenje/mozzart-bet-prva-liga-srbije-26-27?script=lat | Official national federation publisher; technical upstream unknown |
| `unresolved:isthmian-league` | `isthmian-league` | Official Isthmian League match centre: Carshalton Athletic–Aveley, Premier Division, 21 Nov 2026 at 15:00: https://www.isthmian.co.uk/match/6a590656ce9ef452b61f3587. Site footer credits Streamline Content; privacy notice says player/member administration uses Pitchero: https://www.isthmian.co.uk/privacy-policy. Neither statement establishes the upstream for the fixture schedule. | Competition organizer/publisher; technical fixture upstream unknown; do not treat the club preview and league site as independent until data lineage is established |
| `unresolved:fa-fulltime` | `fa-fulltime` | Official FA Full-Time fixture record for Wells City–Sidmouth Town, 21 Nov 2026 at 15:00: https://fulltime.thefa.com/displayFixture.html?id=29921650 | FA match-centre platform; technical upstream unknown |
| `unresolved:fcbayern` | `fcbayern-u17` | Official FC Bayern U17 match schedule: FC Bayern U17–FC Ingolstadt 04 U17, 21 Nov 2026; 02:00 GMT-8 display: https://fcbayern.com/de/match-center/matchplan/u17 | Participating club publisher; technical upstream unknown |
| `unresolved:western-league` | `western-league` | Official Jewson Western Football League Premier Division team page for Wells City: https://westernleague.co.uk/teams/premier-division/wells-city | Competition organizer/publisher; technical upstream unknown |
| `unresolved:wells-city` | `wells-city` | Official Wells City first-team fixture list and contact page: https://www.wellscityfc.org.uk/teams/36639/fixtures-results · https://wellscityfc.org.uk/contact | Participating club publisher; technical upstream unknown |
| `unresolved:carshalton-athletic` | `carshalton-athletic` | Official Carshalton Athletic preview (21 Nov 2026, 3pm) and contact/address page: https://www.carshaltonathletic.co.uk/cafc-vs-aveley-preview-4/ · https://www.carshaltonathletic.co.uk/contact-us-2/ | Participating club publisher; technical upstream unknown |
| `unresolved:fff-official` | `fff-official` | Official FFF programming for Ligue 3 Betclic matchday 13: SC Bastia–FC Villefranche Beaujolais, 21 Nov 2026 at 14:45 Paris time: https://fff.fr/article/17461-j11-a-j15-la-programmation.html | Official national federation publisher; technical upstream unknown |
| `unresolved:rochdale-afc` | `rochdale-afc` | Official Rochdale AFC fixture list for Northampton Town–Rochdale, 21 Nov 2026 at 15:00: https://rochdaleafc.co.uk/fixtures-results-2026-2027 | Official club publisher; technical upstream unknown |
| `unresolved:slgr-official` | `slgr-official` | Official Super League Greece U19 schedule: Asteras Aktor–Aris, 21 Nov 2026 at 11:30 Greece time: https://slgr.gr/en/youth/k19 | Official competition organizer; technical upstream unknown |
| `unresolved:faf` | `faf` | Official FC Ordino and Penya Encarnada club views of the FAF competition-group schedule both list FC Ordino–Penya Encarnada, 21 Nov 2026 at 20:00 local: https://www.faf.ad/pnfg/NPcd/NFG_VisCompeticiones_Grupo?&cod_primaria=1000123&codequipo=101987&codgrupo=729972 · https://www.faf.ad/pnfg/NPcd/NFG_VisCompeticiones_Grupo?cod_primaria=1000123&codequipo=1772&codgrupo=729972 | Official national federation publisher; two club views are not separate source families; technical upstream unknown |
| `unresolved:qsl-official` | `qsl-official` | Official QSL Week 9 Al Wakrah–Al Shahania pre-match schedule (6 Nov 2026, 19:30 local) and 0–3 match report: https://qsl.qa/en/news/doha-bank-stars-league-week-9-al-wakrah-vs-al-shahania · https://qsl.qa/en/news/doha-bank-stars-league-week-9-al-wakrah-0-3-al-shahania | Official competition organizer; technical upstream unknown |
| `unresolved:psl` | `psl` | Official PSL Carling Knockout fixture listing for Stellenbosch FC–Orlando Pirates: https://www.psl.co.za/matchcentre?tournament=carling-knockout | Official competition organizer; technical upstream unknown |
| `unresolved:sportpesa-league` | `sportpesa-league` | Official SportPesa League match centre for Kenya Police–APS Bomet and fixture calendar for Nairobi United–Tusker (rescheduled to 2 Dec 2026): https://footballkenya.org/sportpesa-league/match/kenya-police-vs-aps-bomet-21-nov-2026 · https://footballkenya.org/sportpesa-league/fixtures | Official league publisher; technical upstream unknown |
| `unresolved:unterhaching` | `unterhaching` | Official SpVgg Unterhaching postponement notice: https://www.spvggunterhaching.de/profis/auswaertsspiel-in-fuerth-muss-verlegt-werden/ | Club-authored notice; no underlying fixture-feed attribution disclosed; unknown |

| `unresolved:hkfa` | `hkfa` | HKFA 2026/27 competition fixtures, including Tai Po–Kitchee: https://www.hkfa.com/en/competitions/fixtures?competition=2041&page=1&year=2026-2027. Historical evidence: HKFA 2017/18 annual report records implementation of competition-management software connected to FIFA Connect; AFC CMS brochure says HKFA adopted the AFC CMS, developed with Genius Sports, and describes fixture generation and publication. | Historical AFC/Genius CMS relationship evidenced; use on the current 2026/27 page and event-level upstream lineage not verified. Later HKFA annual reports 2021/22–2024/25 reviewed here do not confirm continuity. Independence remains unknown. |
| `unresolved:spfl` | `spfl` | Scottish Professional Football League official upcoming fixtures, including Arbroath–Stenhousemuir: https://spfl.co.uk/ | Official competition organizer; technical upstream unknown |
| `unresolved:sfl` | `sfl` | Swiss Football League official 2026/27 Brack Super League calendar, including FC Sion–Servette: https://sfl.ch/calendar/calendrier-superleague | Official competition organizer; technical upstream unknown |
| `unresolved:cfa-official` | `cfa-official` | Official Cyprus FA fixture pages for AEZ Zakakiou–Kedros Ayia Marina and Omonia Aradippou–Pafos FC: https://www.cfa.com.cy/En/fixtures/68156121 · https://www.cfa.com.cy/Gr/fixtures/68153713 | National association publisher; technical upstream unknown |
| `unresolved:witney-league` | `witney-league` | Official Hartwell & Witney District League fixture record for Chadlington–Stonesfield: https://www.witneyfootball.co.uk/matchlge/1019/20261121-chadlington-stonesfield | League-authored schedule/result; technical upstream unknown |
| `unresolved:eps-chios` | `eps-chios` | Official EPS Chios match detail for AO Pyrgos Pyrgiou–AO Leon Afrodision (game 10427): https://www.epsxiou.gr/results/display_game.php?game_id=10427 | Local association publisher; technical upstream unknown |
| `unresolved:eps-rethymnou` | `eps-rethymnou` | Official EPS Rethymnou homepage used only for association/country identity in the current packet: https://www.epsr.gr/ | Official association publisher; no fixture-data upstream established for this country-only observation. Its embedded live-score widget explicitly credits Sofascore as fixture provider; widget observations must use the Sofascore family, not be counted as EPSR-independent data |
| `unresolved:sofascore` | `sofascore` | Sofascore event page for Mineros de Zacatecas Femenil–Agaveros F.C. Femenil, used for 21-Nov 22:00 UTC kickoff observation: https://www.sofascore.com/es/football/match/agaverosc-femenil-mineros-de-zacatecas-femenil/HXwksMXwk | Multi-source aggregator; upstream feed for this event is undisclosed. Do not infer independence from agreement with another aggregator |
| `unresolved:checklive` | `checklive` | CheckLive event page for Mineros de Zacatecas Femenil–Agaveros F.C. Femenil: https://checklive.com/event-mineros-de-zacatecas-femenil-agaveros-fc-femenil | Aggregator; upstream fixture/result feed not identified in reviewed disclosures. Not verified independent of Sofascore |
| `unresolved:eps-macedonia` | `eps-macedonia`, `epsm-program` | Official EPS Macedonia team-specific schedule and association programme for AMS Nikopoli B–Makedonikos Litis B: https://www.epsm.gr/table_team.asp?diorganosi=%CE%93+%CE%95%CE%A1%CE%91%CE%A3%CE%99%CE%A4%CE%95%CE%A7%CE%9D%CE%99%CE%9A%CE%97+-+2%CE%BF%CF%82+%CE%9F%CE%9C%CE%99%CE%9B%CE%9F%CE%A3&team=%CE%9C%CE%91%CE%9A%CE%95%CE%94%CE%9F%CE%9D%CE%99%CE%9A%CE%9F%CE%A3+%CE%9B%CE%97%CE%A4%CE%97%CE%A3+%CE%92 · https://www.epsm.gr/article.asp?code=14955 | Official local association publisher; the programme records 3–0 `α.α.` (awarded) but does not give actual kickoff; technical upstream unknown |
| `unresolved:the-fa` | `the-fa` | The Football Association's official County FA directory identifies Oxfordshire FA among County FAs across England: https://www.thefa.com/about-football-association/who-we-are/county-fas | National federation directory; technical upstream for the local fixture remains unknown |
| `unresolved:epo` | `epo` | Hellenic Football Federation disciplinary decisions explicitly refer to EPS Chios and EPS Macedonia: https://www.epo.gr/el/arthra/apofaseis-epitropis-efeseon-90 | National federation publisher; technical upstream for the local fixtures remains unknown |
| `unresolved:insport` | `insport`, `insport-macedonia` | Insport Macedonia secondary sports report of the same AMS Nikopoli B–Makedonikos Litis B administrative result: https://www.insport.gr/article.asp?code=20853 | Secondary local sports publisher; possible reliance on the EPS Macedonia programme is not a verified technical feed link; do not count as independent of EPS Macedonia |
| `unresolved:rethnea` | `rethnea-sports` | Rethnea local sports report for AO Arkadi Aggelianon–AO Talos Melidoniou: https://rethnea.gr/i-routina-apokta-endiaferon-sto-topiko/ | Secondary local publisher; report gives 0–3 `α.α.` and no actual kickoff; technical upstream unknown |
| `unresolved:sportingdacovilha` | `sportingdacovilha` | Sporting da Covilhã official preview for the 21-Nov-2026 Liga 3 fixture vs Lusitano GC, listing 16:00 at Estádio Municipal José Santos Pinto: https://sportingdacovilha.com/pt/noticias/proximo-encontro-3/ | Official club publisher; technical fixture-data upstream unknown |
| `unresolved:fpf` | `fpf-official` | Portuguese Football Federation official match record and match report for AD Camacha–CD Cinfães: https://resultados.fpf.pt/Match/GetMatchInformation?matchId=2579500 · https://www.fpf.pt/pt/News/Todas-as-not%C3%ADcias/Not%C3%ADcia/news/58852 | Official national federation publisher; technical upstream of SportsAPI Pro unknown |
| `unresolved:fferj` | `fferj-official` | Federação de Futebol do Estado do Rio de Janeiro official match centre and match report for Botafogo vs Vasco, 21-Nov-2026 at 15:00 BRT: https://www.fferj.com.br/partidas/6537 · https://www.fferj.com.br/noticias/meninos-da-colina-saem-na-frente-na-decisao-do-carioca-sub-20 | Official state federation publisher; technical upstream of SportsAPI Pro unknown |
| `unresolved:afsetubal` | `afsetubal-official` | Associação de Futebol de Setúbal season schedule and 12-Nov-2026 withdrawal notice for Paio Pires FC in Campeonato Elite Sub-16: https://afsetubal.fpf.pt/DesktopModules/AssociationsDocuments/DownloadFiles.ashx?IdDoc=190751 · https://afsetubal.fpf.pt/DesktopModules/InstitutionalDocuments/DownloadFiles.ashx?IdDoc=195061 | Official district association publisher; technical upstream of SportsAPI Pro unknown |
| `unresolved:afalgarve` | `afalgarve-official` | Associação de Futebol do Algarve official 18-Nov updated match list, referee appointments and 3-Nov original programme for fixture 100.02.005.0 Lusitano FC–GD Lagoa: https://afalgarve.pt/wp-content/uploads/2026/10/Jogos-20-26-nov-3.pdf · https://afalgarve.pt/wp-content/uploads/2026/11/nom-19.pdf · https://afalgarve.pt/wp-content/uploads/2026/11/CO-47.pdf | Official district association publisher; technical upstream of SportsAPI Pro unknown |
| `unresolved:afbraga` | `afbraga` | Associação de Futebol de Braga, Nota Informativa Nº 11, updated 20-Nov-2026 18:00, listing fixture 111.01.085.0 Santiago Mascotelos FC–FC Marinhas at 15:00 on 21-Nov: https://afbraga.fpf.pt/DesktopModules/InstitutionalDocuments/DownloadFiles.ashx?IdDoc=195482 | Official district association publisher; technical upstream of SportsAPI Pro unknown |
| `unresolved:fshf-official` | `fshf`, `fshf-official`, `fshf-match-search` | Official FSHF competition reports for Sunday League Group B and Abissnet Superiore schedules: https://fshf.org/sq/fshf-sunday-league-9x9-mbyllet-java-e-pare-skuadrat-nisin-sezonin-e-ri-me-emocione-dhe-rivalitet/ · https://fshf.org/sq/fshf-sunday-league-9x9-mbyllet-java-e-trete-emocione-dhe-rivalitet-ne-te-dy-grupet/ · https://fshf.org/sq/rikthehet-abissnet-superiore-java-e-12-te-nis-te-premten-dhe-mbyllet-te-diele/ | Official national federation publisher; Group B reports do not expose the full dated future fixture list; technical upstream unknown |


**Register coverage check (74-case public packet):** all 82 distinct `source_family_id` values in `data/public_evidence/fixture_anomaly_observations_2026-11-21.json` are represented in this register (82/82; no missing or extra IDs). This is a documentation-completeness check only; it does not establish technical independence. All 82 remain `unknown` for independence. The FPF source was added for a fully corroborated fixture record; its upstream independence remains unknown and it receives no independent-source credit.

Publisher aliases in the packet are deliberately grouped to avoid double-counting the same publisher: `fshf` → `unresolved:fshf-official`; `epsm-program` → `unresolved:eps-macedonia`; `insport-macedonia` → `unresolved:insport`; and `rethnea-sports` → `unresolved:rethnea`. The DFB and AFFA/PFL groupings are also explicit in the table above.

### Evidence URLs

- Stadiro data origin statement: https://stadiro.com/competitions/
- Stadiro club widgets credit SportStatsAPI: https://stadiro.com/for-clubs/
- Stadiro operator and terms: https://stadiro.com/legal/terms/
- SportInsight / SportStatsAPI common publisher: https://stadiro.com/about/sportinsight/
- TopikoScore source statement: https://topikoscore.gr/aporrito
- TopikoScore disclaimer and automated collection: https://topikoscore.gr/oroi-xrisis
- Sofascore third-party/internal/official-app source statement: https://www.sofascore.com/el/terms-and-conditions
- Sofascore refusal to disclose provider endpoints: https://sofascore.helpscoutdocs.com/article/129-sports-data-api-availability
- CheckLive public methodology page (no upstream fixture provider named): https://checklive.com/about
- EPS Rethymnou official homepage; its live-score widget explicitly credits Sofascore as fixture provider: https://www.epsr.gr/

**No source in this recheck is upgraded to `verified_independent`.** These are publisher-disclosure findings, not proof of feed lineage for individual fixture rows. The remaining source register entries stay at `unknown` until an explicit provider contract, feed credit, API attribution, or source-side statement ties the exact data to an upstream publisher.

## SportsAPI Pro upstream disclosure — public terms review (21 November 2026)

SportsAPI Pro's public Terms of Service (last updated 1 September 2026) describe the service as an **aggregated sports-data service**. The provider says its data is compiled and normalized from public sources, its own processing, and licensed third-party providers. The terms do not name those providers, disclose per-competition or per-fixture upstream mappings, or expose source IDs that can be joined to this audit's 548-event frame.

Inspection of 30 saved raw response files in the retained qualification artifact found no event-level upstream source/provider identifier: the 30 `source` occurrences under `timezone` were all `auto`, and the one root-level `source` value was `live` (a request setting, not provenance); no `provider`-named keys were present. The same terms state that customers may use the API data for analytics, research and commercial products; that separate third-party licenses are not required for intended API use; and that raw responses may be retained internally for auditability but must not be published or shared in bulk. They also say customers should not identify upstream providers in product, marketing or documentation unless explicitly agreed in writing.

**Lineage conclusion:** the provider's aggregation model is disclosed, but the exact upstream feed for each fixture is not. This prevents technical independence testing against the 55 public publisher families. The provider's contractual statement about customer use rights is not a per-source upstream disclosure and does not prove that any particular official publisher is or is not the underlying feed.

**Technical resolution path:** the switch-gated workflow `.github/workflows/sportsapipro-match-detail-probe.yml` now probes the documented `GET /v2/football/match/{matchId}` detail endpoint for up to 40 previously unprobed sample fixtures per day. It records event-level provenance fields if present and tests whether `customId`, `detailId` or other identifiers can be cross-walked to known source records. These are candidate identifiers, not proof of upstream lineage. A provider-side event/source-family mapping may be recorded if available, but no separate legal-review milestone is a project blocker. The scheduled source budget is 30+40+30=100 requests/day, all under the global/provider switches and `qualification` allowlist. Until technical lineage is established, keep all 76 source families at `independence_status=unknown`, keep the evidence private, and do not claim independent corroboration.

Sources: https://sportsapipro.com/terms

## Next lineage gates

1. Identify whether each publisher authors the fixture/status record itself or republishes a feed.
2. Record explicit feed/API/CMS attribution separately from website hosting and CMS vendor details.
3. Compare exact event IDs, timestamps, naming conventions and correction patterns only as supporting clues; similarity alone does not prove shared lineage.
4. Require documented upstream evidence before changing a source family ID or independence status.
5. Keep every unresolved source at `independence_status=unknown`; do not count it as independent.

This register covers publishers used in the temporal-anomaly review only. It is not a completed lineage audit for all 548 sample events.


## Superseding update — 22 November 2026

The earlier "SportsAPI Pro upstream disclosure" technical resolution path that described scheduled match-detail probes is **withdrawn**. The user has explicitly instructed that OpenFooty must not contact SportsAPI Pro again without specific explicit permission.

- `config/source_controls.json` now holds SportsAPI Pro OFF with no allowed operations.
- Scheduled SportsAPI Pro freshness and match-detail workflows have been removed; only manual, switch-gated workflows remain.
- Do not make API calls, disclosure requests, follow-ups or other external requests to SportsAPI Pro.
- Previously retained qualification artifacts may be reused for offline analysis only.
- This hold does not change the lineage result: all 76 publisher families in the 68-case packet remain `unknown` for technical independence, with zero verified independent families.

## Event-specific upstream attribution — Nantes–Grenoble rescheduling

The FC Nantes and Grenoble Foot 38 notices both attribute the rescheduling decision to the LFP, and the LFP's own notice confirms the change. The kickoff/status evidence from those notices is therefore grouped under the documented shared upstream family `lfp-official` for those fields only. This is not an independent-family qualification. See [the field-level lineage note](LAYER9_FIELD_LEVEL_UPSTREAM_LINEAGE_2026-11-22.md).

The source-family register remains provisional. The eight other source-family pairs surfaced by the indexed cross-check engine remain unresolved and receive no independence credit until event-specific upstream evidence is found.
