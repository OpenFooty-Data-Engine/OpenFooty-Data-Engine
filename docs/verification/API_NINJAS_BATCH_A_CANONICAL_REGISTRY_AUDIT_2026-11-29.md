# API Ninjas Batch A — canonical registry and retained-artifact audit

**Review date:** 29 November 2026  
**Disposition:** offline evidence review only; no API Ninjas identity links approved.

## Executive findings

- The latest successful natural **Collect Football Data** run is #46219666784 (29 Nov 2026, 03:17:33 UTC; commit `ed93a14cdff2eaa5c273f6d608fed216520a5504`). Its unexpired canonical CSV artifact is #15293800014, `openfooty-csv-46219666784`, GitHub artifact digest `sha256:06074761efd9c22bd2f5d5779460e55372bdc41d21966b2983daa51d3a9938f0`.
- The snapshot contains 156 unique team rows and 2,916 fixtures across eight 2026/27 competitions. Its promotion report says `validated=true`, `promotion_authorized=true`, and `write_performed=true` for 3,529 records from source `openfootball`.
- The canonical `teams.csv` contains 34 unique candidate team-name matches for Batch A when common club suffixes are stripped for triage, and each of those 34 teams participates in fixtures in the matching 2026/27 canonical competition.
- Nineteen Batch A teams are outside the eight-competition canonical snapshot. One additional Serie A candidate, API Ninjas `soccer-parma`, is held because the API/official candidate name `Parma` does not match the canonical name `Parma Calcio 1913` under the conservative normalizer.
- These are **candidate crosswalks only**. No canonical links have been approved or written.

## Retained inputs and integrity

| Input | Run / artifact | Retained evidence |
|---|---|---|
| API Ninjas three-date trial | Run #46052427098; artifact #15224309620 | 119 fixture observations, 238 provider team IDs, 21 queried competition codes; artifact digest `sha256:0f9d4e71291df3b7b82f0ff37e187ea55d6f66b4dc30a2ce945c0cf0d4ffe3f6` |
| Canonical OpenFootball snapshot | Run #46219666784; artifact #15293800014 | 156 teams, 2,916 fixtures, eight competitions; artifact digest above |
| API Ninjas identity queue | `data/verification/api_ninjas_team_identity_queue_2026-11-27.json` | 238 IDs assessed; 149 single-name candidates; no canonical IDs assigned |
| Season alias register | `data/identity/team_aliases_2026-27.json` | Official event and team-name context; no canonical team ID fields |

The OpenFootball run was a natural scheduled collection and completed successfully. The two-day fixture snapshot comparison reports 2,916 unchanged fixture identities and no source-payload hash changes. The artifact is therefore a fresh retrieval of an unchanged source snapshot, not evidence that the source itself updated its fixture data.

The API Ninjas trial artifact is retained historical evidence. It is not a reason to spend more provider quota.

## What the current canonical IDs represent

The canonical snapshot's team IDs have the form `openfootball:team:<20-hex-digest>`. In `src/openfooty/adapters/openfootball.py`, `_stable_id` computes the digest from the country and exact source team name (case-folded). This is deterministic for the same country/name pair, but it is not a provider-neutral global identity: spelling, suffix, language or source-name changes can produce a different ID.

The artifact includes `teams.csv` and `fixtures.csv`, but no populated `team_aliases.csv`. The CSV schema defines a team-alias dataset, yet the current snapshot does not provide an active provider-to-canonical alias table. The separate 2026/27 official-event alias register also contains no canonical ID fields. The canonical team IDs are consequently usable as current OpenFootball dataset keys, but not yet as a proven universal cross-provider identity registry.

## Batch A candidate-to-canonical review

Method: match the 54 Batch A API Ninjas team names to a unique canonical team row after conservative Unicode/punctuation normalization and removal of common club suffixes (for example, FC, CF, AFC, CFC, Calcio). Then verify that the canonical team ID appears in fixtures for the corresponding 2026/27 competition. This normalization is only a review aid; it does not create an alias or approve identity.

