# Layer 9 source-lineage and independence review — 21 November 2026

## Executive result

This review moves beyond publisher-name screening and records the public-source relationships that can actually be demonstrated from the probe-aware evidence packet.

- Full public evidence packet: **70 fixture cases, 497 field observations, 85 source IDs**.
- Corrected publisher-family inventory: **79 families** (77 before two composite family labels were separated).
- Probe-aware replicated audit sample: **42 cases, 309 observations, 55 source IDs and 52 publisher families**.
- Sample cases with more than one publisher family represented: **15**.
- Verified public-source dependency: **1** (INSPORT reproduces the EPS Macedonia programme for the scoped fixture fields).
- Reported but unverified upstream attribution: **1** (PUNCH says the NPFL announced the postponement on its official X account; the original X post was not captured).
- Probable shared namespace with SportsAPI Pro: **1** (Sofascore, high-confidence event-identity fingerprint; not a proven direct feed).
- **Verified independent source families relative to SportsAPI Pro: 0/52 in the sample and 0/79 in the full packet.** One sample family is `probable_shared_upstream`; the other 51 sample families and 78 remaining full-packet families are `unknown`.

The zero is deliberate. Publisher identity and a relationship between two public websites can be established without proving that either is independent of SportsAPI Pro's upstream data chain. The new provider fingerprint identifies one probable shared namespace, but does not establish a direct contractual feed.

## 1. Scope and lineage

This review uses the lineage-validated audit run **44911286440**, based on source run **44799888244**, sample run **44894720364**, and probe run **44903035487**. The frozen sample frame hash is:

`d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec`

The versioned packet is now v9. Two composite source-family labels were corrected:

| Earlier family label | Corrected publisher families | Reason |
|---|---|---|
| `unresolved:affa-pfl` | `unresolved:affa`, `unresolved:pfl` | AFFA and the Azerbaijan Professional Football League have distinct publisher identities and domains. |
| `unresolved:bfu-tournaments` | `unresolved:bfu-tournaments`, `unresolved:vtoraliga` | The BFU-branded domain and VtoraLiga.bg are separate publishers; VtoraLiga describes third-party-supplied scores/statistics. |

This corrects grouping. It does **not** qualify either family as independent from SportsAPI Pro. The corrected sample count is 52 families, not 50.

## 2. Verified public-source relationship

### INSPORT → EPS Macedonia official programme

For the AMS Nikopoli B vs AS Makedonikos Litis B fixture, the evidence packet explicitly notes that INSPORT is a secondary reproduction of the current official EPS Macedonia programme and is not counted as an independent confirmation.

- Secondary page: https://www.insport.gr/article.asp?code=20853
- Official EPS Macedonia programme: https://www.epsm.gr/article.asp?code=14955
- Scope: `kickoff_utc` and `status`
- Finding: **verified secondary republication**. The EPSM programme records an administrative 3–0 award; the secondary reproduction must not be counted as a second independent confirmation.

This is a proven dependency between two public evidence sources. It does not prove that SportsAPI Pro uses EPSM, INSPORT, or either of them as an upstream provider.

## 3. Probable shared namespace: SportsAPI Pro ↔ SofaScore

The private qualification archive contains the raw SportsAPI Pro response for:

- Request: `https://v2.football.sportsapipro.com/api/schedule/2026-11-21?page=26`
- Archived response: `sportsapipro_next_day_schedule_page_26.raw`
- SHA-256: `817e74fe8647d5de45032ae5d705fd48fefbc983ff59151dc1865192660d411b`

For Mineros de Zacatecas Femenil vs Agaveros F.C. Femenil, that response contains:

| Field | SportsAPI Pro archive |
|---|---|
| Event ID | `17495499` |
| `customId` | `HXwksMXwk` |
| `tournament.uniqueTournament.id` | `39648` |
| Round | `10` |
| Start timestamp | `1795298400` = `2026-11-21T22:00:00Z` |

The matched public SofaScore page is:

https://www.sofascore.com/es/football/match/agaverosc-femenil-mineros-de-zacatecas-femenil/HXwksMXwk

