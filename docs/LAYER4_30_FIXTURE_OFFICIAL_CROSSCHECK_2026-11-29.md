# Layer 4 — 30 upcoming fixtures official schedule audit (29 November 2026)

**Status:** targeted 30-fixture identity sample completed; official kickoff-time verification is 29/30, with one broadcaster-only time confirmation.  
**Window:** 29 November–6 December 2026.  
**Sample:** 30 unique fixture candidates across five competitions, selected from 66 exact football-data.org/OpenFootball candidate overlaps. This is a purposive acceptance sample, not a statistically representative accuracy estimate.

## Result

| Measure | Result |
|---|---:|
| Upcoming fixture identities corroborated by official sources | 30/30 |
| Competition coverage | 5 |
| football-data.org UTC times aligned with official schedule | 29/30 |
| Football Charts UTC clock aligned with official schedule (where present) | 12/12 |
| OpenFootball local clock present | 22/30 |
| OpenFootball local clock matches official time | 9/22 |
| OpenFootball local clock matches broadcaster-only time | 1/22 |
| OpenFootball local clock mismatches | 12/22 |
| OpenFootball local clock missing | 8/30 |

The sample satisfies the minimum **30 upcoming fixtures across five competitions** check in the source-replacement acceptance plan. It does not complete the separate 30-completed-results check, full 20-target competition coverage, or source independence qualification.

## Coverage

| Competition | Fixtures |
|---|---:|
| Premier League | 15 |
| Bundesliga | 9 |
| Championship | 4 |
| Ligue 1 | 1 |
| Serie A | 1 |
| **Total** | **30** |

## Fixture-level results

All times below are source-reported local schedule times except the football-data.org column, which is UTC. For Swansea City–Cardiff City, the retrieved EFL source confirms the fixture but does not publish the kickoff time; the 12:00 GMT time is independently listed by Sky Sports and is not counted as an official-time verification. Football Charts values are retained provider clock strings, treated as UTC only under its documented contract; empirical UTC semantics remain a qualification limitation.

| Date | Competition | Fixture | Official local time / broadcaster fallback | football-data.org UTC | Football Charts | OpenFootball local | OpenFootball clock |
|---|---|---|---:|---:|---:|---:|---|
| 29 Nov | Championship | Swansea City–Cardiff City | Not stated in retrieved EFL page (Sky Sports: 12:00 GMT) | 12:00 | — | 12:00 | Broadcaster-only time match |
| 29 Nov | Bundesliga | SC Freiburg–RB Leipzig | 15:30 CET | 14:30 | 14:30 | 15:30 | Match |
| 29 Nov | Bundesliga | TSG Hoffenheim–FC Augsburg | 17:30 CET | 16:30 | — | 17:30 | Match |
| 29 Nov | Bundesliga | Borussia Dortmund–Bayer Leverkusen | 19:30 CET | 18:30 | — | 19:30 | Match |
| 29 Nov | Serie A | Roma–Monza | 18:00 CET | 17:00 | 17:00 | — | Missing |
| 2 Dec | Premier League | Manchester City–Leeds United | 19:30 GMT | 19:30 | — | 20:00 | Mismatch |
| 2 Dec | Premier League | Chelsea–Crystal Palace | 19:30 GMT | 19:30 | 19:30 | 20:00 | Mismatch |
| 2 Dec | Premier League | Liverpool–Sunderland | 19:30 GMT | 19:30 | 19:30 | 20:00 | Mismatch |
| 2 Dec | Premier League | Hull City–Nottingham Forest | 19:30 GMT | 19:30 | — | 20:00 | Mismatch |
| 2 Dec | Premier League | Bournemouth–Brighton | 20:15 GMT | 20:15 | — | 20:00 | Mismatch |
| 2 Dec | Premier League | Brentford–Arsenal | 20:15 GMT | 20:15 | 20:15 | 20:00 | Mismatch |
| 2 Dec | Premier League | Newcastle United–Manchester United | 20:15 GMT | 20:15 | — | 20:00 | Mismatch |
| 2 Dec | Premier League | Aston Villa–Everton | 20:15 GMT | 20:15 | 20:15 | 20:00 | Mismatch |
| 5 Dec | Championship | Watford–Millwall | 12:30 GMT | 12:30 | 12:30 | 15:00 | Mismatch |
| 5 Dec | Championship | Bolton Wanderers–Blackburn Rovers | 12:30 GMT | 12:30 | — | 12:30 | Match |
| 5 Dec | Championship | Middlesbrough–Derby County | 12:30 GMT | 12:30 | — | 12:30 | Match |
| 5 Dec | Bundesliga | RB Leipzig–Mainz 05 | 15:30 CET | 14:30 | — | — | Missing |
| 5 Dec | Bundesliga | Bayer Leverkusen–Borussia Mönchengladbach | 15:30 CET | 14:30 | — | — | Missing |
| 5 Dec | Bundesliga | SC Freiburg–TSG Hoffenheim | 15:30 CET | 14:30 | — | — | Missing |
| 5 Dec | Bundesliga | FC Augsburg–1. FC Köln | 15:30 CET | 14:30 | — | — | Missing |
| 5 Dec | Bundesliga | Union Berlin–Hamburger SV | 15:30 CET | 14:30 | — | — | Missing |
| 5 Dec | Bundesliga | Eintracht Frankfurt–Werder Bremen | 18:30 CET | 17:30 | 17:30 | — | Missing |
| 5 Dec | Premier League | Aston Villa–Crystal Palace | 15:00 GMT | 15:00 | 15:00 | 15:00 | Match |
| 5 Dec | Premier League | Bournemouth–Hull City | 15:00 GMT | 15:00 | — | 15:00 | Match |
| 5 Dec | Premier League | Leeds United–Ipswich Town | 15:00 GMT | 15:00 | — | 15:00 | Match |
| 5 Dec | Premier League | Manchester United–Coventry City | 15:00 GMT | 15:00 | — | 15:00 | Match |
| 5 Dec | Premier League | Chelsea–Liverpool | 12:30 GMT | 12:30 | 12:30 | 15:00 | Mismatch |
| 5 Dec | Premier League | Nottingham Forest–Brighton | 17:30 GMT | 17:30 | — | 15:00 | Mismatch |
| 5 Dec | Premier League | Brentford–Manchester City | 20:00 GMT | 20:00 | 20:00 | 15:00 | Mismatch |
| 5 Dec | Ligue 1 | Paris FC–Le Mans | 20:45 CET | 19:45 | 19:45 | — | Missing |


