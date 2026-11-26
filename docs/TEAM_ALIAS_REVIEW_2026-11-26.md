# Season-scoped provider team-alias review — 26 November 2026

## Decision

The official-fixture review now covers **60 upcoming fixtures across 10 target competitions**. The 2026/27 register records **185 unique provider-team-name aliases**:

| Provider | Verified provider-team aliases |
|---|---:|
| DataSportsAPI | 57 |
| Highlightly | 62 |
| football-data.org | 66 |
| **Total** | **185** |

The original 30-fixture sample covered the Premier League, Championship, Bundesliga, Serie A and La Liga (78 provider observations). The expansion adds six fixtures each in 2. Bundesliga, Segunda División, Ligue 1, Scottish Premiership and Primeira Liga (60 provider observations). Across both samples, 60 unique event contexts were checked against official competition schedules for ordered home/away context and exact UTC kickoff; no kickoff conflicts were found.

The retained offline reconciliation report produced 68 conservative manual-review candidate pairs. The new official sample provides official event context for **26 candidate pairs across 21 unique fixtures**. **42 candidate pairs remain unresolved** and are not linked by this register.

Decision: VERIFIED_FOR_SEASON_SCOPED_ALIAS_REGISTER_ONLY. The evidence supports these provider-name variants only for the exact provider team IDs, competition and 2026/27 season. It does not create canonical team IDs, establish provider independence, promote source observations or make any record prediction-ready.

## Official event evidence

The first 30 event contexts and sources are in [the original official fixture audit](../data/verification/official_fixture_audit_2026-11-26.json). The additional 30 event contexts and sources are in [the expansion audit](../data/verification/official_fixture_audit_expansion_2026-11-26.json).

Official publishers across the 10 competitions:

- Premier League — [official fixture amendments](https://www.premierleague.com/en/news/4725574)
- English Football League — [referee appointments](https://www.efl.com/news/2026/november/26/referee-appointments--27-november---6-december/)
- DFL / Bundesliga — [official fixtures](https://products.bundesliga.com/fixtures)
- Lega Serie A — [official referee appointments](https://en.legaseriea.it/serie-a/news/the-referees-for-the-13th-round-x6016)
- LALIGA — [official 2026/27 schedule](https://www.laliga.com/en-GB/laliga-easports) and [Hypermotion schedule](https://www.laliga.com/donde-ver-laliga-hypermotion)
- DFB Datencenter — [2. Bundesliga Matchday 13](https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/13)
- Ligue 1 / LFP — [Matchday 12 schedule](https://ligue1.com/en/articles/l1_article_5843-programmation-tv-j12-ligue-1-2026-2027)
- Scottish Professional Football League — [Premiership fixtures](https://spfl.co.uk/league/premiership)
- Liga Portugal — [Jornada 12 schedule](https://www.ligaportugal.pt/noticias/28531/horarios-definidos-ate-a-12.a-jornada)

Each alias record retains its provider-native team ID, provider name, provider event ID, target competition, exact UTC kickoff, official fixture index, official source URL and link to the supporting fixture audit. The expanded register has 60 verified event contexts, 138 provider observations and 185 unique provider-team aliases.


## Manual candidate review

The offline reconciliation candidate generator surfaced 68 possible cross-provider name-variant pairs. Comparing both provider event IDs against the 60 official event contexts gives:

- **26 pairs** with the same official event context, across 21 unique fixtures. These are accepted only for the season-scoped alias register.
- **42 pairs** still pending official event evidence:
  - Bundesliga: 7
  - Championship: 15
  - La Liga: 6
  - Ligue 1: 1
  - Premier League: 12
  - Serie A: 1

The full pair-level classification, similarity signals, provider event IDs and official event references are in [the manual alias candidate review JSON](../data/identity/manual_alias_candidate_review_2026-11-26.json). No candidate was automatically linked or merged. The 42 pending pairs remain unlinked.

## Review rules

- Scope is exactly 2026/27 and the listed competition/provider team IDs.
- Exact ordered home/away context and exact UTC kickoff remain mandatory.
- An event may have one or more provider observations; official fixture corroboration does not require multiple providers.
- The register is evidence data only; the reconciliation engine does not consume it yet (engine_consumption: NOT_YET_IMPLEMENTED).
- It is not a fuzzy-matching rule and must not be generalized to other provider IDs, seasons or competitions.
- Raw source rows and hashes remain unchanged.
- Official fixture agreement does not establish independent provider upstream lineage.
- No canonical team IDs, automatic alias linking, prediction readiness or source promotion is authorized.
- The 42 unreviewed candidate pairs remain unlinked.

## Evidence basis

Both samples were selected from the retained region-qualified provider artifact generated at 2026-11-26T18:45:33.249062Z: [GitHub Actions run #45877780398](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45877780398), artifact ID 15145726727. The expansion audit records its artifact SHA-256, provider-native IDs, raw response manifest, source URLs, retrieval timestamps and response hashes. No new provider calls were made for this alias-register expansion.

Machine-readable register: [data/identity/team_aliases_2026-27.json](../data/identity/team_aliases_2026-27.json).
