# API Ninjas Batch A — evidence-level identity assessment

**Review date:** 29 November 2026  
**Decision:** Candidate evidence is internally consistent for manual review; no canonical identity mappings approved.

## Scope and method

Offline assessment of Batch A from `data/verification/api_ninjas_team_identity_queue_2026-11-27.json`. Batch A is defined as candidate rows with normalized exact equality between the API Ninjas observed team name and the single official-name candidate, plus evidence from at least two other providers.

Name normalization is used only to reproduce the already-defined triage cohort. The assessment does not infer aliases, canonical IDs, upstream independence or provider-ID continuity.

## Findings

| Measure | Result |
|---|---:|
| Batch A API Ninjas team IDs | 54 |
| Candidates with two other providers represented | 49 |
| Candidates with three other providers represented | 5 |
| Provider evidence occurrences | 113 |
| DataSportsAPI represented | 47 |
| Highlightly represented | 53 |
| football-data.org represented | 13 |
| More than one official fixture context | 9 |
| API Ninjas observations per candidate in this queue | 1 for all 54 |
| Single official publisher per candidate | Yes, all |
| Distinct other-provider native IDs represented | Yes, one per provider in each candidate |

The evidence labels comprise 51 candidates carrying `same_event_and_exact_utc_kickoff` and 12 carrying `same_ordered_event_and_exact_utc_kickoff`; nine candidates carry both labels because their evidence spans multiple official fixture contexts. The union is 54 candidates, not 63.

Competition distribution:

| Competition code | Batch A IDs |
|---|---:|
| bundesliga | 6 |
| bundesliga2 | 4 |
| championship | 4 |
| epl | 11 |
| eredivisie | 4 |
| laliga | 2 |
| laliga2 | 1 |
| ligue1 | 1 |
| scottishpremiership | 6 |
| seriea | 7 |
| serieb | 8 |

## Candidate register