| API Ninjas team ID | API Ninjas / official candidate name | Canonical team name | Current canonical team ID | Fixture rows in target competition |
|---|---|---|---|---:|
| `soccer-1-fc-union-berlin` | 1. FC Union Berlin | 1. FC Union Berlin | `openfootball:team:457e07ce7bd09b8a83d7` | 34 |
| `soccer-ac-milan` | AC Milan | AC Milan | `openfootball:team:4b50fdf8387eb6e7fdcf` | 38 |
| `soccer-ado-den-haag` | ADO Den Haag | ADO Den Haag | `openfootball:team:0e42665e071308228307` | 34 |
| `soccer-arsenal` | Arsenal | Arsenal FC | `openfootball:team:2e356f0a570e31c267c9` | 38 |
| `soccer-aston-villa` | Aston Villa | Aston Villa FC | `openfootball:team:169d765d1864c979874a` | 38 |
| `soccer-athletic-club` | Athletic Club | Athletic Club | `openfootball:team:2dc7bb9a10de18c3c24d` | 38 |
| `soccer-borussia-dortmund` | Borussia Dortmund | Borussia Dortmund | `openfootball:team:7c9a4ce79a5c17c6875a` | 34 |
| `soccer-brentford` | Brentford | Brentford FC | `openfootball:team:593dc223d1f0a37035ac` | 38 |
| `soccer-burnley` | Burnley | Burnley FC | `openfootball:team:cff7045f88f32161e6c2` | 46 |
| `soccer-crystal-palace` | Crystal Palace | Crystal Palace FC | `openfootball:team:b5a550c92bcddb432bac` | 38 |
| `soccer-eintracht-frankfurt` | Eintracht Frankfurt | Eintracht Frankfurt | `openfootball:team:731a769d7692b18913d0` | 34 |
| `soccer-everton` | Everton | Everton FC | `openfootball:team:47aff2df473970acf64a` | 38 |
| `soccer-fc-augsburg` | FC Augsburg | FC Augsburg | `openfootball:team:95240c78da5f0994ecde` | 34 |
| `soccer-fortuna-sittard` | Fortuna Sittard | Fortuna Sittard | `openfootball:team:77d64ab7ae07d087559d` | 34 |
| `soccer-frosinone` | Frosinone | Frosinone Calcio | `openfootball:team:f131a9b26d57679c2b3d` | 38 |
| `soccer-fulham` | Fulham | Fulham FC | `openfootball:team:84513473ccb99fed5612` | 38 |
| `soccer-genoa` | Genoa | Genoa CFC | `openfootball:team:88aeaaf92e5519be7f06` | 38 |
| `soccer-go-ahead-eagles` | Go Ahead Eagles | Go Ahead Eagles | `openfootball:team:3fe1f46e119cd4eefd4d` | 34 |
| `soccer-hull-city` | Hull City | Hull City AFC | `openfootball:team:75555985c8e83f91e4da` | 38 |
| `soccer-lazio` | Lazio | SS Lazio | `openfootball:team:b32c7b8bba71b0c1e7b6` | 38 |
| `soccer-le-havre-ac` | Le Havre AC | Le Havre AC | `openfootball:team:a920e5ffc39a114fcf6e` | 34 |
| `soccer-manchester-city` | Manchester City | Manchester City FC | `openfootball:team:8387ad2886b76515bc7d` | 38 |
| `soccer-manchester-united` | Manchester United | Manchester United FC | `openfootball:team:782f154be71e898d0d24` | 38 |
| `soccer-millwall` | Millwall | Millwall FC | `openfootball:team:67f7ab89a959c41c3f4d` | 46 |
| `soccer-monza` | Monza | AC Monza | `openfootball:team:23791f4416cd9d5eebc0` | 38 |
| `soccer-newcastle-united` | Newcastle United | Newcastle United FC | `openfootball:team:dadf4aefc41ef1ccc837` | 38 |
| `soccer-real-madrid` | Real Madrid | Real Madrid CF | `openfootball:team:333aa0a5226758deabd3` | 38 |
| `soccer-sc-paderborn-07` | SC Paderborn 07 | SC Paderborn 07 | `openfootball:team:17ba6980ea1fdf79cf0a` | 34 |
| `soccer-sparta-rotterdam` | Sparta Rotterdam | Sparta Rotterdam | `openfootball:team:93905a104e87cacb52c7` | 34 |
| `soccer-stoke-city` | Stoke City | Stoke City FC | `openfootball:team:05e131197c0757d10ec0` | 46 |
| `soccer-sunderland` | Sunderland | Sunderland AFC | `openfootball:team:e9e8e45e4e5c58df5d36` | 38 |
| `soccer-torino` | Torino | Torino FC | `openfootball:team:c5eb8a2d519144a5899a` | 38 |
| `soccer-vfb-stuttgart` | VfB Stuttgart | VfB Stuttgart | `openfootball:team:154f4cef97befea7c433` | 34 |
| `soccer-wrexham` | Wrexham | Wrexham AFC | `openfootball:team:40b7624c10005ee6dbfd` | 46 |

