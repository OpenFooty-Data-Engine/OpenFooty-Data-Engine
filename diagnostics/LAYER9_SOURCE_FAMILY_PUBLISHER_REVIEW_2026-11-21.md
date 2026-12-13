# Layer 9 source-family publisher review — 21 November 2026

## Scope and conclusion

This is a first-pass publisher-identity review of the 50 source families represented in the matched public evidence packet from the offline Layer 9 audit.

- Matched fixture cases: **42**
- Evidence observations: **309**
- Distinct source families: **50**
- Verified independent source families: **0 of 50**
- Publisher identity classification does not establish upstream-data independence.

The source-family IDs remain `unresolved:<family>`. The classifications below are research findings only; none is an accepted independence determination or a production source qualification.

## First-pass publisher identity findings

| Source family | Observations | Domains / source IDs | Publisher identity finding | Status |
|---|---:|---|---|---|
| `fshf-official` | 24 | `fshf.org` | Federata Shqiptare e Futbollit (Albanian Football Association), national governing federation. Its statute identifies it as a legal association and the competent body for organising football in Albania. | Publisher verified; upstream independence unknown |
| `nfsbih` | 18 | `nfsbih.ba`, `www.nfsbih.ba`, `www.nsfbih.ba` | Nogometni/Fudbalski savez Bosne i Hercegovine (Bosnia and Herzegovina Football Federation), national governing association. FIFA lists the official website; the federation statute describes its legal status. | Publisher verified; upstream independence unknown |
| `sportpesa-league` | 18 | `footballkenya.org` | Football Kenya Federation (FKF) operates the SportPesa League. The FKF site identifies the federation as governing body and says it has organised the league since 1963. | Publisher/operator verified; upstream independence unknown |
| `australian-championship` | 12 | `australianchampionship.com.au`, `www.monash.vic.gov.au` | Football Australia announced and developed the Australian Championship as the national second tier. The Monash Council domain appearing in the same family is a different publisher and must not be assumed to be the competition operator. | Competition operator verified; family-domain split review required |
| `cfa-official` | 12 | `www.cfa.com.cy` | Cyprus Football Association, national governing association. FIFA identifies `cfa.com.cy` as its official website. | Publisher verified; upstream independence unknown |
| `ffa` | 12 | `www.ffa.am`, `premierleague.ffa.am` | Football Federation of Armenia, national governing association. FIFA identifies `ffa.am` as its official website. | Publisher verified; upstream independence unknown |
| `bfu-tournaments` | 9 | `bfu-tournaments.com`, `vtoraliga.bg` | Bulgarian Football Union (BFU) is a verified national federation, but the relationship between `bfu-tournaments.com` and BFU was not established. VtoraLiga.bg describes itself as a live-score/statistics platform and says its results/statistics are provided by third parties; its terms do not establish BFU ownership. | Split/unresolved; do not attribute both domains to BFU |
| `eps-macedonia` | 8 | `epsm.gr`, `www.epsm.gr` | Ένωση Ποδοσφαιρικών Σωματείων Μακεδονίας (Macedonia Football Clubs Association), a regional football-clubs association, not the national Hellenic Football Federation. | Publisher identity verified; upstream independence unknown |
| `abc-futbol` | 7 | `abcfutbol.com.ar` | ABC FUTBOL describes itself as a digital newspaper specialising in sport. It is a media publisher, not a national football association. | Publisher identity verified; upstream independence unknown |
| `affa-pfl` | 7 | `www.affa.az`, `pfl.az` | The family combines AFFA (Association of Football Federations of Azerbaijan, national association) and PFL (Professional Football League) source IDs/domains. These are distinct publisher identities and should be split unless a documented common upstream relationship is established. | Split candidate; independence unknown |
| `swiss-fa` | 7 | `www.football.ch`, `matchcenter.football.ch` | Swiss Football Association / Association Suisse de Football match centre. The match centre publishes the 2026/27 Swiss competition structure. | Publisher identity verified; upstream independence unknown |

### Evidence used for the first-pass classifications

