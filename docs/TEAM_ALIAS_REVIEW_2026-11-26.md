# Season-scoped provider team-alias review — 26 November 2026

## Decision

The official-fixture review has been expanded to **30 upcoming fixtures across five competitions**. The machine-readable 2026/27 register now records **65 unique provider-team-name aliases**:

| Provider | Verified provider-team aliases |
|---|---:|
| DataSportsAPI | 9 |
| Highlightly | 14 |
| football-data.org | 42 |
| **Total** | **65** |

The 30 event contexts comprise six fixtures each in the Premier League, Championship, Bundesliga, Serie A and La Liga. Each was checked against an official competition schedule for ordered home/away context and exact UTC kickoff. The underlying fixture audit records 78 observations; the alias register also retains one additional provider observation from the earlier five-event review.

**Decision: `VERIFIED_FOR_SEASON_SCOPED_ALIAS_REGISTER_ONLY`.** The evidence supports these provider-name variants only for the exact provider team IDs, competition and 2026/27 season. It does not create canonical team IDs, establish provider independence, promote source observations or make any record prediction-ready.

## Official event evidence

The 30 event contexts and official schedule sources are recorded in [the official fixture corroboration audit](../data/verification/official_fixture_audit_2026-11-26.json). The official publishers are:

- Premier League — [official fixture amendments](https://www.premierleague.com/en/news/4725574)
- English Football League — [referee appointments](https://www.efl.com/news/2026/november/26/referee-appointments--27-november---6-december/)
- DFL / Bundesliga — [official fixtures](https://products.bundesliga.com/fixtures)
- Lega Serie A — [official referee appointments](https://en.legaseriea.it/serie-a/news/the-referees-for-the-13th-round-x6016)
- LALIGA — [official 2026/27 schedule](https://www.laliga.com/en-GB/laliga-easports)

Each alias record retains its provider-native team ID, provider name, provider event ID, target competition, exact UTC kickoff, official fixture index, official source URL and link to the fixture audit.

## Review rules

- Scope is exactly 2026/27 and the listed competition/provider team IDs.
- Exact ordered home/away context and exact UTC kickoff remain mandatory.
- The register is evidence data only; the reconciliation engine does not consume it yet (`engine_consumption: NOT_YET_IMPLEMENTED`).
- It is not a fuzzy-matching rule and must not be generalized to other provider IDs, seasons or competitions.
- Raw source rows and hashes remain unchanged.
- Official fixture agreement does not establish independent provider upstream lineage.
- No canonical team IDs, automatic alias linking, prediction readiness or source promotion is authorized.

## Evidence basis

The 30-event sample was selected from the retained region-qualified provider artifact generated at `2026-11-26T18:45:33.249062Z`: [GitHub Actions run #45877780398](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45877780398), artifact ID `15145726727`. The sample audit contains 30 unique fixtures, 78 provider observations and zero exact-kickoff conflicts. It is not a census of all 20 target competitions.

Machine-readable register: [`data/identity/team_aliases_2026-27.json`](../data/identity/team_aliases_2026-27.json).
