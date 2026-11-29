# API Ninjas team identity review batches — 29 November 2026

## Purpose and decision boundary

This is an offline review-prioritization artifact for the retained 27 November 2026/27 identity queue. It orders human review; it does **not** approve any provider-to-canonical identity mapping.

- Input queue: `data/verification/api_ninjas_team_identity_queue_2026-11-27.json`
- Season-scoped evidence register: `data/identity/team_aliases_2026-27.json`
- Alias register scope: 2026-27; 122 verified official-event contexts.
- Input: 119 fixture observations; 238 unique API Ninjas team IDs.
- No network/provider calls were made.

The existing identity rules require exact source-native IDs, event-context evidence, season/competition scope and explicit reviewer acceptance. Name normalization is used below **only to prioritize the queue**, never to authorize a crosswalk. The alias register itself explicitly does not assign canonical team IDs and its engine consumption is not implemented.

## Review batch summary

| Batch | Criteria (triage only) | Candidates | Required action |
|---|---|---:|---|
| A | Multiple non-API provider observations + normalized exact name | 54 | First manual review batch; verify provider IDs, event context, season and official club identity |
| B | Multiple non-API provider observations + normalized name variant | 10 | Manual review of official naming relationship; require documented alias basis where needed |
| C | One non-API provider observation + normalized exact name | 53 | Manual review; weaker cross-provider corroboration |
| D | One non-API provider observation + normalized name variant | 32 | Manual review; require official naming evidence |
| **Total** | Single official-name candidate rows only | **149** | No automatic approvals |

Additional queue facts:
- 107/149 have normalized exact name equality; 42/149 are name variants requiring documented review.
- 64/149 have evidence from multiple providers; 85/149 have one provider represented.
- 12/149 have more than one official fixture context.
- The existing audit found zero same-fixture kickoff conflicts and zero candidates with multiple official publishers.
- 77 IDs remain without an exact candidate in the bounded alias register; 12 MLS IDs remain outside the 20-competition project registry.

## Batch A — first manual review tranche