## OpenFootball kickoff-clock decision

OpenFootball's kickoff-clock field is **not safe to use as a verified kickoff source in this sample**:
- 9/22 present values match the official local schedule.
- 1/22 present value matches the Sky Sports broadcast schedule; the retrieved EFL page does not state its kickoff time.
- 12/22 present values differ from the official local schedule.
- 8/30 values are absent.
- The 30 OpenFootball rows have no explicit IANA timezone in the retained artifact.

This is a field-level quarantine recommendation for kickoff-clock values, not a global rejection of OpenFootball fixture identity or the entire provider. Preserve raw values and provenance. Do not silently replace them with football-data.org or Football Charts times.

## Timezone and provider interpretation

- Premier League schedule times are GMT. The EFL TV-selection times used for the 5 December fixtures are UK local (GMT); for Swansea–Cardiff, the EFL pre-match page confirms fixture identity but Sky Sports is the source for the 12:00 GMT kickoff time.
- DFB Bundesliga times are German local CET; UTC is one hour earlier.
- Ligue 1 schedule time is France local CET; UTC is one hour earlier.
- AS Roma's official club schedule states Roma–Monza at 18:00 CET, corresponding to 17:00 UTC. Lega Serie A's calendar also lists 17:00 but the retrieved calendar content does not label its timezone.
- Football Charts supplies a documented UTC contract but no provider-native kickoff_utc field in the retained payload. Its 12 observed values agree with the official UTC instant in the checked sample, but this does not establish the contract across its full coverage.
- football-data.org returned a UTC timestamp for all 30; 29 match official schedule times after local-to-UTC conversion, while Swansea–Cardiff matches the Sky Sports broadcast schedule but lacks an official EFL time in the retrieved page.

## Official sources

1. Premier League, [December fixture amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-premier-league-matches-in-december) — 15 Premier League fixtures, with GMT times and default 15:00 where no other time is stated.
2. DFB Datencenter, [Matchday 11](https://datencenter.dfb.de/datencenter/bundesliga/2026-2027/11) and [Matchday 12](https://datencenter.dfb.de/datencenter/bundesliga/2026-2027/12) — nine Bundesliga fixtures in this sample.
3. EFL, [pre-match stat pack for 28–29 November](https://www.efl.com/news/2026/november/27/sky-bet-championship--pre-match-stat-pack/) — confirms Swansea–Cardiff fixture identity but does not state kickoff time; [Sky Sports schedule for 29 November](https://www.skysports.com/watch/liveonsky/more/football/20261129) lists 12:00 GMT.
4. EFL, [Sky Sports TV selections](https://www.efl.com/news/2026/july/30/see-the-latest-sky-sports-tv-selections/) — Watford–Millwall, Bolton–Blackburn and Middlesbrough–Derby.
5. LFP, [Matchdays 13–18 TV programming](https://ligue1.com/en/articles/l1_article_5979-programmation-tv-de-la-j13-a-la-j18) — Paris FC–Le Mans.
6. AS Roma, [official fixture schedule](https://www.asroma.com/en/news/75998/serie-a-and-coppa-italia-as-romas-fixtures-from-29-november-to-12-january) — Roma–Monza.

## Remaining Layer 4 gates

- Complete the separate 30-completed-results official reconciliation.
- Expand the inventory and evidence to the full 20 target competitions; do not confuse eight-competition source overlap with full target coverage.
- Measure deduplicated unique fixtures by UTC calendar day across the full target competition set; report actual availability and preserve shortfalls. Apply the agreed downstream daily selection limits only after validation.
- Validate Football Charts timezone semantics across more competitions and natural runs.
- Qualify source-native lifecycle transitions and preserve postponed/cancelled/abandoned/unknown distinctly.
- Retain source independence as unknown until per-record upstream lineage is established.

No source promotion, canonical write, provider activation, training, prediction or model-weight change was performed.

Machine-readable evidence: `diagnostics/layer4_30_fixture_official_crosscheck_2026-11-29.json`.