The URL ends in the exact same `customId`, and the evidence captured from the page identifies the same tournament identifier `39648` and the same UTC kickoff. The archived provider event also contains SofaScore-compatible event-model fields including `roundInfo`, `crowdsourcingEnabled`, and `eventFilters`. Third-party technical documentation for SofaScore's API describes the same event/tournament/customId model: https://github.com/apdmatos/sofascore-api/blob/main/sofascore-api.md

**Finding: `probable_shared_upstream` for the SofaScore family, high confidence, one fixture.** The exact customId and unique-tournament identifier match is a strong shared-namespace fingerprint. It is likely that SportsAPI Pro is returning a SofaScore-derived event record or a record from the same SofaScore namespace.

This is deliberately **not** marked as a verified direct feed. A shared identifier namespace could also be copied or relayed by an intermediary. SofaScore's support documentation says it cannot publish upstream data-source endpoints because of agreements with its providers: https://sofascore.helpscoutdocs.com/article/129-sports-data-api-availability?lng=en. SportsAPI Pro's terms describe aggregated public and licensed sources but do not map sources to fields or competitions: https://www.sportsapipro.com/terms.

The practical consequence is that SofaScore must **not** be counted as an independent confirmation of SportsAPI Pro for this event. Its own upstream source remains unknown.

## 4. Attribution lead — not yet verified

### PUNCH → NPFL official X announcement

PUNCH's report says the NPFL announced the postponement on its official X account:

https://punchng.com/sporting-rivers-united-clash-postponed-indefinitely/

The original NPFL X post was not captured in the evidence packet. Therefore this is stored as a **reported attribution lead**, not a verified lineage edge and not an independent confirmation. The official NPFL post must be retrieved and matched before the relationship can be upgraded.

## 5. Aggregator and mixed-lineage sources

- **Sofascore** is a mixed-source platform, not a primary publisher by default. Its terms state that results/statistics can originate from third parties, internal efforts, or official applications; its corporate page also refers to top-tier data providers. Neither page identifies the provider for the sampled Liga TDP Femenil event. The exact customId and uniqueTournament ID match now make this a probable shared-namespace case, not an independent confirmation. Sources: https://www.sofascore.com/terms-and-conditions, https://corporate.sofascore.com/about, and https://sofascore.helpscoutdocs.com/article/129-sports-data-api-availability?lng=en
- **CheckLive** displays the same Liga TDP Femenil event and machine-readable kickoff, but its upstream fixture source and relationship to Sofascore/SportsAPI Pro remain undisclosed.
- **VtoraLiga.bg** describes third-party-provided scores/statistics. Its upstream provider is not named, so it cannot be counted as a verified independent source.
- **NTR Zacatecas** observations were delivered through an embedded `dialog.cm` host. The technical host-to-publisher relationship remains unresolved.
- **Sporting Lagos** observations span its website and Instagram. The account-control relationship is not sufficiently evidenced to count them as two independent publishers; they remain grouped conservatively.
- The Australian Championship evidence family includes an Australian Championship domain and a Monash City Council venue page. These are different publisher roles; the family remains conservatively grouped until source-level IDs are separated. The council venue page is not treated as a second fixture publisher.

SportsAPI Pro's public terms describe an aggregate assembled from public sources, original processing, and licensed third-party providers, but do not provide source-to-field or source-to-competition mappings. They also restrict third-party attribution absent written agreement: https://www.sportsapipro.com/terms. The terms alone cannot identify its upstream lineage for these sampled observations.

## 6. Multi-publisher sample cases

The 15 cases below contain more than one publisher family after the family corrections. This is **not** a count of 15 independent confirmations: some sources cover only country or competition, and some are secondary or aggregator sources.