| API Ninjas team ID | Observed name | Official candidate | Competition | Other providers | Fixture contexts |
|---|---|---|---|---|---:|
| `soccer-1-fc-union-berlin` | 1. FC Union Berlin | 1. FC Union Berlin | bundesliga | datasportsapi, football_data | 1 |
| `soccer-aberdeen` | Aberdeen | Aberdeen | scottishpremiership | datasportsapi, highlightly | 1 |
| `soccer-ac-milan` | AC Milan | AC Milan | seriea | football_data, highlightly | 1 |
| `soccer-ado-den-haag` | ADO Den Haag | ADO Den Haag | eredivisie | football_data, highlightly | 1 |
| `soccer-arsenal` | Arsenal | Arsenal | epl | datasportsapi, highlightly | 2 |
| `soccer-ascoli` | Ascoli | Ascoli | serieb | datasportsapi, highlightly | 1 |
| `soccer-aston-villa` | Aston Villa | Aston Villa | epl | datasportsapi, highlightly | 2 |
| `soccer-athletic-club` | Athletic Club | Athletic Club | laliga | datasportsapi, football_data, highlightly | 1 |
| `soccer-benevento` | Benevento | Benevento | serieb | datasportsapi, highlightly | 1 |
| `soccer-borussia-dortmund` | Borussia Dortmund | Borussia Dortmund | bundesliga | football_data, highlightly | 1 |
| `soccer-brentford` | Brentford | Brentford | epl | datasportsapi, highlightly | 2 |
| `soccer-burnley` | Burnley | Burnley | championship | datasportsapi, highlightly | 1 |
| `soccer-carrarese` | Carrarese | Carrarese | serieb | datasportsapi, highlightly | 1 |
| `soccer-cesena` | Cesena | Cesena | serieb | datasportsapi, highlightly | 1 |
| `soccer-crystal-palace` | Crystal Palace | Crystal Palace | epl | datasportsapi, highlightly | 2 |
| `soccer-eintracht-frankfurt` | Eintracht Frankfurt | Eintracht Frankfurt | bundesliga | datasportsapi, football_data, highlightly | 1 |
| `soccer-empoli` | Empoli | Empoli | serieb | datasportsapi, highlightly | 1 |
| `soccer-everton` | Everton | Everton | epl | datasportsapi, highlightly | 2 |
| `soccer-fc-andorra` | FC Andorra | FC Andorra | laliga2 | datasportsapi, highlightly | 1 |
| `soccer-fc-augsburg` | FC Augsburg | FC Augsburg | bundesliga | datasportsapi, football_data, highlightly | 1 |
| `soccer-fortuna-sittard` | Fortuna Sittard | Fortuna Sittard | eredivisie | football_data, highlightly | 1 |
| `soccer-frosinone` | Frosinone | Frosinone | seriea | datasportsapi, highlightly | 1 |
| `soccer-fulham` | Fulham | Fulham | epl | datasportsapi, highlightly | 1 |
| `soccer-genoa` | Genoa | Genoa | seriea | datasportsapi, highlightly | 1 |
| `soccer-go-ahead-eagles` | Go Ahead Eagles | Go Ahead Eagles | eredivisie | football_data, highlightly | 1 |
| `soccer-hannover-96` | Hannover 96 | Hannover 96 | bundesliga2 | datasportsapi, highlightly | 1 |
| `soccer-hibernian` | Hibernian | Hibernian | scottishpremiership | datasportsapi, highlightly | 1 |
| `soccer-holstein-kiel` | Holstein Kiel | Holstein Kiel | bundesliga2 | datasportsapi, highlightly | 1 |
| `soccer-hull-city` | Hull City | Hull City | epl | datasportsapi, highlightly | 2 |
| `soccer-juve-stabia` | Juve Stabia | Juve Stabia | serieb | datasportsapi, highlightly | 1 |
| `soccer-karlsruher-sc` | Karlsruher SC | Karlsruher SC | bundesliga2 | datasportsapi, highlightly | 1 |
| `soccer-kilmarnock` | Kilmarnock | Kilmarnock | scottishpremiership | datasportsapi, highlightly | 1 |
| `soccer-lazio` | Lazio | Lazio | seriea | datasportsapi, highlightly | 1 |
| `soccer-le-havre-ac` | Le Havre AC | Le Havre AC | ligue1 | football_data, highlightly | 1 |
| `soccer-manchester-city` | Manchester City | Manchester City | epl | datasportsapi, highlightly | 1 |
| `soccer-manchester-united` | Manchester United | Manchester United | epl | datasportsapi, highlightly | 2 |
| `soccer-millwall` | Millwall | Millwall | championship | datasportsapi, highlightly | 1 |
| `soccer-monza` | Monza | Monza | seriea | datasportsapi, highlightly | 1 |
| `soccer-motherwell` | Motherwell | Motherwell | scottishpremiership | datasportsapi, highlightly | 1 |
| `soccer-newcastle-united` | Newcastle United | Newcastle United | epl | datasportsapi, highlightly | 2 |
| `soccer-palermo` | Palermo | Palermo | serieb | datasportsapi, highlightly | 1 |
| `soccer-parma` | Parma | Parma | seriea | datasportsapi, highlightly | 1 |
| `soccer-real-madrid` | Real Madrid | Real Madrid | laliga | datasportsapi, highlightly | 1 |
| `soccer-sc-paderborn-07` | SC Paderborn 07 | SC Paderborn 07 | bundesliga | datasportsapi, football_data, highlightly | 1 |
| `soccer-sparta-rotterdam` | Sparta Rotterdam | Sparta Rotterdam | eredivisie | football_data, highlightly | 1 |
| `soccer-st-johnstone` | St Johnstone | St. Johnstone | scottishpremiership | datasportsapi, highlightly | 1 |
| `soccer-st-mirren` | St Mirren | St. Mirren | scottishpremiership | datasportsapi, highlightly | 1 |
| `soccer-stoke-city` | Stoke City | Stoke City | championship | datasportsapi, highlightly | 1 |
| `soccer-sunderland` | Sunderland | Sunderland | epl | datasportsapi, highlightly | 2 |
| `soccer-torino` | Torino | Torino | seriea | datasportsapi, highlightly | 1 |
| `soccer-vfb-stuttgart` | VfB Stuttgart | VfB Stuttgart | bundesliga | datasportsapi, football_data, highlightly | 1 |
| `soccer-vfl-osnabruck` | VfL Osnabruck | VfL Osnabrück | bundesliga2 | datasportsapi, highlightly | 1 |
| `soccer-virtus-entella` | Virtus Entella | Virtus Entella | serieb | datasportsapi, highlightly | 1 |
| `soccer-wrexham` | Wrexham | Wrexham | championship | datasportsapi, highlightly | 1 |