- FSHF statute: https://fshf.org/wp-content/uploads/2024/10/Statusi-FSHF-FINAL-22092025.pdf
- FIFA directory entry for NFSBiH: https://legal.fifa.com/en/associations/BIH/organisation
- NFSBiH statute: https://www.nfsbih.ba/images/2025-D/Dokumenti_2025/STATUT_12.07.2025_FINALNO.pdf
- FKF official site: https://footballkenya.org/certified
- FKF SportPesa League governance page: https://footballkenya.org/sportpesa-league/about
- Football Australia launch announcement: https://australianchampionship.com.au/news/football-australia-unveils-australian-championship
- Football Australia 2026 groups announcement: https://australianchampionship.com.au/news/australian-championship-groups-confirmed-2026
- FIFA directory entry for Cyprus FA: https://inside.fifa.com/associations/CYP/organisation
- FIFA directory entry for Football Federation of Armenia: https://support.tickets.fifa.com/en/associations/ARM/organisation
- BFU statute: https://bfunion.bg/uploads/2023-01-17/BFU-Statute-16022018-LAST_ENGL.pdf
- VtoraLiga.bg privacy and terms: https://vtoraliga.bg/privacy-policy-2/ ; https://vtoraliga.bg/obshti-uslovia/
- EPS Macedonia official site: https://epsm.gr/
- ABC FUTBOL about page: https://abcfutbol.com.ar/
- FIFA directory entry for AFFA: https://inside.fifa.com/en/associations/AZE/organisation
- PFL site: https://pfl.az/
- Swiss FA match centre: https://matchcenter.football.ch/default.aspx

## SportsAPI Pro upstream disclosure

SportsAPI Pro's published Terms of Service (last updated 1 September 2026) describe the service as an aggregated sports-data service compiled from:
- publicly available sources,
- original data processing, and
- licensed third-party providers.

The published terms do **not** name the upstream providers, distinguish direct publishers from downstream aggregators, provide competition-by-competition source mappings, or identify which of the 50 observed families supplied particular fields. The terms also ask customers not to attribute data to third-party providers in product/marketing/documentation unless agreed in writing.

Terms: https://www.sportsapipro.com/terms  
Legal contact stated in the terms: `legal@sportsapipro.com`

This is a generic written sourcing statement, not the requested upstream disclosure. It does not permit any of the 50 families to be classified as independent. A written response from SportsAPI Pro is still required.

### Questions required in the written disclosure

1. For each of the 50 domains/source families, is it a direct publisher, official competition/association feed, licensed data vendor, downstream aggregator, or merely a public page used for reconciliation?
2. Which upstream source supplies fixtures, event status, kickoff, competition identity, team identity, scores and each statistical field?
3. Are any of the 50 domains resellers, syndication partners, white-label products, shared CMS instances, or mirrors of another listed family?
4. Does SportsAPI Pro ingest directly from these sites, from an intermediary, or from a common upstream feed?
5. What is the contractual basis for the data and what evidence supports any claim that a source is independent of SportsAPI Pro's other upstreams?
6. Can the provider supply a versioned source-to-field and source-to-competition mapping, with effective dates and a change history?


## Second-pass publisher identity findings

