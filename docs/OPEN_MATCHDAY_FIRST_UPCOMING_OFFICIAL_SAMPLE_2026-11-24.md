# Open-matchday first-upcoming fixture official sample

**Audit date:** 24 November 2026  
**Publisher commit:** `96677da89111985ef0b445ba45012b00d60d0490`  
**Sample:** First fixture dated after 24 November 2026 from each of the 17 configured 2026/27 CSVs. This is a spot-check, not a full 3,410-row reconciliation.

## Result

| Outcome | Count |
|---|---:|
| Official pairing/date evidence found | 17/17 |
| Exact time equivalent confirmed | 14/17 |
| Official time-basis/display ambiguous | 2 |
| Official date mismatch | 0 |
| Official schedule not specific enough | 0 |

The publisher's data dictionary defines `date` as a UTC date and `time` as a fixed CET-1 (UTC+1) clock value. It is not venue-local time. For the 13 matched samples, the fixed UTC+1 value converts to the official local/UTC time. The collector now preserves `kickoff_source_time` and leaves `kickoff_utc` null.

## Sample rows

| Competition | Open-matchday candidate | Official result |
|---|---|---|
| Premier League | 2026-11-27 21:00 — Nottingham Forest vs Chelsea | MATCHED_AFTER_FIXED_CET_PLUS_1_TO_UTC |
| La Liga | 2026-11-27 21:00 — Levante UD vs Racing de Santander | MATCHED |
| Bundesliga | 2026-11-27 20:30 — SV Werder Bremen vs Borussia Mönchengladbach | MATCHED |
| Serie A | 2026-11-27 20:45 — Venezia FC vs Bologna FC | TIME_BASIS_AMBIGUOUS |
| Ligue 1 | 2026-11-27 20:45 — Stade Brestois 29 vs Paris FC | MATCHED |
| UEFA Champions League | 2026-11-25 18:45 — Sabah FK vs FC Barcelona | MATCHED |
| UEFA Europa League | 2026-11-26 18:45 — Beşiktaş vs Hapoel Beer-Sheva | MATCHED_PAIR_DATE_TIME_VENUE_NOT_IN_SOURCE |
| UEFA Conference League | 2026-11-26 16:30 — Kairat Almaty vs Mjällby AIF | MATCHED |
| EFL Championship | 2026-11-25 20:45 — Bolton Wanderers vs West Bromwich Albion | MATCHED_AFTER_FIXED_CET_PLUS_1_TO_UTC |
| Scottish Premiership | 2026-11-28 16:00 — Aberdeen vs Dundee | MATCHED_AFTER_FIXED_CET_PLUS_1_TO_UTC |
| 2. Bundesliga | 2026-11-27 18:30 — 1. FC Heidenheim vs 1. FC Nürnberg | MATCHED |
| Primeira Liga | 2026-11-27 21:15 — Marítimo M. vs CD Nacional | MATCHED_AFTER_FIXED_CET_PLUS_1_TO_UTC |
| Eredivisie | 2026-11-27 20:00 — FC Groningen vs Willem II | MATCHED |
| Segunda División | 2026-11-27 20:30 — CD Leganés vs CE Sabadell | OFFICIAL_TIME_DISPLAY_AMBIGUOUS |
| Serie B | 2026-11-25 19:00 — US Cremonese vs Avellino | MATCHED |
| Ligue 2 | 2026-12-04 20:00 — Clermont Foot 63 vs FC Metz | MATCHED |
| Süper Lig | 2026-11-27 18:00 — Alanyaspor vs Konyaspor | MATCHED_AFTER_FIXED_CET_PLUS_1_TO_UTC |

## Exceptions requiring attention

### Ligue 1 — confirmed

The official LFP TV-programming publication lists **Stade Brestois 29 vs Paris FC** for **Friday 27 November 2026 at 20:45**. This confirms the Open-matchday date and the fixed UTC+1 source clock. The earlier date-mismatch classification relied on a broader calendar PDF that did not establish the match-specific date; that classification was incorrect.

