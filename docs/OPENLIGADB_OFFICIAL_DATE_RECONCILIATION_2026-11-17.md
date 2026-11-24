# OpenLigaDB official fixture-date reconciliation — 2026-11-17

**Reviewed:** 2026-11-17  
**Input artifact:** GitHub Actions run [#44079406971](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44079406971), artifact ID `14327160033`  
**Input files:** `provider_match_observations.csv`, `fixtures.csv`, `teams.csv`  
**Scope:** 2026/27 Premier League and Bundesliga  
**Method:** Read-only, one-to-one ordered home/away pairing reconciliation, followed by official fixture-date lookup. No source records were modified, linked, or promoted.

## Executive result

The earlier cross-source audit found 686/686 ordered home/away pairings (Premier League 380/380; Bundesliga 306/306), with 66 calendar-date disagreements.

This follow-up checked those 66 disagreements against official competition schedules:

| Competition / group | Date disagreements | Officially confirmed to OpenLigaDB date | Still unresolved |
|---|---:|---:|---:|
| Premier League, Matchdays 10–16 | 32 | 32 | 0 |
| Bundesliga, Matchdays 12–18 | 25 | 25 | 0 |
| Bundesliga, Matchday 24 | 9 | 0 | 9 |
| **Total** | **66** | **57** | **9** |

**57/66 (86.4%) of the observed date disagreements match the official schedule date published by the relevant competition.** For those records, the OpenFootball date in this artifact is the date that disagrees with the official schedule. This is evidence about the specific schedule snapshot only; it does not validate all OpenLigaDB fields, source-wide accuracy, completeness, or future correction behaviour.

The nine unresolved Bundesliga Matchday 24 records all have an OpenLigaDB UTC calendar date of 2027-03-02 and an OpenFootball date of 2027-03-03. The DFL had not yet confirmed exact Matchday 24 dates in the reviewed announcement; its 5 November update says the next round of exact scheduling would be no later than the week beginning 21 December 2026. These nine records remain unresolved.

## Officially confirmed date disagreements

The table records the OpenLigaDB UTC calendar date, the OpenFootball `kickoff_date`, and the official schedule page used to verify the fixture date. The offset is OpenLigaDB date minus OpenFootball date.

| Competition | Matchday | Fixture | OpenLigaDB UTC date | OpenFootball date | Offset | Official reference |
|---|---:|---|---|---|---:|---|
| Bundesliga | 12 | FC Bayern München vs SC Paderborn 07 | 2026-12-04 | 2026-12-05 | -1 | [Bundesliga MD12](https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/12) |
| Bundesliga | 12 | FC Schalke 04 vs Borussia Dortmund | 2026-12-06 | 2026-12-05 | +1 | [Bundesliga MD12](https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/12) |
| Bundesliga | 12 | SV 07 Elversberg vs VfB Stuttgart | 2026-12-06 | 2026-12-05 | +1 | [Bundesliga MD12](https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/12) |
| Bundesliga | 13 | Hamburger SV vs FC Schalke 04 | 2026-12-11 | 2026-12-12 | -1 | [Bundesliga MD13](https://www.bundesliga.com/en/bundesliga/matchday/cn/13) |
| Bundesliga | 13 | 1. FSV Mainz 05 vs SC Freiburg | 2026-12-13 | 2026-12-12 | +1 | [Bundesliga MD13](https://www.bundesliga.com/en/bundesliga/matchday/cn/13) |
| Bundesliga | 13 | SV Werder Bremen vs Bayer 04 Leverkusen | 2026-12-13 | 2026-12-12 | +1 | [Bundesliga MD13](https://www.bundesliga.com/en/bundesliga/matchday/cn/13) |
| Bundesliga | 13 | TSG Hoffenheim vs FC Bayern München | 2026-12-13 | 2026-12-12 | +1 | [Bundesliga MD13](https://www.bundesliga.com/en/bundesliga/matchday/cn/13) |
| Bundesliga | 14 | FC Bayern München vs SV Werder Bremen | 2026-12-18 | 2026-12-19 | -1 | [Bundesliga MD14](https://www.bundesliga.com/en/bundesliga/matchday/cn/14) |
| Bundesliga | 14 | 1. FC Union Berlin vs TSG Hoffenheim | 2026-12-20 | 2026-12-19 | +1 | [Bundesliga MD14](https://www.bundesliga.com/en/bundesliga/matchday/cn/14) |
| Bundesliga | 14 | FC Schalke 04 vs Borussia Mönchengladbach | 2026-12-20 | 2026-12-19 | +1 | [Bundesliga MD14](https://www.bundesliga.com/en/bundesliga/matchday/cn/14) |
| Bundesliga | 14 | SC Freiburg vs VfB Stuttgart | 2026-12-20 | 2026-12-19 | +1 | [Bundesliga MD14](https://www.bundesliga.com/en/bundesliga/matchday/cn/14) |
| Bundesliga | 15 | Borussia Dortmund vs 1. FSV Mainz 05 | 2027-01-08 | 2027-01-09 | -1 | [Bundesliga MD15](https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/15) |
| Bundesliga | 15 | Hamburger SV vs Bayer 04 Leverkusen | 2027-01-10 | 2027-01-09 | +1 | [Bundesliga MD15](https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/15) |
| Bundesliga | 15 | SV Werder Bremen vs 1. FC Union Berlin | 2027-01-10 | 2027-01-09 | +1 | [Bundesliga MD15](https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/15) |
| Bundesliga | 16 | 1. FC Köln vs Borussia Dortmund | 2027-01-12 | 2027-01-13 | -1 | [Bundesliga MD16](https://www.bundesliga.com/en/bundesliga/matchday/cn/16) |
| Bundesliga | 16 | 1. FSV Mainz 05 vs TSG Hoffenheim | 2027-01-12 | 2027-01-13 | -1 | [Bundesliga MD16](https://www.bundesliga.com/en/bundesliga/matchday/cn/16) |
| Bundesliga | 16 | FC Augsburg vs Borussia Mönchengladbach | 2027-01-12 | 2027-01-13 | -1 | [Bundesliga MD16](https://www.bundesliga.com/en/bundesliga/matchday/cn/16) |
| Bundesliga | 16 | RB Leipzig vs VfB Stuttgart | 2027-01-12 | 2027-01-13 | -1 | [Bundesliga MD16](https://www.bundesliga.com/en/bundesliga/matchday/cn/16) |
| Bundesliga | 17 | VfB Stuttgart vs 1. FSV Mainz 05 | 2027-01-15 | 2027-01-16 | -1 | [Bundesliga MD17](https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/17) |
| Bundesliga | 17 | Bayer 04 Leverkusen vs FC Schalke 04 | 2027-01-17 | 2027-01-16 | +1 | [Bundesliga MD17](https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/17) |
| Bundesliga | 17 | SV Werder Bremen vs SV 07 Elversberg | 2027-01-17 | 2027-01-16 | +1 | [Bundesliga MD17](https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/17) |
| Bundesliga | 18 | SV Werder Bremen vs SC Freiburg | 2027-01-22 | 2027-01-23 | -1 | [Bundesliga MD18](https://www.bundesliga.com/en/bundesliga/matchday/cn/18) |
| Bundesliga | 18 | Bayer 04 Leverkusen vs SV 07 Elversberg | 2027-01-24 | 2027-01-23 | +1 | [Bundesliga MD18](https://www.bundesliga.com/en/bundesliga/matchday/cn/18) |
| Bundesliga | 18 | Eintracht Frankfurt vs 1. FC Union Berlin | 2027-01-24 | 2027-01-23 | +1 | [Bundesliga MD18](https://www.bundesliga.com/en/bundesliga/matchday/cn/18) |
| Bundesliga | 18 | TSG Hoffenheim vs 1. FC Köln | 2027-01-24 | 2027-01-23 | +1 | [Bundesliga MD18](https://www.bundesliga.com/en/bundesliga/matchday/cn/18) |
| Premier League | 10 | Everton FC vs Coventry City | 2026-11-06 | 2026-11-07 | -1 | [Premier League November amendments](https://www.premierleague.com/en/news/4725574/fixture-amendments-for-november) |
| Premier League | 10 | Brighton & Hove Albion vs Brentford F.C. | 2026-11-08 | 2026-11-07 | +1 | [Premier League November amendments](https://www.premierleague.com/en/news/4725574/fixture-amendments-for-november) |
| Premier League | 10 | Crystal Palace FC vs FC Liverpool | 2026-11-08 | 2026-11-07 | +1 | [Premier League November amendments](https://www.premierleague.com/en/news/4725574/fixture-amendments-for-november) |
| Premier League | 10 | Ipswich Town vs AFC Bournemouth | 2026-11-08 | 2026-11-07 | +1 | [Premier League November amendments](https://www.premierleague.com/en/news/4725574/fixture-amendments-for-november) |
| Premier League | 10 | Manchester United FC vs Aston Villa | 2026-11-08 | 2026-11-07 | +1 | [Premier League November amendments](https://www.premierleague.com/en/news/4725574/fixture-amendments-for-november) |
| Premier League | 10 | Sunderland vs Chelsea FC | 2026-11-08 | 2026-11-07 | +1 | [Premier League November amendments](https://www.premierleague.com/en/news/4725574/fixture-amendments-for-november) |
| Premier League | 11 | FC Liverpool vs Manchester United FC | 2026-11-22 | 2026-11-21 | +1 | [Premier League November amendments](https://www.premierleague.com/en/news/4725574/fixture-amendments-for-november) |
| Premier League | 11 | Hull City vs Brighton & Hove Albion | 2026-11-22 | 2026-11-21 | +1 | [Premier League November amendments](https://www.premierleague.com/en/news/4725574/fixture-amendments-for-november) |
| Premier League | 11 | Brentford F.C. vs Everton FC | 2026-11-23 | 2026-11-21 | +2 | [Premier League November amendments](https://www.premierleague.com/en/news/4725574/fixture-amendments-for-november) |
| Premier League | 12 | Nottingham Forest vs Chelsea FC | 2026-11-27 | 2026-11-28 | -1 | [Premier League November amendments](https://www.premierleague.com/en/news/4725574/fixture-amendments-for-november) |
| Premier League | 12 | Brighton & Hove Albion vs Newcastle United FC | 2026-11-29 | 2026-11-28 | +1 | [Premier League November amendments](https://www.premierleague.com/en/news/4725574/fixture-amendments-for-november) |
| Premier League | 12 | Crystal Palace FC vs Hull City | 2026-11-29 | 2026-11-28 | +1 | [Premier League November amendments](https://www.premierleague.com/en/news/4725574/fixture-amendments-for-november) |
| Premier League | 12 | Everton FC vs FC Liverpool | 2026-11-29 | 2026-11-28 | +1 | [Premier League November amendments](https://www.premierleague.com/en/news/4725574/fixture-amendments-for-november) |
| Premier League | 12 | FC Arsenal vs Manchester City | 2026-11-29 | 2026-11-28 | +1 | [Premier League November amendments](https://www.premierleague.com/en/news/4725574/fixture-amendments-for-november) |
| Premier League | 12 | Fulham FC vs AFC Bournemouth | 2026-11-29 | 2026-11-28 | +1 | [Premier League November amendments](https://www.premierleague.com/en/news/4725574/fixture-amendments-for-november) |
| Premier League | 12 | Sunderland vs Tottenham Hotspur FC | 2026-11-29 | 2026-11-28 | +1 | [Premier League November amendments](https://www.premierleague.com/en/news/4725574/fixture-amendments-for-november) |
| Premier League | 13 | Coventry City vs Ipswich Town | 2026-12-01 | 2026-12-02 | -1 | [Premier League December amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-december) |
| Premier League | 13 | Tottenham Hotspur FC vs Fulham FC | 2026-12-03 | 2026-12-02 | +1 | [Premier League December amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-december) |
| Premier League | 14 | Everton FC vs Fulham FC | 2026-12-06 | 2026-12-05 | +1 | [Premier League December amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-december) |
| Premier League | 14 | Newcastle United FC vs Sunderland | 2026-12-06 | 2026-12-05 | +1 | [Premier League December amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-december) |
| Premier League | 14 | Tottenham Hotspur FC vs FC Arsenal | 2026-12-06 | 2026-12-05 | +1 | [Premier League December amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-december) |
| Premier League | 15 | Brighton & Hove Albion vs Everton FC | 2026-12-13 | 2026-12-12 | +1 | [Premier League December amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-december) |
| Premier League | 15 | Coventry City vs Aston Villa | 2026-12-13 | 2026-12-12 | +1 | [Premier League December amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-december) |
| Premier League | 15 | Crystal Palace FC vs Manchester United FC | 2026-12-13 | 2026-12-12 | +1 | [Premier League December amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-december) |
| Premier League | 15 | FC Arsenal vs AFC Bournemouth | 2026-12-13 | 2026-12-12 | +1 | [Premier League December amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-december) |
| Premier League | 15 | Sunderland vs Nottingham Forest | 2026-12-13 | 2026-12-12 | +1 | [Premier League December amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-december) |
| Premier League | 15 | Hull City vs Tottenham Hotspur FC | 2026-12-14 | 2026-12-12 | +2 | [Premier League December amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-december) |
| Premier League | 16 | Brighton & Hove Albion vs Ipswich Town | 2026-12-20 | 2026-12-19 | +1 | [Premier League December amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-december) |
| Premier League | 16 | FC Arsenal vs Manchester United FC | 2026-12-20 | 2026-12-19 | +1 | [Premier League December amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-december) |
| Premier League | 16 | Nottingham Forest vs Everton FC | 2026-12-20 | 2026-12-19 | +1 | [Premier League December amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-december) |
| Premier League | 16 | Sunderland vs Crystal Palace FC | 2026-12-20 | 2026-12-19 | +1 | [Premier League December amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-december) |
| Premier League | 16 | Chelsea FC vs Aston Villa | 2026-12-21 | 2026-12-19 | +2 | [Premier League December amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-december) |

## Unresolved: Bundesliga Matchday 24

The official DFL schedule reviewed did not yet give an exact date for these fixtures. All nine remain held as date disagreements; do not select either provider's date as canonical.

| Fixture | OpenLigaDB UTC date | OpenFootball date | Offset |
|---|---|---|---:|
| 1. FC Union Berlin vs FC Augsburg | 2027-03-02 | 2027-03-03 | -1 |
| Bayer 04 Leverkusen vs TSG Hoffenheim | 2027-03-02 | 2027-03-03 | -1 |
| Borussia Mönchengladbach vs VfB Stuttgart | 2027-03-02 | 2027-03-03 | -1 |
| Eintracht Frankfurt vs Borussia Dortmund | 2027-03-02 | 2027-03-03 | -1 |
| FC Bayern München vs SC Freiburg | 2027-03-02 | 2027-03-03 | -1 |
| FC Schalke 04 vs 1. FC Köln | 2027-03-02 | 2027-03-03 | -1 |
| Hamburger SV vs SC Paderborn 07 | 2027-03-02 | 2027-03-03 | -1 |
| SV 07 Elversberg vs RB Leipzig | 2027-03-02 | 2027-03-03 | -1 |
| SV Werder Bremen vs 1. FSV Mainz 05 | 2027-03-02 | 2027-03-03 | -1 |

## Sources reviewed

- Premier League, [November fixture amendments](https://www.premierleague.com/en/news/4725574/fixture-amendments-for-november), published 21 September 2026. The page explicitly states that all times are GMT and lists the revised dates for Matchdays 10–12.
- Premier League, [December fixture amendments](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-december), published 19 October 2026. It lists the revised dates for Matchdays 13–16. The separate [festive-period announcement](https://www.premierleague.com/en/news/4713230) confirms the 26 December–7 January schedule.
- Bundesliga official matchday schedules: [MD12](https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/12), [MD13](https://www.bundesliga.com/en/bundesliga/matchday/cn/13), [MD14](https://www.bundesliga.com/en/bundesliga/matchday/cn/14), [MD15](https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/15), [MD16](https://www.bundesliga.com/en/bundesliga/matchday/cn/16), [MD17](https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/17), and [MD18](https://www.bundesliga.com/en/bundesliga/matchday/cn/18).
- DFL, [confirmed kick-off times through Matchday 18](https://www.bundesliga.com/en/bundesliga/news/confirmed-kick-off-times-dates-2026-27-fixtures-23955), published 5 November 2026. It states that Matchdays 12–18 had been scheduled and that the next exact-scheduling round would be no later than the week beginning 21 December 2026.

## Timezone and interpretation limits

- The comparison is of calendar dates only. It does not compare clock times or derive UTC instants from OpenFootball local times.
- OpenLigaDB provides explicit UTC kickoff timestamps for all 686 rows. OpenFootball provides local clock values for all 380 Premier League rows and 108/306 Bundesliga rows, but no timezone for any row. A missing timezone remains unknown.
- The Premier League's official amendments explicitly state GMT. Bundesliga official schedules show local CET dates/times; the audit uses their published match dates and does not attempt a timezone conversion.
- The 21 December Chelsea–Aston Villa Premier League listing is subject to the league's published EFL Cup contingency; preserve that caveat and re-check later changes.
- Official schedule pages establish the announced fixture date at retrieval, not that the date cannot subsequently change.

## Decision and handling

- Record 57 date disagreements as **officially corroborated to the OpenLigaDB announced date** for this snapshot. This is limited corroboration of those fixture dates only.
- Keep the nine Bundesliga Matchday 24 date disagreements unresolved pending official scheduling.
- Do not silently rewrite either provider's raw observation. Preserve both source values and provenance; any future canonical date decision must be a separately auditable reconciliation event.
- OpenLigaDB remains labelled `probe_only` as descriptive source metadata; this does not block private use. Public accessibility permits private training and prediction. The observations remain `unverified` where appropriate, and date disagreements must be carried as field-level uncertainty; no raw provider value is silently rewritten.
- The full La Liga roster contamination (16/20 official teams; 140/380 fixtures involving at least one foreign club), the known Bournemouth–Brentford score conflict, broader score coverage, kickoff-time completeness, and repeated-day correction/freshness checks remain unresolved. This audit does not pass M2 or Layer 9.