| Source family | Observations | Domains | Publisher identity finding | Status |
|---|---:|---|---|---|
| `adelaideunited` | 6 | `adelaideunited.com.au` | Adelaide United Football Club; the club's own site describes its history and ownership. Its privacy policy identifies Adelaide United Football Club Pty Ltd. | Publisher verified; upstream independence unknown |
| `afa-argentina` | 6 | `www.afa.com.ar` | The Argentinian Football Association is the national member association, but FIFA lists `afa.org.ar` as its official website, not the observed `afa.com.ar`. The observed domain's ownership/redirect relationship is not established. | Publisher identity known; observed domain unresolved |
| `bermudafa` | 6 | `www.bermudafa.com` | Bermuda Football Association; its official site identifies it as the governing body and FIFA lists the same domain. | Publisher verified; upstream independence unknown |
| `bundesliga-at` | 6 | `cdn.bundesliga.at` | Österreichische Fußball-Bundesliga; its legal notice identifies it as the publisher/service provider and its statutes describe the association and its role organising Austrian professional football. | Publisher verified; upstream independence unknown |
| `chernomorepfc` | 6 | `chernomorepfc.bg` | Professional Football Club Cherno More Varna; the Bulgarian company registry lists the active joint-stock company and the observed club website. | Publisher verified; upstream independence unknown |
| `club-marconi` | 6 | `www.clubmarconi.com.au` | The site hosts the Marconi Stallions FC section and describes the football club's competition participation. The domain also represents the broader Club Marconi organisation, so the exact publishing unit should be retained in the family metadata. | Publisher identity verified; upstream independence unknown |
| `eps-chios` | 6 | `epsxiou.gr`, `www.epsxiou.gr` | Ένωση Ποδοσφαιρικών Σωματείων Χίου (Chios Football Clubs Association), a regional football association. | Publisher identity verified; upstream independence unknown |
| `faf` | 6 | `www.faf.ad` | Andorran Football Association, national governing association. FIFA lists `faf.ad` as its official website. | Publisher verified; upstream independence unknown |
| `fss` | 6 | `fss.rs` | Football Association of Serbia, national governing association. FIFA lists `fss.rs` as its official website. | Publisher verified; upstream independence unknown |
| `hkfa` | 6 | `www.hkfa.com` | Football Association of Hong Kong, China, national governing association. FIFA lists `hkfa.com` as its official website. | Publisher verified; upstream independence unknown |

### Evidence used for the second-pass classifications

- Adelaide United club history and legal identity: https://adelaideunited.com.au/our-history/ ; https://adelaideunited.com.au/privacy-policy/
- FIFA entry for Argentina's association (official site listed as `afa.org.ar`): https://inside.fifa.com/en/associations/ARG/organisation
- Bermuda Football Association about page and FIFA entry: https://www.bermudafa.com/about/about-us ; https://inside.fifa.com/about-fifa/associations/ber
- Austrian Bundesliga legal notice and statutes: https://www.bundesliga.at/de/s/impressum ; https://cdn.bundesliga.at/downloads/2025-12-04/BL-Satzungen%20ab%2003122025_inkl-Anlage.pdf
- Bulgarian company registry entry for PFC Cherno More: https://www.uic.bg/103253223
- Marconi Stallions club page: https://www.clubmarconi.com.au/marconi-stallions/
- EPS Chios official site: https://epsxiou.gr/
- FIFA entry for Andorran Football Association: https://inside.fifa.com/en/associations/AND/organisation
- FIFA entry for Football Association of Serbia: https://inside.fifa.com/en/associations/SRB/organisation
- FIFA entry for Football Association of Hong Kong, China: https://fwctickets.fifa.com/en/associations/HKG/organisation


## Third-pass publisher identity findings

| Source family | Observations | Domains | Publisher identity finding | Status |
|---|---:|---|---|---|
| `mlssoccer` | 6 | `mlssoccer.com` | Major League Soccer, the professional league for the United States and Canada. Its official about page identifies the league and its address. | Publisher verified; upstream independence unknown |
| `nzs` | 6 | `www.nzs.si` | Nogometna zveza Slovenije (Football Association of Slovenia), national governing association. Its official site describes its organisation and football-development role. | Publisher verified; upstream independence unknown |
| `psl` | 6 | `www.psl.co.za` | National Soccer League trading as Premier Soccer League (PSL), administrator of professional football in South Africa. Its terms state that commercial use of site information requires PSL consent. This is a material rights flag for any commercial reuse. | Publisher verified; upstream independence unknown; commercial-use permission not established |
| `qsl-official` | 6 | `qsl.qa` | Qatar Stars League, professional league operator. QSL says it manages the Doha Bank Stars League and other professional competitions; it was established by the Qatar Football Association's professionalisation process. | Publisher verified; upstream independence unknown |
| `uaefa` | 6 | `uaefa.ae` | United Arab Emirates Football Association, national governing association. FIFA lists `uaefa.ae` as its official website. | Publisher verified; upstream independence unknown |
| `united-fc` | 6 | `utdfc.ae` | United FC, professional football club based in Dubai. Its official club page identifies its 2022 founding and competition history. | Publisher verified; upstream independence unknown |
| `unterhaching` | 6 | `www.spvggunterhaching.de` | SpVgg Unterhaching Fußball GmbH & Co. KGaA, the football operating company. Its legal notice identifies the registered entity; the DFB club database lists the official website. | Publisher verified; upstream independence unknown |
| `kfchoutvenne` | 6 | `kfchoutvenne.be` | KFC Houtvenne, a Belgian football club. Its official site identifies the club, registration number 4481 and current competitions. | Publisher verified; upstream independence unknown |

