# Season-scoped provider team-alias review — 26 November 2026

## Decision

Five fixture contexts have now been checked against official competition-publisher schedules. Seven provider-specific team-name variants are recorded in `data/identity/team_aliases_2026-27.json`.

**Decision: `VERIFIED_FOR_SEASON_SCOPED_ALIAS_REGISTER_ONLY`.** The evidence supports these exact provider-team-name variants for the 2026/27 season and the listed competition/event contexts. It does not create canonical team IDs, promote fixture observations, establish provider independence, or make any record prediction-ready.

The alias register is evidence data only. The current exact reconciliation engine does not consume it yet (`engine_consumption: NOT_YET_IMPLEMENTED`). A separate tested implementation change is required before any alias affects future reconciliation.

## Verified event contexts

| Competition | Fixture | Exact UTC kickoff | Official evidence |
|---|---|---:|---|
| Premier League | Brighton v Newcastle United | 2026-11-29 14:05 | [Premier League fixture amendments](https://www.premierleague.com/en/news/4725574) |
| Bundesliga | SV Werder Bremen v Borussia Mönchengladbach | 2026-11-27 19:30 | [Bundesliga match page](https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/11/sv-werder-bremen-vs-borussia-moenchengladbach/liveticker/) |
| Championship | Southampton v Middlesbrough | 2026-11-27 20:00 | [EFL referee appointments](https://www.efl.com/news/2026/november/26/referee-appointments--27-november---6-december/) |
| La Liga | Real Madrid v Deportivo Alavés | 2026-11-28 20:00 | [LALIGA official schedule](https://www.laliga.com/iframes/external-consumer-broadcast) |
| La Liga | Málaga CF v Athletic Club | 2026-11-28 15:15 | [LALIGA official schedule](https://www.laliga.com/iframes/external-consumer-broadcast) |

Official local kickoff times were converted using the stated timezone: GMT for England and CET (UTC+1) for Germany/Spain. Each event time matches the retained provider observations exactly in UTC.

## Accepted provider-name variants

| Competition | Provider | Provider team name | Provider team ID | Register display name |
|---|---|---|---:|---|
| Premier League | football-data.org | Brighton & Hove Albion FC | 397 | Brighton & Hove Albion |
| Premier League | football-data.org | Newcastle United FC | 67 | Newcastle United |
| Bundesliga | Highlightly | Werder Bremen | 138646 | SV Werder Bremen |
| Championship | football-data.org | Southampton FC | 340 | Southampton |
| Championship | football-data.org | Middlesbrough FC | 343 | Middlesbrough |
| La Liga | football-data.org | Real Madrid CF | 86 | Real Madrid |
| La Liga | Highlightly | Malaga | 456069 | Málaga CF |

The machine-readable register also preserves provider competition IDs, provider event IDs, native team IDs, all observed names, target season, exact kickoff, official URL and event-context notes.

## Review rules

- Scope is exactly 2026/27 and the listed competition/provider team IDs.
- Exact UTC kickoff and ordered home/away context remain mandatory.
- The register is not a fuzzy-matching rule and must not be generalized to other provider IDs, seasons or competitions.
- Raw source rows and hashes remain unchanged.
- A provider's official fixture agreement does not establish independent upstream data lineage.
- No prediction, canonical ingestion or source promotion is authorized by this review.

## Evidence basis

The candidate pairs came from the 26 November broad qualification artifact generated at 18:45:33 UTC. The artifact contained 268 valid future target observations and produced 68 conservative alias-review candidate pairs. This review selected five exact-kickoff event contexts with high name similarity and verified each against an official competition source. The later 18:49 integrated run was quota-limited and is not used to infer provider disagreement or invalidate this broader snapshot.

Machine-readable evidence: [`data/identity/team_aliases_2026-27.json`](../data/identity/team_aliases_2026-27.json).
