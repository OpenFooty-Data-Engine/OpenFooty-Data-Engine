# Targeted official club-profile evidence review — 29 November 2026

## Purpose and scope

This is a narrow evidence supplement to the 156-row official competition-list candidate audit. It records seven targeted official profile checks selected because their display names are abbreviated or differ materially from the retained OpenFootball names. It is not a bulk identity decision.

Source snapshot: OpenFootball natural artifact #15293800014, SHA-256 `06074761efd9c22bd2f5d5779460e55372bdc41d21966b2983daa51d3a9938f0`.

## Findings

| OpenFootball candidate | Official display name | Evidence found | Review status |
|---|---|---|---|
| FC Internazionale Milano | Inter | Lega Serie A club profile displays “Inter” and links to the club's official website; the 2026/27 official club-statistics page lists “INT INTER”. | Official display-name association supported; full legal-name equivalence not established |
| AC Milan | Milan | Lega Serie A club profile displays “Milan” and links to the club's official website; the 2026/27 official club-statistics page lists “MIL MILAN”. | Official display-name association supported; full legal-name equivalence not established |
| SSC Napoli | Napoli | Lega Serie A club profile displays “Napoli” and links to the club's official website; the 2026/27 official club-statistics page lists “NAP NAPOLI”. | Official display-name association supported; full legal-name equivalence not established |
| Académico de Viseu FC | Académico | Liga Portugal's 2026–2027 official team profile displays “Académico” and identifies the registered SAD name as “Académico de Viseu Futebol Clube – Futebol, SAD”. | Strong same-page name association; distinguish club identity from the registered SAD legal entity |
| RC Celta de Vigo | Celta | LALIGA's 2026/27 club profile displays “Celta”; the club's 2026 shareholder notice identifies the company as “Real Club Celta de Vigo, S.A.D.” | Official display-name and club legal-entity evidence found; preserve SAD scope |
| Real Racing Club de Santander | R. Racing Club | LALIGA's 2026/27 profile displays “R. Racing Club”; the club's own site identifies “REAL RACING CLUB DE SANTANDER, S.A.D.” | Official display-name and club legal-entity evidence found |
| RC Deportivo La Coruña | RC Deportivo | LALIGA's 2026/27 profile displays “RC Deportivo” and identifies “Real Club Deportivo de A Coruña SAD”; the club's own general-information page confirms “Real Club Deportivo de A Coruña, SAD”. | Official display-name and club legal-entity evidence found |

## Official evidence references

### Serie A
- Lega Serie A, Inter profile: https://en.legaseriea.it/team/inter
- Lega Serie A, Milan profile: https://en.legaseriea.it/team/milan
- Lega Serie A, Napoli profile: https://en.legaseriea.it/team/napoli
- Lega Serie A, 2026/27 club statistics: https://en.legaseriea.it/serie-a/statistiche/clubs

### Portugal
- Liga Portugal, Académico 2026–2027 profile: https://www.ligaportugal.pt/equipa/60/academico

### Spain
- LALIGA, Celta profile: https://www.laliga.com/clubes/rc-celta
- Real Club Celta de Vigo, 2026 shareholder notice: https://rccelta.es/club/actualidad/convocatoria-de-la-junta-de-accionistas-2026/
- LALIGA, R. Racing Club profile: https://www.laliga.com/clubes/r-racing-club
- Real Racing Club, official club identity: https://www.realracingclub.es/el-club
- Real Racing Club, transparency/registered entity: https://www.realracingclub.es/ley-de-transparencia
- LALIGA, RC Deportivo profile: https://www.laliga.com/en-ES/clubs/rc-deportivo
- RC Deportivo, official general information: https://www.rcdeportivo.es/es/datos-generales

## Decisions and limitations

- Seven profile-level evidence supplements recorded.
- Zero canonical identity decisions.
- Zero aliases accepted.
- Zero competition memberships confirmed.
- Zero provider links created.
- No provider API calls or production writes.

The Spanish records now have stronger same-club evidence from both LALIGA's 2026/27 club profiles and the clubs' own corporate/identity pages. These pages establish display-name and legal-entity relationships, but reviewer decisions must still preserve the distinction between the football club and its SAD corporate form. The three Serie A profile checks remain short-display-name evidence only. The Académico profile gives a fuller registered SAD name, with the same entity-scope caution.

All seven rows remain pending manual reviewer confirmation. No permission to create links, accept aliases, or confirm memberships is granted by this evidence supplement. The remaining candidate variants require their own club/association evidence and scope review.


## Primary review-queue integration — 30 November 2026

The seven profile evidence rows above are now attached to their exact candidate rows in the primary `identity_evidence_review_queue.v1.json` artifact. Each attachment is cross-checked by legacy team ID, canonical team UUID, competition, season and retained candidate name.

- Seven candidate rows expose the official display name, evidence URLs, source claims, assessment and source-family classification in the primary queue.
- The other 149 candidate rows are unchanged and have no targeted official club-profile evidence attached.
- All 156 candidates remain pending. The seven enriched rows explicitly require manual reviewer confirmation.
- Zero canonical identity decisions, accepted aliases, confirmed memberships or provider links.
- No source registry, schema-v6 legacy ID, fixture reference, provider data, production state, model or prediction was changed.
- No provider requests or natural collection were performed.

The source-family count is conservative: multiple pages on the same league-authority domain count as one family; Spanish club-owned sites are recorded separately from LALIGA. These counts describe provenance diversity, not identity approval.