### Evidence used for the third-pass classifications

- MLS official about page: https://www.mlssoccer.com/about/
- NZS organisation page and statutes: https://www.nzs.si/zveza/o-organizaciji ; https://www.nzs.si/Doc/Info/2024/1.0_Statut%20NZS_V4.0_%C4%8Distopis_12042023_ENG.pdf
- PSL about and terms: https://www.psl.co.za/content/5488 ; https://www.psl.co.za/content/101801
- QSL about and history: https://www.qsl.qa/en/about ; https://qsl.qa/index.php/en/qsl-history
- FIFA entry for UAE Football Association: https://inside.fifa.com/en/associations/UAE/organisation
- United FC official club page: https://utdfc.ae/en/club
- Unterhaching legal notice and DFB club record: https://www.spvggunterhaching.de/impressum/ ; https://datencenter.dfb.de/clubs/spvgg-unterhaching-e-v
- KFC Houtvenne club, privacy and registration details: https://kfchoutvenne.be/club ; https://kfchoutvenne.be/privacybeleid


## Fourth-pass publisher identity findings

| Source family | Observations | Domains | Publisher identity finding | Status |
|---|---:|---|---|---|
| `punch` | 5 | `punchng.com` | PUNCH (Nigeria) Limited, registered newspaper and periodicals publisher. | Publisher verified; upstream independence unknown |
| `fcnantes` | 4 | `www.fcnantes.com` | FC Nantes, a French professional sports company (SASP); the site's legal notice identifies the publisher and company registration. | Publisher verified; upstream independence unknown |
| `fkigman` | 4 | `fkigman.com` | FK Igman Konjic, football club. The club site describes the team and the Federation of the Federation of Bosnia and Herzegovina lists the same club website/contact. | Publisher verified; upstream independence unknown |
| `royalgazette` | 4 | `www.royalgazette.com` | The Royal Gazette, Bermuda daily newspaper owned by The Bermuda Press (Holdings) Ltd. | Publisher verified; upstream independence unknown |
| `skroeselare` | 4 | `www.skroeselare.be` | Sportkring Roeselare (SK Roeselare), Belgian football club; its official club page states its founding/fusion history and current teams. | Publisher verified; upstream independence unknown |
| `soloascenso` | 4 | `www.soloascenso.com.ar` | Solo Ascenso, an Argentine digital football-news medium focused on promotion/ascenso competitions. | Publisher verified as media; upstream independence unknown |
| `gf38` | 3 | `gf38.fr` | Grenoble Foot 38; the site's legal notice identifies SASP Grenoble Foot 38 as the site owner/publisher. | Publisher verified; upstream independence unknown |
| `marek1915` | 3 | `marek1915.com` | FC Marek 1915 (Dupnitsa), football club; the municipal authority confirms the site as the club's official website. | Publisher verified; upstream independence unknown |

### Evidence used for the fourth-pass classifications

- PUNCH (Nigeria) Limited about page: https://punchng.com/about-us/
- FC Nantes legal notice: https://www.fcnantes.com/articles/article2809.php?num=11406
- FK Igman official site and Federation club record: https://fkigman.com/ ; https://www.nsfbih.ba/klubovi/wwin-prva-liga-fbih/717
- The Royal Gazette about page: https://www.royalgazette.com/about-us/
- SK Roeselare club page: https://www.skroeselare.be/club
- Solo Ascenso commercial/about page: https://www.soloascenso.com.ar/comercial/index.php
- Grenoble Foot 38 legal notice: https://gf38.fr/mentions-legales/
- Dupnitsa Municipality confirmation of Marek 1915's official website: https://www.dupnitsa.bg/currentNews-3743-content.html

