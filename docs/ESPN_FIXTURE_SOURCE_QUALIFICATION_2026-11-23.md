# ESPN public scoreboard — Layer 4 fixture source qualification

**Review date:** 23 November 2026  
**Decision:** retain for competition-scoped quarantine collection in Premier League, Ligue 1 and Primeira Liga only.

## Accuracy checks

The public scoreboard endpoint was queried for individual dates and compared with official league schedules. Each event was matched by ordered home/away identity and the UTC kickoff was compared with the official published time after applying the official competition timezone.

| Competition | Sample | Team pairings | Kickoff date/time | Result |
|---|---:|---:|---:|---|
| Premier League, Matchweek 12 | 10 | 10/10 | 10/10 | PASS |
| Ligue 1, Matchday 12 | 5 | 5/5 | 5/5 | PASS |
| Primeira Liga, Matchday 12 | 4 | 4/4 | 4/4 | PASS |
| **Total** | **19** | **19/19** | **19/19** | **PASS** |

### Premier League

The API returned ten fixtures across 27–29 November. All ten ordered pairings and all published GMT kickoff times matched the Premier League's official November fixture amendment notice.

Official schedule: https://www.premierleague.com/en/news/4725574

### Ligue 1

Five 28 November fixtures were checked. All five ordered pairings and kickoff instants matched the Ligue 1 official Matchday 12 TV schedule: Angers–Lens, PSG–Lorient, Le Mans–Lille, Le Havre–Strasbourg and Nice–Troyes.

Official schedule: https://ligue1.com/en/articles/l1_article_5843-programmation-tv-j12-ligue-1-2026-2027

### Primeira Liga

Four 28 November fixtures were checked. All four ordered pairings and published kickoff times matched Liga Portugal's official Matchday 12 scheduling circular: Arouca–Rio Ave, Moreirense–Santa Clara, Académico–Alverca and Vitória Guimarães–Estrela Amadora.

Official schedule: https://ligaportugal.pt/backoffice/assets/Comunicado_Oficial_n_58_Marcacao_de_jogos_das_Jornadas_6_a_12_da_Liga_Portugal_Betclic_85394259b8.pdf

## Status-field check

A separate Premier League scoreboard sample for 21 November returned seven events with `STATUS_FULL_TIME`, `state=post`, and `completed=true`. The 19 upcoming events returned `STATUS_SCHEDULED`, `state=pre`, and `completed=false`.

This demonstrates observed scheduled and completed states. It does **not** yet validate postponed, cancelled, suspended or delayed states. The adapter preserves the raw status type and maps unrecognized values to `unknown`.

## Competition scope decisions

- **Enabled for quarantine:** Premier League (`eng.1`), Ligue 1 (`fra.1`), Primeira Liga (`por.1`).
- **Not enabled:** LaLiga (official page timezone basis not established), Serie A (one of three checked kickoff values conflicted), Bundesliga (additional matchday-specific reconciliation required), Eredivisie (no independent official fixture comparison completed), Scottish Premiership (only two checked pairings were independently confirmed), Saudi Pro League (official comparison incomplete).

## Implementation

- Added `src/openfooty/adapters/espn.py`.
- The adapter checks the ESPN source switch and `quarantine_collection` permission before making requests.
- It only accepts the three qualified league slugs.
- It preserves ESPN event IDs, team IDs/names, UTC kickoff, venue, raw status type, source URL, retrieval timestamp and parser version.
- It detects duplicate source IDs and duplicate natural fixture keys.
- It writes a separate `espn_fixtures.json` quarantine report.
- It does not update canonical fixture tables, predictions or training data.
- Added regression tests and a GitHub Actions workflow scheduled daily at 05:30 UTC, with manual dispatch also available. Each run compares the current seven-day window with the latest successful quarantine artifact and reports added fixtures, missing-from-window fixtures, kickoff changes, status changes and team-identity changes. A missing row is never treated as a cancellation.

## Next checks

1. Inspect the first daily quarantine artifact as the snapshot baseline.
2. Inspect the next daily artifact and verify the snapshot diff detects genuine changes without treating missing rows as cancellations.
3. Test real postponed/cancelled examples before claiming lifecycle-state coverage.
4. Expand competition scope only after official fixture/time comparisons pass.
5. Keep Layer 4 in progress until full target coverage, lifecycle states, duplicate handling and live change detection are verified.
