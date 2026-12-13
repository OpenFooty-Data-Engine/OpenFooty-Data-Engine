# LALIGA EA SPORTS 2026/27 club identity review — 1 December 2026

**Result: 17 additional sporting-club identities reviewed; the 20-club LALIGA EA SPORTS 2026/27 scope is now 20/20 profile-reviewed.**

The official LALIGA 2026/27 club register lists 20 clubs. Three were already reviewed in the prior decision ledger (Celta, RC Deportivo and R. Racing Club); this batch reviewed the remaining 17 candidates. The 17 decisions are linked to exact existing OpenFootball source rows and already-confirmed official membership decisions. No provider API crosswalks were created.

## Reviewed batch

| OpenFootball canonical name | Official LALIGA display | Official profile / evidence page | Official club website |
|---|---|---|---|
| Athletic Club | Athletic Club | https://www.laliga.com/clubes/athletic-club | https://www.athletic-club.eus |
| Club Atlético de Madrid | Atlético de Madrid | https://www.laliga.com/clubes/atletico-de-madrid | http://www.atleticodemadrid.com/ |
| CA Osasuna | CA Osasuna | https://www.laliga.com/clubes/c-a-osasuna | http://www.osasuna.es/ |
| Deportivo Alavés | Deportivo Alavés | https://www.laliga.com/clubes/d-alaves | http://www.deportivoalaves.com/ |
| Elche CF | Elche CF | https://www.laliga.com/clubes/elche-c-f/plantilla | http://www.elchecf.es/ |
| FC Barcelona | FC Barcelona | https://www.laliga.com/clubes/fc-barcelona | http://www.fcbarcelona.es |
| Getafe CF | Getafe CF | https://www.laliga.com/clubes/getafe-cf | http://www.getafecf.com/ |
| Levante UD | Levante UD | https://www.laliga.com/clubes/levante-ud | https://www.levanteud.com/es/ |
| Málaga CF | Málaga CF | https://www.laliga.com/clubes/malaga-cf/plantilla | http://www.malagacf.com/ |
| Rayo Vallecano de Madrid | Rayo Vallecano | https://www.laliga.com/clubes/rayo-vallecano | http://www.rayovallecano.es |
| RCD Espanyol de Barcelona | RCD Espanyol de Barcelona | https://www.laliga.com/clubes/rcd-espanyol | http://www.rcdespanyol.com |
| Real Betis Balompié | Real Betis | https://www.laliga.com/clubes/real-betis | http://www.realbetisbalompie.es/ |
| Real Madrid CF | Real Madrid | https://www.laliga.com/clubes/real-madrid | http://www.realmadrid.com |
| Real Sociedad de Fútbol | Real Sociedad | https://www.laliga.com/clubes/real-sociedad | http://www.realsociedad.com |
| Sevilla FC | Sevilla FC | https://www.laliga.com/clubes/sevilla-fc | http://www.sevillafc.es/ |
| Valencia CF | Valencia CF | https://www.laliga.com/clubes/valencia-cf | http://www.valenciacf.com |
| Villarreal CF | Villarreal CF | https://www.laliga.com/clubes/villarreal-cf | http://www.villarrealcf.es/ |

LALIGA profile pages identify the sporting club, publish the club's official website and provide the official competition display name. The Elche CF and Málaga CF profile routes timed out during retrieval; for those two only, the official 2026/27 LALIGA squad page was used as the identity evidence page. No club identity was inferred from a URL slug alone.

## Decision boundaries

For each of the 17 candidates:

- Canonical sporting-club identity: **evidence reviewed**.
- Exact OpenFootball source row: **approved at sporting-club identity level**.
- Official LALIGA profile source link: **approved**.
- Official LALIGA display alias: **accepted**.
- Competition membership: the existing 2026/27 official membership decision was reused; membership rows were not changed.
- Gender / age / team scope: men / senior / first team, scoped to LALIGA EA SPORTS 2026/27.
- Country alpha-2, national-association scope and canonical legal-club ID: left null.
- Legal entity: not created or collapsed into the canonical sporting-club identity. Where LALIGA's profile heading contains “SAD”, that text remains profile evidence only.
- Upstream source independence: **not assessed**.
- Provider API crosswalks: **zero approved**.

## Registry effect

| Measure | Before | After |
|---|---:|---:|
| Evidence-reviewed canonical teams | 63 | 80 |
| Pending identity candidates | 93 | 76 |
| OpenFootball source links approved | 63 | 80 |
| Official profile source links approved | 63 | 80 |
| Official display aliases accepted | 63 | 80 |
| Official memberships confirmed | 156 | 156 |
| Provider API links approved | 0 | 0 |

The pending queue now contains four competition groups: Championship (24), Serie A (17), Eredivisie (18) and Primeira Liga (17). Canonical UUID allocations and existing membership decisions were preserved.

## Evidence

- Official LALIGA EA SPORTS 2026/27 club list: https://www.laliga.com/laliga-easports/clubes
- Official LALIGA club profile and club-website references are recorded per team in `official_club_profile_decisions.v1.json`, the identity registry snapshot and the identity-event ledger.
- Official membership decision IDs are retained per team and point to the existing 156-row membership review.

## Safeguards

No provider requests or natural collection were performed. No provider API links, fixture records, prediction records, training inputs or model settings were changed. No canonical UUID was regenerated. The review does not claim legal-entity identity, association scope or upstream independence.
