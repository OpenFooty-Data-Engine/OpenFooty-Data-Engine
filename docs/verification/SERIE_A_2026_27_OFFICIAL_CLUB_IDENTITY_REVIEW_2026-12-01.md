# Serie A 2026/27 official club identity review — 1 December 2026

**Result: 17 additional sporting-club identities reviewed; the 20-club Serie A 2026/27 scope is now 20/20 profile-reviewed.**

The official Lega Serie A club directory lists the competition clubs. Three clubs were already reviewed in the previous decision ledger (Milan, Inter and Napoli); this batch reviewed the remaining 17 candidates. Each decision reuses an existing official 2026/27 membership decision and an exact retained OpenFootball source row.

## Reviewed batch

| OpenFootball canonical name | Official Serie A display | Lega Serie A profile | Profile-linked official club website |
|---|---|---|---|
| AC Monza | Monza | https://en.legaseriea.it/team/monza | https://www.acmonza.com/en/ |
| ACF Fiorentina | Fiorentina | https://en.legaseriea.it/team/fiorentina | https://www.acffiorentina.com/en (destination fetch failed; link is published by Lega Serie A) |
| AS Roma | Roma | https://en.legaseriea.it/team/roma | https://www.asroma.com/en |
| Atalanta BC | Atalanta | https://en.legaseriea.it/team/atalanta | https://en.atalanta.it/ |
| Bologna FC 1909 | Bologna | https://en.legaseriea.it/team/bologna | https://www.bolognafc.it/en/home-3-2-2-2/ |
| Cagliari Calcio | Cagliari | https://en.legaseriea.it/team/cagliari | https://cagliaricalcio.com/en/ |
| Como 1907 | Como | https://en.legaseriea.it/team/como | https://comofootball.com/en/ |
| Frosinone Calcio | Frosinone | https://en.legaseriea.it/team/frosinone | https://www.frosinonecalcio.com/ |
| Genoa CFC | Genoa | https://en.legaseriea.it/team/genoa | https://genoacfc.it/ |
| Juventus FC | Juventus | https://en.legaseriea.it/team/juventus | https://www.juventus.com/en |
| Parma Calcio 1913 | Parma | https://en.legaseriea.it/team/parma | https://parmacalcio1913.com/en/ (destination fetch failed; link is published by Lega Serie A) |
| SS Lazio | Lazio | https://en.legaseriea.it/team/lazio | https://www.sslazio.it/en |
| Torino FC | Torino | https://en.legaseriea.it/team/torino | https://www.torinofc.it/en |
| Udinese Calcio | Udinese | https://en.legaseriea.it/team/udinese | https://www.udinese.it/eng (destination fetch failed; link is published by Lega Serie A) |
| US Lecce | Lecce | https://en.legaseriea.it/team/lecce | https://uslecce.it/ |
| US Sassuolo Calcio | Sassuolo | https://en.legaseriea.it/team/sassuolo | https://www.sassuolocalcio.it/ |
| Venezia FC | Venezia | https://en.legaseriea.it/team/venezia | https://en.veneziafc.it/ |

All 17 Lega Serie A profile pages were retrieved and show the club name and a club-website link. Three official website destinations (Fiorentina, Parma and Udinese) did not load during retrieval; their exact links remain recorded because the official Lega Serie A profile publishes them. No website URL was inferred from a club name.

## Decision boundaries

For each of the 17 candidates:

- Canonical sporting-club identity: **evidence reviewed**.
- Exact OpenFootball source row: **approved at sporting-club identity level**.
- Official Lega Serie A profile source link: **approved**.
- Official Serie A display alias: **accepted**.
- Competition membership: existing official 2026/27 membership decision reused; membership rows unchanged.
- Country code: `IT`, consistent with the existing Milan/Inter/Napoli review.
- Gender / age / team scope: men / senior / first team.
- National-association scope and canonical legal-club ID: left null.
- Legal entity: not created or collapsed into the canonical sporting-club identity.
- Upstream source independence: **not assessed**.
- Provider API crosswalks: **zero approved**.

## Registry effect

| Measure | Before | After |
|---|---:|---:|
| Evidence-reviewed canonical teams | 80 | 97 |
| Pending identity candidates | 76 | 59 |
| OpenFootball source links approved | 80 | 97 |
| Official profile source links approved | 80 | 97 |
| Official display aliases accepted | 80 | 97 |
| Official memberships confirmed | 156 | 156 |
| Provider API links approved | 0 | 0 |

The pending queue now contains three competition groups: Championship (24), Eredivisie (18) and Primeira Liga (17). Canonical UUID allocations and existing membership decisions were preserved.

## Evidence

- Official Lega Serie A club directory: https://en.legaseriea.it/serie-a
- Individual official team profiles and their linked club websites are recorded in `data/identity/evidence/lega_serie_a_official_club_profiles_2026-12-01.json`.
- Each decision records its existing official membership decision ID and exact OpenFootball source-row hash.

## Safeguards

No provider API calls or natural collection were performed. No provider API links, fixture records, prediction records, training inputs or model settings were changed. No canonical UUID was regenerated. The review does not claim legal-entity identity, national-association scope or upstream independence.