| API Ninjas team ID | Observed name | Competition | Other providers | Official fixture contexts |
|---|---|---|---|---:|
| `soccer-1-fc-union-berlin` | 1. FC Union Berlin | bundesliga | datasportsapi, football_data | 1 |
| `soccer-aberdeen` | Aberdeen | scottishpremiership | datasportsapi, highlightly | 1 |
| `soccer-ac-milan` | AC Milan | seriea | highlightly, football_data | 1 |
| `soccer-ado-den-haag` | ADO Den Haag | eredivisie | football_data, highlightly | 1 |
| `soccer-arsenal` | Arsenal | epl | datasportsapi, highlightly | 2 |
| `soccer-ascoli` | Ascoli | serieb | datasportsapi, highlightly | 1 |
| `soccer-aston-villa` | Aston Villa | epl | datasportsapi, highlightly | 2 |
| `soccer-athletic-club` | Athletic Club | laliga | datasportsapi, highlightly, football_data | 1 |
| `soccer-benevento` | Benevento | serieb | datasportsapi, highlightly | 1 |
| `soccer-borussia-dortmund` | Borussia Dortmund | bundesliga | highlightly, football_data | 1 |
| `soccer-brentford` | Brentford | epl | datasportsapi, highlightly | 2 |
| `soccer-burnley` | Burnley | championship | datasportsapi, highlightly | 1 |
| `soccer-carrarese` | Carrarese | serieb | datasportsapi, highlightly | 1 |
| `soccer-cesena` | Cesena | serieb | datasportsapi, highlightly | 1 |
| `soccer-crystal-palace` | Crystal Palace | epl | datasportsapi, highlightly | 2 |
| `soccer-eintracht-frankfurt` | Eintracht Frankfurt | bundesliga | datasportsapi, highlightly, football_data | 1 |
| `soccer-empoli` | Empoli | serieb | datasportsapi, highlightly | 1 |
| `soccer-everton` | Everton | epl | datasportsapi, highlightly | 2 |
| `soccer-fc-andorra` | FC Andorra | laliga2 | datasportsapi, highlightly | 1 |
| `soccer-fc-augsburg` | FC Augsburg | bundesliga | datasportsapi, football_data, highlightly | 1 |
| `soccer-fortuna-sittard` | Fortuna Sittard | eredivisie | highlightly, football_data | 1 |
| `soccer-frosinone` | Frosinone | seriea | datasportsapi, highlightly | 1 |
| `soccer-fulham` | Fulham | epl | datasportsapi, highlightly | 1 |
| `soccer-genoa` | Genoa | seriea | datasportsapi, highlightly | 1 |
| `soccer-go-ahead-eagles` | Go Ahead Eagles | eredivisie | highlightly, football_data | 1 |
| `soccer-hannover-96` | Hannover 96 | bundesliga2 | datasportsapi, highlightly | 1 |
| `soccer-hibernian` | Hibernian | scottishpremiership | datasportsapi, highlightly | 1 |
| `soccer-holstein-kiel` | Holstein Kiel | bundesliga2 | datasportsapi, highlightly | 1 |
| `soccer-hull-city` | Hull City | epl | datasportsapi, highlightly | 2 |
| `soccer-juve-stabia` | Juve Stabia | serieb | datasportsapi, highlightly | 1 |
| `soccer-karlsruher-sc` | Karlsruher SC | bundesliga2 | datasportsapi, highlightly | 1 |
| `soccer-kilmarnock` | Kilmarnock | scottishpremiership | datasportsapi, highlightly | 1 |
| `soccer-lazio` | Lazio | seriea | datasportsapi, highlightly | 1 |
| `soccer-le-havre-ac` | Le Havre AC | ligue1 | highlightly, football_data | 1 |
| `soccer-manchester-city` | Manchester City | epl | datasportsapi, highlightly | 1 |
| `soccer-manchester-united` | Manchester United | epl | datasportsapi, highlightly | 2 |
| `soccer-millwall` | Millwall | championship | datasportsapi, highlightly | 1 |
| `soccer-monza` | Monza | seriea | datasportsapi, highlightly | 1 |
| `soccer-motherwell` | Motherwell | scottishpremiership | datasportsapi, highlightly | 1 |
| `soccer-newcastle-united` | Newcastle United | epl | datasportsapi, highlightly | 2 |
| `soccer-palermo` | Palermo | serieb | datasportsapi, highlightly | 1 |
| `soccer-parma` | Parma | seriea | datasportsapi, highlightly | 1 |
| `soccer-real-madrid` | Real Madrid | laliga | datasportsapi, highlightly | 1 |
| `soccer-sc-paderborn-07` | SC Paderborn 07 | bundesliga | datasportsapi, highlightly, football_data | 1 |
| `soccer-sparta-rotterdam` | Sparta Rotterdam | eredivisie | highlightly, football_data | 1 |
| `soccer-st-johnstone` | St Johnstone | scottishpremiership | datasportsapi, highlightly | 1 |
| `soccer-st-mirren` | St Mirren | scottishpremiership | datasportsapi, highlightly | 1 |
| `soccer-stoke-city` | Stoke City | championship | datasportsapi, highlightly | 1 |
| `soccer-sunderland` | Sunderland | epl | datasportsapi, highlightly | 2 |
| `soccer-torino` | Torino | seriea | datasportsapi, highlightly | 1 |
| `soccer-vfb-stuttgart` | VfB Stuttgart | bundesliga | datasportsapi, highlightly, football_data | 1 |
| `soccer-vfl-osnabruck` | VfL Osnabruck | bundesliga2 | datasportsapi, highlightly | 1 |
| `soccer-virtus-entella` | Virtus Entella | serieb | datasportsapi, highlightly | 1 |
| `soccer-wrexham` | Wrexham | championship | datasportsapi, highlightly | 1 |

## Critical limitations

1. **No API Ninjas ID continuity test.** Each of the 54 API Ninjas IDs has only one observation in this retained queue. The extra fixture contexts for nine candidates are attached evidence from the other providers and official schedules; they do not show that API Ninjas reused its own team ID consistently across multiple API Ninjas fixtures.
2. **No independent-upstream proof.** Every candidate's attached official evidence resolves to one official publisher. Multiple providers agreeing with the same official fixture is useful corroboration of the pairing, but does not prove the providers have independent upstream data origins.
3. **No canonical target mapping in the queue.** The candidate queue stores no canonical team IDs. The season alias register records official-event contexts but explicitly does not assign canonical team IDs. A provider-to-canonical link cannot be safely created from these files.
4. **Season scope is event-context evidence, not full roster membership.** The evidence supports a named club in a 2026/27 fixture in the stated competition. It does not prove all competition membership, reserve/youth-team exclusion, or season-long team-ID stability.
5. **No repeated API Ninjas native-ID observations.** Stable naming and a single source-native ID value in this snapshot are not a longitudinal continuity test.

## Decision by candidate

- All 54 remain `candidate_supported_for_manual_review`.
- None is `approved_for_canonical_link`.
- No team crosswalk or canonical ID is generated.
- Batch A can be treated as the first priority for targeted repeated-ID verification, followed by Batch B.
- A later approval requires an authoritative canonical team target, exact competition and season scope, repeated API Ninjas observations of the same native team ID in distinct fixture contexts, and an explicit reviewer decision. Provider lineage should remain `unknown` until separately established.

## Guardrails

No API requests were made. No raw observations, hashes, fixture IDs, canonical tables, provider links, source priorities, prediction inputs, training data, ledger records or model settings were changed.
