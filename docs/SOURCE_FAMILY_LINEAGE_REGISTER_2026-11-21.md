# Provisional source-family register — 21 November 2026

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

## Evidence URLs

- Cyprus FA: https://www.cfa.com.cy/En/fixtures/68156121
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

## Next lineage gates

1. Identify whether each publisher authors the fixture/status record itself or republishes a feed.
2. Record explicit feed/API/CMS attribution separately from website hosting and CMS vendor details.
3. Compare exact event IDs, timestamps, naming conventions and correction patterns only as supporting clues; similarity alone does not prove shared lineage.
4. Require documented upstream evidence before changing a source family ID or independence status.
5. Keep every unresolved source at `independence_status=unknown`; do not count it as independent.

This register covers publishers used in the temporal-anomaly review only. It is not a completed lineage audit for all 548 sample events.