| Fixture | Publisher families represented | Independence interpretation |
|---|---|---|
| AO Pyrgos Pyrgiou vs AO Leon Afrodision | EPS Chios; EPO | EPO contributes country context only, not a second fixture feed. |
| AMS Nikopoli B vs AS Makedonikos Litis B | EPS Macedonia; INSPORT; EPO | INSPORT is a verified secondary reproduction of EPSM; EPO contributes country only. |
| AO Arkadi Aggelianon vs AO Talos Melidoniou | Rethnea; EPS Rethymnou | EPSR contributes association/country context only. |
| Mineros de Zacatecas Femenil vs Agaveros F.C. Femenil | NTR Zacatecas; FMF; Sofascore; CheckLive | FMF contributes competition/country; the archived SportsAPI Pro response and SofaScore page share the exact customId and tournament ID (probable shared namespace); CheckLive's upstream remains unknown and a round-label discrepancy remains. |
| Şamaxı FK vs Turan Tovuz | AFFA; PFL | Distinct official publishers; PFL observation covers kickoff only. |
| Nantes vs Grenoble Foot 38 | FC Nantes; Grenoble Foot 38 | Two distinct club publishers corroborate postponement details; no shared feed is demonstrated. |
| Steaua București vs Chindia Târgoviște | CSA Steaua; FRF | Club and federation publishers; no shared feed is demonstrated. |
| Sporting Lagos FC vs Rivers United | PUNCH; Sporting Lagos; Sport News Africa | PUNCH attributes postponement to NPFL's X post; original post is missing. |
| Marconi Stallions vs Sydney Olympic | Club Marconi; Australian Championship | Club and competition publisher; no shared feed is demonstrated. |
| KFC Houtvenne vs Sportkring Roeselare | KFC Houtvenne; SK Roeselare | Two club publishers; no shared feed is demonstrated. |
| NK Jedinstvo Bihać vs FK Igman Konjic | NFSBiH; FK Igman | Federation and club publishers; no shared feed is demonstrated. |
| Devonshire Cougars vs St. George's Cricket Club | Bermuda FA; Royal Gazette | Federation and newspaper; publication independence does not prove provider independence. |
| FK Veleçiku Koplik vs KF Gramshi | FSHF; 360 Flash Gramshi | Federation and local media; reschedule claim remains unconfirmed by an updated FSHF notice. |
| Central Argentino de La Banda vs Villa Cubas | ABC Futbol; Solo Ascenso | Two media publishers; no common ownership or shared upstream was demonstrated. |
| Ludogorets II vs FC Marek 1915 Dupnitsa | BFU tournament-site source (operator unresolved); VtoraLiga; Marek 1915 | Tournament site, third-party-fed scores platform, and club; VtoraLiga upstream remains unknown. |

## 7. What the evidence does and does not establish

**Established**
- Publisher-family labels are more accurate after the AFFA/PFL and BFU/VtoraLiga splits.
- One public-source republication edge is verified: INSPORT → EPS Macedonia.
- One additional attribution lead exists: PUNCH → NPFL official X, awaiting the original post.
- One probable shared namespace exists: SportsAPI Pro ↔ SofaScore for Mineros vs Agaveros, supported by an exact archived `customId` and `uniqueTournament.id` match.
- Aggregator/mixed-source roles are documented rather than treated as first-party independent sources.

**Not established**
- No source family is verified independent of SportsAPI Pro.
- One family (SofaScore) is probably shared-upstream for the sampled event; a direct contractual feed is not proven.
- No complete source-to-field or source-to-competition mapping for SportsAPI Pro is publicly available.
- CheckLive's relationship to SofaScore and its own upstream remain unknown.
- The NPFL X source post has not been captured.
- The NTR embed host, Australian Championship/Monash domain mix, and Sporting Lagos web/social grouping remain conservative unresolved groupings.

## 7. Automated safeguards and execution boundary

The new offline validator checks:
- source IDs are not silently assigned to multiple families;
- the three family corrections match the v9 evidence packet;
- verified republication edges have both child and parent URLs and matching field scope;
- attribution-only leads cannot be upgraded to verified lineage;
- the provider raw response SHA-256, event ID, customId, uniqueTournament ID, teams, round and UTC kickoff match the recorded SofaScore fingerprint;
- probable shared-upstream status cannot be set without that provider-specific archived evidence;
- every observed family has a provider-independence status.

The expected probe-aware sample validation is **42 cases / 309 observations / 52 families / 55 source IDs / 15 multi-family cases**, with **1 verified public-source relationship**, **1 attribution lead**, **1 probable shared-upstream family**, and **0 verified independent families from SportsAPI Pro**.

No provider API requests, canonical ingestion, production prediction use, or model training are authorized by this review. The disclosure email remains unsent.
