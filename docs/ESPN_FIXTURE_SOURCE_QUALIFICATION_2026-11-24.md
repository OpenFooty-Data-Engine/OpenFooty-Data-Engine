# ESPN public scoreboard — Layer 4 fixture source qualification

**Review date:** 24 November 2026  
**Decision:** retain five independently checked competitions for private quarantine collection: Premier League, Ligue 1, Primeira Liga, Spanish Segunda División and Italian Serie B.

## Accuracy checks

The public date-scoped scoreboard endpoint was compared with official league schedules by ordered home/away identity and UTC kickoff after conversion to the official competition timezone.

| Competition | Sample | Team pairings | Kickoff date/time | Result |
|---|---:|---:|---:|---|
| Premier League, Matchweek 12 | 10 | 10/10 | 10/10 | PASS |
| Ligue 1, Matchday 12 | 5 | 5/5 | 5/5 | PASS |
| Primeira Liga, Matchday 12 | 4 | 4/4 | 4/4 | PASS |
| Spanish Segunda División, Matchday 16 | 11 | 11/11 | 11/11 | PASS |
| Italian Serie B, Matchday 13 | 10 | 10/10 | 10/10 | PASS |
| **Total** | **40** | **40/40** | **40/40** | **PASS** |

### Spanish Segunda División

The `esp.2` endpoint returned the complete 11-match Matchday 16 slate over 27–30 November. All ordered pairings and kickoff instants matched the official RFEF/LALIGA schedule after applying Spain's CET offset. All events had unique IDs, `timeValid=true`, scheduled status and venue values.

Official schedules:
- https://rfef.es/es/resultados?competition=33836086&group=33836087&journey=16
- https://www.laliga.com/en-GB/laliga-hypermotion/calendar/2026-27/regular-season/matchday-16

### Italian Serie B

The `ita.2` endpoint returned all ten Matchday 13 fixtures over 24–25 November. All ordered pairings and kickoff instants matched the official Lega B schedule after converting UTC to Italy local time (CET). All events had unique IDs, `timeValid=true`, scheduled status and venue values.

Official schedules:
- https://www.legab.it/news/designazioni-cesena-ascoli-a-poli-a-pisa-ce-manganiello
- https://www.legab.it/seriebkt/calendario/2026-2027/stagione-regolare

### Existing first-division samples

- **Premier League:** ten fixtures across 27–29 November; all ordered pairings and GMT kickoffs matched the Premier League's official November fixture amendment notice: https://www.premierleague.com/en/news/4725574
- **Ligue 1:** five 28 November fixtures; all pairings and kickoff instants matched the official Matchday 12 TV schedule: https://ligue1.com/en/articles/l1_article_5843-programmation-tv-j12-ligue-1-2026-2027
- **Primeira Liga:** four 28 November fixtures; all pairings and kickoff instants matched Liga Portugal's official Matchday 12 scheduling circular: https://ligaportugal.pt/backoffice/assets/Comunicado_Oficial_n_58_Marcacao_de_jogos_das_Jornadas_6_a_12_da_Liga_Portugal_Betclic_85394259b8.pdf

## French Ligue 2 — not enabled

The `fra.2` endpoint returned nine Matchday 14 fixtures and all nine ordered pairings match the official LFP round list. However, ESPN places the matches on 4, 5 and 7 December, while the published official LFP calendar PDF lists the nine pairings on 4 December. The official LFP article describes the weekend window and selected fixtures but does not establish the exact current date/time for all nine.

Official references:
- https://www.lfp.fr/article/ligue-2-bkt-le-calendrier-de-la-saison-2026-2027
- https://www.lfp.fr/assets/L2_BKT_2627_CALENDRIER_1_b72bdd1ad8.pdf

This is an unresolved schedule conflict. Do not add `fra.2` to the adapter until an official current date/time amendment is independently verified.

## Status-field check

A separate Premier League sample for 21 November returned seven events with `STATUS_FULL_TIME`, `state=post`, and `completed=true`. The 40 upcoming events in the five qualified competitions returned `STATUS_SCHEDULED`, `state=pre`, and `completed=false`. The adapter preserves raw status type, `timeValid`, and maps unrecognized values to `unknown`.

Postponed, cancelled, suspended and delayed states have not yet been independently validated.

## Competition scope decisions

- **Enabled for quarantine:** `eng.1` Premier League, `fra.1` Ligue 1, `por.1` Primeira Liga, `esp.2` Spanish Segunda División, `ita.2` Italian Serie B.
- **Not enabled:** `fra.2` Ligue 2 (pairings matched but date/time conflict unresolved); LaLiga first division (official page timezone basis unresolved); Serie A (one of three checked kickoff values conflicted); Bundesliga (additional matchday-specific reconciliation required); Eredivisie (no independent official comparison completed); Scottish Premiership (only two checked pairings independently confirmed); Saudi Pro League (official comparison incomplete).

## Implementation

- Adapter: `src/openfooty/adapters/espn.py`.
- It checks the ESPN global/per-source switches before network requests.
- It accepts only the five qualified league slugs above.
- It preserves ESPN event IDs, team IDs/names, UTC kickoff, venue, `timeValid`, raw status type, source URL, retrieval timestamp and parser version.
- It detects duplicate source IDs and duplicate natural fixture keys.
- A seven-day run makes 35 date-scoped requests; a hard ceiling of 50 requests per run blocks oversized manual windows.
- It writes a separate `espn_fixtures.json` quarantine report and compares snapshots.
- It does not update canonical fixture tables, predictions or training data.

## Next checks

1. Inspect the first five-competition quarantine artifact and verify 35 request results, unique IDs and no duplicate natural keys.
2. Inspect the next daily artifact and verify snapshot diffs detect additions, missing-from-window rows, kickoff changes, status changes, time-valid changes and team-identity changes without treating missing rows as cancellations.
3. Test real postponed/cancelled examples before claiming lifecycle-state coverage.
4. Resolve Ligue 2's exact date/time discrepancy before enabling `fra.2`.
5. Keep Layer 4 in progress until target coverage, lifecycle states, duplicate handling and live change detection meet acceptance criteria.