The remaining 19 candidates are not absent from football generally; their competitions are absent from this canonical snapshot:

| Competition | Batch A IDs | Team IDs |
|---|---:|---|
| 2. Bundesliga | 4 | Hannover 96, Holstein Kiel, Karlsruher SC, VfL Osnabrück |
| Serie B | 8 | Ascoli, Benevento, Carrarese, Cesena, Empoli, Juve Stabia, Palermo, Virtus Entella |
| Scottish Premiership | 6 | Aberdeen, Hibernian, Kilmarnock, Motherwell, St Johnstone, St Mirren |
| LaLiga 2 | 1 | FC Andorra |

The one in-scope name variant still held is `soccer-parma`: the API Ninjas/official-event candidate is `Parma`, while the canonical dataset has `Parma Calcio 1913`. Do not convert this into an alias automatically.

## Fixture-level comparison using retained observations

A separate offline comparison used the 119 API Ninjas fixture observations against the 2,916 canonical fixtures:

| Measure | Result |
|---|---:|
| API Ninjas observations in the eight shared competitions | 70 |
| Ordered home/away pairings matched after conservative team-name normalization | 31 |
| Matched pairings also matching local date and local clock | 20 |
| Matched pairings with same local date but different local clock | 2 |
| Matched pairings with a different local date | 9 |
| Observations where at least one team name did not resolve under the conservative normalizer | 39 |

For this diagnostic only, API Ninjas UTC kickoffs were converted to the competition's IANA timezone and compared with OpenFootball's local date/time fields. OpenFootball's `kickoff_timezone` is blank, so this is **not** independent UTC verification. The nine date differences require official schedule adjudication; they must not automatically be labelled API Ninjas errors or OpenFootball reschedules. The 39 unresolved names are missing alias evidence under this bounded normalizer, not proven team-identity mismatches.

## Natural API Ninjas daily snapshot

The separate 20-competition API Ninjas workflow is scheduled at 07:35 UTC and remains quarantine-only. The natural daily run/artifact for 29 November was not independently retrievable from the current run/artifact listing during this review. Do not manually dispatch it to manufacture natural-run evidence. If its artifact becomes available, inspect request count, competition coverage, fixture IDs, raw hashes, team IDs, kickoff values and status; then compare with the retained baseline. A new provider call is not authorized by this offline audit.

## Decisions and next engineering steps

1. Keep all 54 Batch A candidates in manual review; do not create provider links from the table above.
2. Treat the 34 current OpenFootball IDs as **candidate targets only**, with an evidence-backed decision required for every provider-team ID.
3. Hold Parma pending explicit alias evidence; keep the 19 out-of-scope candidates unresolved until their competitions have an authoritative canonical team register.
4. Build a project-owned, provider-neutral canonical team registry with durable IDs, competition/season scope, country/association, gender/age scope, canonical names and explicit aliases. Keep provider-native IDs in a separate source-specific crosswalk.
5. Do not assume OpenFootball's name-derived hash is a universal entity ID. A rename or alternate spelling can produce a different hash.
6. Keep the API Ninjas daily snapshot and any future repeated-ID verification in quarantine until lifecycle, exact season scope, identity, official results and freshness gates pass.

## Guardrails

No API Ninjas requests were made. No raw observation, canonical CSV, provider link, alias register, source priority, production workflow, prediction input, training dataset, ledger entry or model setting was changed.