## Reviewed but publisher identity remains unresolved

| Source family | Observations | Domains | Finding |
|---|---:|---|---|
| `rethnea` | 5 | `rethnea.gr` | Domain appears to be a regional Greek news publisher, but the exact legal publisher and relationship to the source-family label have not yet been established. |
| `sportinglagos` | 4 | `www.sportinglagos.com`, `www.instagram.com` | The observed family combines a website and social account; the legal publisher/club operator and whether both sources are controlled by the same entity remain to be verified. |


## Fifth-pass publisher identity findings

| Source family | Observations | Domains | Publisher identity finding | Status |
|---|---:|---|---|---|
| `ntr-zacatecas` | 5 | `embed-rech-01.dialog.cm` | The embedded document path identifies NTR Medios. NTR Zacatecas's privacy notice identifies TV Zac, S.A. de C.V. as the responsible publisher for NTR media properties. The observed `dialog.cm` host is a technical delivery/embedding domain, not itself established as the publisher. | Publisher identified; technical-host relationship unresolved |
| `360flashgramshit` | 2 | `360flashgramshit.com` | Local Gramsh Albanian news site with sports coverage. The site publishes local football reports, but the legal operator is not disclosed on the pages reviewed. | Media category identified; legal publisher unresolved |
| `checklive` | 2 | `checklive.com` | CheckLive is a live-score, predictions and betting-activity platform. It describes its own internal prediction/market calculations but does not disclose the upstream source of fixture/result records. | Platform identity verified; upstream role unknown |
| `csasteaua` | 2 | `www.csasteaua.ro` | Clubul Sportiv al Armatei “Steaua București” (CSA Steaua București), official sports-club website owned and administered by the club. | Publisher verified; upstream independence unknown |
| `epo` | 2 | `www.epo.gr` | Hellenic Football Federation (HFF/EPO), national governing association. FIFA lists `epo.gr` as its official website. | Publisher verified; upstream independence unknown |
| `fmf-official` | 2 | `fmf.mx` | Federación Mexicana de Fútbol Asociación, A.C. (FMF), national governing association. Its official site identifies the institution and its role in Mexican football. | Publisher verified; upstream independence unknown |
| `insport` | 2 | `www.insport.gr` | INSPORT.GR is a Greek sports-news and live-broadcast listing site; its pages refer users to ORASI.TV for live broadcasts. The legal publisher/operator was not identified. | Media category identified; legal publisher unresolved |
| `sofascore` | 2 | `www.sofascore.com` | Sofascore is a live-score/statistics platform. Its corporate about page says it works with “top-tier data providers” for detailed statistics, so it is a downstream data platform rather than demonstrated independent primary publisher. | Platform identity verified; upstream providers undisclosed |
| `sportnewsafrica` | 2 | `sportnewsafrica.com` | Sport News Africa (SNA), sports-media publisher; its privacy notice identifies Sport News Africa as the data controller/publisher. | Publisher verified as media; upstream independence unknown |
| `eps-rethymnou` | 1 | `www.epsr.gr` | Ένωση Ποδοσφαιρικών Σωματείων Ρεθύμνου (Rethymno Football Clubs Association), regional association responsible for local league, cup and youth competitions. | Publisher verified; upstream independence unknown |
| `frf` | 5 | `www.frf.ro` | Romanian Football Federation, national governing association. FIFA lists `frf.ro` as its official website. | Publisher verified; upstream independence unknown |

### Evidence used for the fifth-pass classifications

