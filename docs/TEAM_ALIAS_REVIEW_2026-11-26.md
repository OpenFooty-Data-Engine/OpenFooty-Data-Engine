# Season-scoped provider team-alias review — 26 November 2026

## Decision

The 2026/27 season-scoped register now covers **96 official event contexts across 16 active target competitions**, with **281 unique provider-team aliases**.

| Provider | Verified provider-team aliases |
|---|---:|
| DataSportsAPI | 117 |
| Highlightly | 86 |
| football-data.org | 78 |
| **Total** | **281** |

The register retains **187 provider observations**. The four official fixture audit files contain 186 observations; the register also preserves one legacy provider observation from the earlier five-event review.

The 96 event contexts comprise:
- Original official sample: 30 fixtures across five competitions.
- Second sample: 30 fixtures across five additional competitions.
- Third sample: 30 fixtures across five additional competitions.
- Türkiye Süper Lig supplement: six fixtures.

The 16 covered competitions are Premier League, Championship, Bundesliga, Serie A, La Liga, 2. Bundesliga, Segunda División, Ligue 1, Scottish Premiership, Primeira Liga, Serie B, UEFA Europa League, UEFA Conference League, Eredivisie, Saudi Pro League and Süper Lig (Türkiye).

## Manual candidate review

The offline reconciliation candidate generator surfaced 68 possible cross-provider name-variant pairs. The review was reassessed on 27 November against the expanded 96-event official register. A pair is confirmed only when both provider-native event IDs appear in the same official event context, with the same target competition and exact UTC kickoff.

- **51 pairs** have matching official context, across 37 unique fixture contexts. These are accepted only for the season-scoped alias register.
- **17 pairs** still lack matching official event evidence:
  - Bundesliga: 1
  - Championship: 9
  - La Liga: 1
  - Ligue 1: 1
  - Premier League: 4
  - Serie A: 1

The 25 newly confirmed pairs were not newly collected. They were already represented in the four official fixture audits and the 96-event alias register; the earlier candidate-review summary had not been refreshed after those audit expansions. No additional provider requests were made.

The full pair-level classification, similarity signals, provider event IDs, official event indexes and source URLs are in [the manual alias candidate review JSON](../data/identity/manual_alias_candidate_review_2026-11-26.json). No candidate was automatically linked or merged. The 17 pending pairs remain unlinked.
## Official event evidence

The register's event indexes point to four immutable audit records:

1. [Original official fixture audit](../data/verification/official_fixture_audit_2026-11-26.json) — Premier League, Championship, Bundesliga, Serie A and La Liga.
2. [Official fixture audit expansion](../data/verification/official_fixture_audit_expansion_2026-11-26.json) — 2. Bundesliga, Segunda División, Ligue 1, Scottish Premiership and Primeira Liga.
3. [Official fixture audit expansion 2](../data/verification/official_fixture_audit_expansion_2_2026-11-26.json) — Serie B, UEFA Europa League, UEFA Conference League, Eredivisie and Saudi Pro League.
4. [Türkiye Süper Lig official fixture audit](../data/verification/official_fixture_audit_turkey_2026-11-26.json) — six TFF Matchweek 13 fixtures.

Official publishers include:
- [Premier League](https://www.premierleague.com/en/news/4725574) and [EFL](https://www.efl.com/news/2026/november/26/referee-appointments--27-november---6-december/)
- [DFL / Bundesliga](https://products.bundesliga.com/fixtures) and [DFB Datencenter](https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/13)
- [Lega Serie A](https://en.legaseriea.it/serie-a/news/the-referees-for-the-13th-round-x6016) and [Lega B](https://www.legab.it/seriebkt/calendario)
- [LALIGA](https://www.laliga.com/en-GB/laliga-easports) and [LALIGA Hypermotion](https://www.laliga.com/donde-ver-laliga-hypermotion)
- [Ligue 1 / LFP](https://ligue1.com/en/articles/l1_article_5843-programmation-tv-j12-ligue-1-2026-2027)
- [SPFL](https://spfl.co.uk/league/premiership) and [Liga Portugal](https://www.ligaportugal.pt/noticias/28531/horarios-definidos-ate-a-12.a-jornada)
- [UEFA Europa League](https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-uefa-europa-league-all-the-league-phase-fixtures-and-re/) and [UEFA Conference League](https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--2026-27-conference-league-all-the-league-phase-fixtures/)
- [KNVB](https://www.knvb.nl/competities/eredivisie/programma), [Saudi Pro League](https://www.spl.com.sa/en/fixtures-results) and [TFF](https://www.tff.org/default.aspx?ftxtID=2966&pageID=600)

## Region-qualified scope

The register now stores an explicit region for every competition. In particular, Süper Lig is scoped to Türkiye and is not conflated with similarly named amateur or lower-division competitions. UEFA competitions are scoped to Europe; the domestic leagues retain their respective country/region.

Each alias record retains provider-native team ID, provider name, provider event ID, target competition, region, exact UTC kickoff, official fixture index, official source URL and supporting audit path.

## Review rules and limits

- Scope is exactly the 2026/27 season and the listed competition/provider team IDs.
- Exact ordered home/away context and exact UTC kickoff remain mandatory.
- A fixture may have one or more provider observations; official fixture corroboration does not require multiple providers.
- The register is evidence data only; the reconciliation engine does not consume it yet (engine_consumption: NOT_YET_IMPLEMENTED).
- It is not a fuzzy-matching rule and must not be generalized to other provider IDs, seasons or competitions.
- Raw source rows and hashes remain unchanged.
- Official fixture agreement does not establish independent provider upstream lineage.
- No canonical team IDs, automatic alias linking, prediction readiness or source promotion is authorized.
- The 42 unreviewed candidate pairs remain unlinked.

## Capture-window status

The official activity review accounts for all 20 target competitions. Sixteen had fixtures in the retained seven-day window; four did not: Ligue 2, UEFA Champions League, FIFA World Cup and Africa Cup of Nations. See [the remaining target-competition activity review](REMAINING_TARGET_COMPETITION_ACTIVITY_2026-11-26.md).

## Evidence basis

All fixture audits use the retained region-qualified provider artifact generated at 2026-11-26T18:45:33.249062Z: [GitHub Actions run #45877780398](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45877780398), artifact ID 15145726727. The JSON audits preserve the artifact SHA-256, provider-native IDs, raw response manifests, source URLs, retrieval timestamps and response hashes. No new provider calls were made for this alias-register expansion.

Machine-readable register: [data/identity/team_aliases_2026-27.json](../data/identity/team_aliases_2026-27.json).