Official match-specific schedule: [LFP / Ligue 1 TV programming for Matchday 12](https://ligue1.com/fr/articles/l1_article_5843-).

### Serie A — time basis unresolved

The Open-matchday candidate is **Venezia FC vs Bologna FC**, 27 November at 20:45 fixed UTC+1. The official Venezia team schedule page displays 19:45, while a separate official Lega Serie A article lists Venezia–Bologna at 20:45. The retrieved official page text does not label the timezone basis for either display. Preserve the conflicting observations; do not infer which one is UTC or venue-local.

Official sources: [Venezia team schedule](https://en.legaseriea.it/team/venezia/schedule) and [Lega Serie A article listing upcoming matches](https://en.legaseriea.it/serie-a/news/juventus-host-venezia-in-lunchtime-clash).

### Segunda División — display-time ambiguity

The Open-matchday candidate is **CD Leganés vs CE Sabadell**, 27 November at 20:30 fixed UTC+1. The official LALIGA schedule announcement shows 20:30, while the match detail display showed 19:30 without a timezone label. The schedule announcement supports the source clock, but the second display's basis remains unknown.

Official schedule: [LALIGA Hypermotion Matchday 16 schedule](https://www.laliga.com/es-US/noticias/horarios-de-la-decimosexta-jornada-de-laliga-hypermotion-2026-27).

### Ligue 2 — confirmed

The official LFP TV-programming publication for Matchday 14 explicitly lists **Clermont Foot 63 vs FC Metz** on **Friday 4 December 2026 at 20:00**. This confirms the ordered pairing, date and exact source-clock equivalent.

Official match-specific schedule: [LFP / Ligue 2 TV programming for Matchday 14](https://ligue1.com/fr/articles/l1_article_5918-).

### UEFA Europa League — venue field missing

The **Beşiktaş vs Hapoel Beer-Sheva** pairing, date and 18:45 CET time match the official UEFA fixture publication. UEFA separately changed the venue to Batumi. Open-matchday has no venue column, so it cannot represent or detect venue changes.

Official fixtures: [UEFA Europa League 2026/27 fixtures](https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-the-league-phase-fixtures/).

## Per-row official references

- **Premier League:** Nottingham Forest vs Chelsea; source `2026-11-27 21:00`; MATCHED_AFTER_FIXED_CET_PLUS_1_TO_UTC. [Official reference](https://www.premierleague.com/en/news/4725574) — 21:00 fixed UTC+1 = 20:00 UTC/GMT.
- **La Liga:** Levante UD vs Racing de Santander; source `2026-11-27 21:00`; MATCHED. [Official reference](https://www.laliga.com/noticias/horarios-de-la-decimocuarta-jornada-de-laliga-ea-sports-2026-27) — Source 21:00 UTC+1 equals official 21:00 CET.
- **Bundesliga:** SV Werder Bremen vs Borussia Mönchengladbach; source `2026-11-27 20:30`; MATCHED. [Official reference](https://products.bundesliga.com/fixtures) — Official fixtures table explicitly labels CET and UTC.
- **Serie A:** Venezia FC vs Bologna FC; source `2026-11-27 20:45`; TIME_BASIS_AMBIGUOUS. [Official team schedule](https://en.legaseriea.it/team/venezia/schedule) displays 19:45, while [an official Lega Serie A article](https://en.legaseriea.it/serie-a/news/juventus-host-venezia-in-lunchtime-clash) lists 20:45. Neither extracted display labels its timezone; preserve the conflict.
- **Ligue 1:** Stade Brestois 29 vs Paris FC; source `2026-11-27 20:45`; MATCHED. [Official reference](https://ligue1.com/fr/articles/l1_article_5843-) — LFP TV-programming publication explicitly lists Friday 27 November at 20:45.
- **UEFA Champions League:** Sabah FK vs FC Barcelona; source `2026-11-25 18:45`; MATCHED. [Official reference](https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--202627-champions-league-all-the-league-phase-fixtures-and-results/) — Ordered pairing, date and CET kickoff agree.
- **UEFA Europa League:** Beşiktaş vs Hapoel Beer-Sheva; source `2026-11-26 18:45`; MATCHED_PAIR_DATE_TIME_VENUE_NOT_IN_SOURCE. [Official reference](https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-the-league-phase-fixtures/) — Pairing/date/time agree. UEFA separately announced a venue change to Batumi; Open-matchday CSV has no venue column and cannot represent that change.
- **UEFA Conference League:** Kairat Almaty vs Mjällby AIF; source `2026-11-26 16:30`; MATCHED. [Official reference](https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--202627-conference-league-all-the-league-phase-fixtures/) — Ordered pairing, date and kickoff agree.
- **EFL Championship:** Bolton Wanderers vs West Bromwich Albion; source `2026-11-25 20:45`; MATCHED_AFTER_FIXED_CET_PLUS_1_TO_UTC. [Official reference](https://www.efl.com/news/2026/november/18/referee-appointments--20---26-november/) — 20:45 fixed UTC+1 = 19:45 UTC/GMT.
- **Scottish Premiership:** Aberdeen vs Dundee; source `2026-11-28 16:00`; MATCHED_AFTER_FIXED_CET_PLUS_1_TO_UTC. [Official reference](https://spfl.co.uk/) — 16:00 fixed UTC+1 = 15:00 UTC/GMT.
- **2. Bundesliga:** 1. FC Heidenheim vs 1. FC Nürnberg; source `2026-11-27 18:30`; MATCHED. [Official reference](https://datencenter.dfb.de/competitions/3/seasons/current/current_matchweek?datacenter_name=datacenter) — DFB Datencenter lists the same pairing and 18:30 local time.
- **Primeira Liga:** Marítimo M. vs CD Nacional; source `2026-11-27 21:15`; MATCHED_AFTER_FIXED_CET_PLUS_1_TO_UTC. [Official reference](https://www.ligaportugal.pt/match/20262027/ligaportugalbetclic/12/5) — 21:15 fixed UTC+1 = 20:15 UTC/WET.
- **Eredivisie:** FC Groningen vs Willem II; source `2026-11-27 20:00`; MATCHED. [Official reference](https://www.knvb.nl/competities/eredivisie/programma) — Ordered pairing, date and kickoff agree.
- **Segunda División:** CD Leganés vs CE Sabadell; source `2026-11-27 20:30`; OFFICIAL_TIME_DISPLAY_AMBIGUOUS. [Official reference](https://www.laliga.com/es-US/noticias/horarios-de-la-decimosexta-jornada-de-laliga-hypermotion-2026-27) — Schedule announcement supports 20:30; the separate match detail display shows 19:30 with no timezone label. Preserve both source observations until display timezone is established.
- **Serie B:** US Cremonese vs Avellino; source `2026-11-25 19:00`; MATCHED. [Official reference](https://www.legab.it/seriebkt/calendario/2026-2027/stagione-regolare/cremonese) — Official Lega B calendar confirms Wednesday 25 November, 19:00.
- **Ligue 2:** Clermont Foot 63 vs FC Metz; source `2026-12-04 20:00`; MATCHED. [Official reference](https://ligue1.com/fr/articles/l1_article_5918-) — LFP's Matchday 14 TV-programming publication explicitly lists the ordered pairing on Friday 4 December at 20:00.
- **Süper Lig:** Alanyaspor vs Konyaspor; source `2026-11-27 18:00`; MATCHED_AFTER_FIXED_CET_PLUS_1_TO_UTC. [Official reference](https://www.tff.org/Default.aspx?hafta=11&hafta=12&kulupID=132&pageId=198) — 18:00 fixed UTC+1 = 17:00 UTC = 20:00 TRT.

## Decision

This sample confirms that the source can provide useful candidate fixtures, but it is not a self-validating schedule. The initial Ligue 1 mismatch was a false positive caused by relying on a broad calendar PDF instead of the match-specific LFP TV-programming publication. The Ligue 2 schedule-insufficient label was also resolved by the official Matchday 14 TV-programming publication. The corrected sample has official pairing/date evidence for 17/17 competitions and exact time equivalence for 15/17; Serie A and Segunda remain ambiguous due conflicting or unlabeled official time displays. Continue official reconciliation, preserve source clocks separately from UTC, and do not promote ambiguous rows into verified kickoff features.