- NTR Zacatecas privacy notice: https://ntrzacatecas.com/aviso-de-privacidad/
- 360flashgramshit local sports/news page: https://360flashgramshit.com/
- CheckLive about page: https://checklive.com/about
- CSA Steaua official terms and website: https://www.csasteaua.ro/termeni-si-conditii/ ; https://www.csasteaua.ro/
- FIFA entry for Hellenic Football Federation: https://inside.fifa.com/associations/GRE/organisation
- Mexican Football Federation about page: https://fmf.mx/sobre-la-federacion-mexicana-de-futbol/en
- INSPORT.GR current sports-news page: https://www.insport.gr/index.asp
- Sofascore corporate about page: https://corporate.sofascore.com/about
- Sport News Africa privacy notice: https://sportnewsafrica.com/en/privacy.html
- Rethymno Football Clubs Association official site: https://epsr.gr/
- FIFA entry for Romanian Football Federation: https://inside.fifa.com/en/associations/ROU/organisation

## Publisher identity / grouping follow-ups after 50-family review

All 50 families have now been individually examined. The following issues remain open and must not be silently normalized:

| Source family | Observations | Follow-up |
|---|---:|---|
| `bfu-tournaments` | 9 | Establish whether `bfu-tournaments.com` is BFU-operated and whether `vtoraliga.bg` is a separate third-party platform. |
| `affa-pfl` | 7 | Split AFFA and PFL source IDs/domains unless a documented shared publisher/upstream relationship is provided. |
| `australian-championship` | 12 | Separate the Football Australia competition publisher from the Monash Council domain appearing in the same family. |
| `afa-argentina` | 6 | Resolve why the observed domain is `afa.com.ar` while FIFA lists `afa.org.ar` as the official association website. |
| `rethnea` | 5 | Identify the legal publisher/operator of the regional Greek news site. |
| `sportinglagos` | 4 | Verify the legal club/operator and whether the website and Instagram account are controlled by the same entity. |
| `ntr-zacatecas` | 5 | Map the `dialog.cm` embed host to NTR Medios/TV Zac and determine whether it is merely a delivery host. |
| `360flashgramshit` | 2 | Identify the legal publisher behind the local Gramsh news site. |
| `insport` | 2 | Identify the legal publisher/operator of INSPORT.GR and its relationship to ORASI.TV. |
| `sofascore` | 2 | Obtain the names of the “top-tier data providers” and the fields they supply. |
| `checklive` | 2 | Obtain its upstream fixture/result sources; its internal prediction/market calculations do not establish fixture-data independence. |

## Independence decision

**No source-family independence promotion is justified.** All 50 families have a publisher-category review, but a genuine federation, league, club, media outlet or score platform can still republish data from SportsAPI Pro's upstream provider. Independence requires a documented, field-specific chain of custody and explicit provider disclosure—not just a different domain, official status, or matching event page.

The SportsAPI Pro public terms remain generic and do not name upstreams. The written disclosure request is saved as a Gmail draft to `legal@sportsapipro.com`; it has not been sent. Until the provider responds and its claims are checked, keep the verified-independent count at **0/50** and preserve all production/model-use gates.





| Source family | Observations | Domains / source IDs |
|---|---:|---|
| `ntr-zacatecas` | 5 | `embed-rech-01.dialog.cm` |
| `frf` | 5 | `www.frf.ro` |
| `360flashgramshit` | 2 | `360flashgramshit.com` |
| `checklive` | 2 | `checklive.com` |
| `csasteaua` | 2 | `www.csasteaua.ro` |
| `epo` | 2 | `www.epo.gr` |
| `fmf-official` | 2 | `fmf.mx` |
| `insport` | 2 | `www.insport.gr` |
| `sofascore` | 2 | `www.sofascore.com` |
| `sportnewsafrica` | 2 | `sportnewsafrica.com` |
| `eps-rethymnou` | 1 | `www.epsr.gr` |

## Independence decision

**No source-family independence promotion is justified at this stage.** A national association, league, club, media outlet or score platform can be a genuine publisher and still republish data from SportsAPI Pro's upstream provider. Independence requires a documented, field-specific chain of custody and explicit provider disclosure—not just a different domain, official status, or matching event page.

Next step: send the written disclosure request to SportsAPI Pro and continue publisher verification across the remaining 11 unreviewed families and resolve the two reviewed-but-unresolved publisher identities. Until that is received and checked, keep the verified-independent count at **0/50** and preserve all production/model-use gates.