## Batch B — documented-name review tranche

| API Ninjas team ID | Observed name | Official candidate | Competition | Other providers | Fixture contexts |
|---|---|---|---|---|---:|
| `soccer-angers` | Angers | Angers SCO | ligue1 | datasportsapi, highlightly | 1 |
| `soccer-as-roma` | AS Roma | Roma | seriea | datasportsapi, football_data, highlightly | 1 |
| `soccer-atletico-madrid` | Atlético Madrid | Atlético de Madrid | laliga | datasportsapi, highlightly | 2 |
| `soccer-eibar` | Eibar | SD Eibar | laliga2 | datasportsapi, highlightly | 1 |
| `soccer-elche` | Elche | Elche CF | laliga | datasportsapi, highlightly | 1 |
| `soccer-le-mans` | Le Mans | Le Mans FC | ligue1 | datasportsapi, highlightly | 1 |
| `soccer-lorient` | Lorient | FC Lorient | ligue1 | datasportsapi, highlightly | 1 |
| `soccer-osasuna` | Osasuna | CA Osasuna | laliga | datasportsapi, highlightly | 1 |
| `soccer-paris-saint-germain` | Paris Saint-Germain | Paris Saint-Germain FC | ligue1 | datasportsapi, highlightly | 1 |
| `soccer-valencia` | Valencia | Valencia CF | laliga | datasportsapi, highlightly | 1 |

## Remaining lower-priority queue

### Batch C — single-provider, normalized exact name

| Competition | Candidates |
|---|---:|
| bundesliga | 2 |
| championship | 17 |
| epl | 7 |
| eredivisie | 4 |
| laliga | 3 |
| ligue1 | 1 |
| saudiproleague | 6 |
| scottishpremiership | 4 |
| seriea | 3 |
| serieb | 3 |
| superlig | 3 |

### Batch D — single-provider, normalized name variant

| Competition | Candidates |
|---|---:|
| bundesliga | 2 |
| bundesliga2 | 2 |
| eredivisie | 2 |
| laliga | 4 |
| laliga2 | 7 |
| ligue1 | 5 |
| primeiraliga | 4 |
| scottishpremiership | 2 |
| seriea | 1 |
| superlig | 3 |

The full provider IDs and event evidence remain in the source JSON queue. No names in C/D are approved by this summary.

## Manual decision checklist

For every candidate, a reviewer must record:
1. Exact API Ninjas native team ID and stable observed name across retained observations.
2. Exact 2026/27 competition and country/association scope.
3. Official club identity and evidence that the official fixture context belongs to that club.
4. Whether the source names are exact or a documented legal/sponsor/registered-name alias; for variants, cite the official basis rather than relying on normalization.
5. Cross-provider evidence for the same ordered fixture and exact UTC kickoff, distinguishing independent provider observations from one shared official publisher.
6. A signed/attributed reviewer decision: accepted, held, rejected, or insufficient evidence, with evidence URL and review date.

A single exact team name is not enough to assign a canonical ID. Multiple providers citing the same official schedule page do not establish independent upstream origins. Season and competition must be validated per team ID; fixture context alone does not qualify every future use.

## Guardrails

- Do not assign canonical team IDs or create provider links from this triage report.
- Keep the 77 no-candidate IDs and 12 out-of-registry MLS IDs unresolved.
- Do not fuzzy-match, infer club aliases, or use a team name as a surrogate for a native ID.
- Do not mutate raw observations, hashes, fixture IDs or source evidence.
- No canonical ingestion, source promotion, production priority changes, predictions, training, ledger writes or model changes.
- Continue offline-first. Any live request requires a separate rate-limit-safe budget and must not be used to manufacture identity evidence.

## Reproduction

The batch counts were computed from the committed queue using:
- Batch membership: `single_official_name_candidate_manual_review` only.
- Provider count: distinct provider names in each candidate's attached evidence.
- Name equality: Unicode NFKD + casefold + diacritic removal + punctuation/whitespace normalization, solely as a triage field.
- Fixture-context count: distinct `official_fixture_label` values.
- No candidate was promoted and no canonical identifier was generated.

**Disposition: 149 candidates are prioritized for manual review; 0 new identity mappings are approved by this artifact.**
