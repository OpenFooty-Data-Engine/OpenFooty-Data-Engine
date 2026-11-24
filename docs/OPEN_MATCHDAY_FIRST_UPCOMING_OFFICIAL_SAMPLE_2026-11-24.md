# Open-matchday first-upcoming fixture official sample

**Audit date:** 24 November 2026  
**Publisher commit:** `96677da89111985ef0b445ba45012b00d60d0490`  
**Sample:** First fixture dated after 24 November 2026 from each of the 17 configured 2026/27 CSVs. This is a spot-check, not a full 3,410-row reconciliation.

## Result

| Outcome | Count |
|---|---:|
| Official pairing/date evidence found | 16/17 |
| Exact time equivalent confirmed | 13/17 |
| Official time-basis/display ambiguous | 2 |
| Official date mismatch | 1 |
| Official schedule not specific enough | 1 |

The publisher's data dictionary defines `date` as a UTC date and `time` as a fixed CET-1 (UTC+1) clock value. It is not venue-local time. For the 13 matched samples, the fixed UTC+1 value converts to the official local/UTC time. The collector now preserves `kickoff_source_time` and leaves `kickoff_utc` null.

## Sample rows

| Competition | Open-matchday candidate | Official result |
|---|---|---|
| Premier League | 2026-11-27 21:00 — Nottingham Forest vs Chelsea | MATCHED_AFTER_FIXED_CET_PLUS_1_TO_UTC |
| La Liga | 2026-11-27 21:00 — Levante UD vs Racing de Santander | MATCHED |
| Bundesliga | 2026-11-27 20:30 — SV Werder Bremen vs Borussia Mönchengladbach | MATCHED |
| Serie A | 2026-11-27 20:45 — Venezia FC vs Bologna FC | TIME_BASIS_AMBIGUOUS |
| Ligue 1 | 2026-11-27 20:45 — Stade Brestois 29 vs Paris FC | OFFICIAL_DATE_MISMATCH |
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
| Ligue 2 | 2026-12-04 20:00 — Clermont Foot 63 vs FC Metz | OFFICIAL_SCHEDULE_NOT_SPECIFIC_ENOUGH |
| Süper Lig | 2026-11-27 18:00 — Alanyaspor vs Konyaspor | MATCHED_AFTER_FIXED_CET_PLUS_1_TO_UTC |

## Exceptions requiring attention

### Ligue 1 — date mismatch

Open-matchday lists **Stade Brestois 29 vs Paris FC** on **27 November 2026**. The official LFP first-half calendar places that pairing in Matchday 12 on **Saturday 28 November 2026**. The PDF does not provide an exact kickoff time. This is a one-day source discrepancy, not a timezone conversion. Do not promote this row until the publisher's next build or an official match page resolves it.

Official schedule: [LFP Ligue 1 2026/27 calendar PDF](https://www.lfp.fr/assets/L1_MD_2627_CALENDRIER_SOMBRE_920e8f5afd.pdf).

### Serie A — time basis unresolved

The Open-matchday candidate is **Venezia FC vs Bologna FC**, 27 November at 20:45 fixed UTC+1. The official Lega Serie A page's search-indexed time is 19:45 but does not label the timezone, and the dynamic page did not expose the match row. The two values could be equivalent if the official page is showing UTC, but that is not established. Preserve the ambiguity.

Official page: [Lega Serie A fixtures and results](https://en.legaseriea.it/serie-a/fixtures-results).

### Segunda División — display-time ambiguity

The Open-matchday candidate is **CD Leganés vs CE Sabadell**, 27 November at 20:30 fixed UTC+1. The official LALIGA schedule announcement shows 20:30, while the match detail display showed 19:30 without a timezone label. The schedule announcement supports the source clock, but the second display's basis remains unknown.

Official schedule: [LALIGA Hypermotion Matchday 16 schedule](https://www.laliga.com/es-US/noticias/horarios-de-la-decimosexta-jornada-de-laliga-hypermotion-2026-27).

### Ligue 2 — official schedule detail incomplete

The Open-matchday candidate is **Clermont Foot 63 vs FC Metz**, 4 December at 20:00 fixed UTC+1. The reviewed LFP calendar article confirms Matchday 14's weekend but does not list this pairing or its exact time. A third-party page is not enough to clear it.

Official calendar: [LFP Ligue 2 2026/27 calendar](https://www.lfp.fr/article/ligue-2-bkt-le-calendrier-de-la-saison-2026-2027).

### UEFA Europa League — venue field missing

The **Beşiktaş vs Hapoel Beer-Sheva** pairing, date and 18:45 CET time match the official UEFA fixture publication. UEFA separately changed the venue to Batumi. Open-matchday has no venue column, so it cannot represent or detect venue changes.

Official fixtures: [UEFA Europa League 2026/27 fixtures](https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-the-league-phase-fixtures/).

## Per-row official references

- **Premier League:** Nottingham Forest vs Chelsea; source `2026-11-27 21:00`; MATCHED_AFTER_FIXED_CET_PLUS_1_TO_UTC. [Official reference](https://www.premierleague.com/en/news/4725574) — 21:00 fixed UTC+1 = 20:00 UTC/GMT.
- **La Liga:** Levante UD vs Racing de Santander; source `2026-11-27 21:00`; MATCHED. [Official reference](https://www.laliga.com/noticias/horarios-de-la-decimocuarta-jornada-de-laliga-ea-sports-2026-27) — Source 21:00 UTC+1 equals official 21:00 CET.
- **Bundesliga:** SV Werder Bremen vs Borussia Mönchengladbach; source `2026-11-27 20:30`; MATCHED. [Official reference](https://products.bundesliga.com/fixtures) — Official fixtures table explicitly labels CET and UTC.
- **Serie A:** Venezia FC vs Bologna FC; source `2026-11-27 20:45`; TIME_BASIS_AMBIGUOUS. [Official reference](https://en.legaseriea.it/serie-a/fixtures-results) — Official page extraction did not expose the match row; search-indexed time has no timezone label. Do not assert equivalence or mismatch.
- **Ligue 1:** Stade Brestois 29 vs Paris FC; source `2026-11-27 20:45`; OFFICIAL_DATE_MISMATCH. [Official reference](https://www.lfp.fr/assets/L1_MD_2627_CALENDRIER_SOMBRE_920e8f5afd.pdf) — Official LFP PDF places this pairing on Saturday 28 November; Open-matchday lists 27 November. PDF does not provide the exact kickoff time. Keep this row out of verified fixture use until resolved.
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
- **Ligue 2:** Clermont Foot 63 vs FC Metz; source `2026-12-04 20:00`; OFFICIAL_SCHEDULE_NOT_SPECIFIC_ENOUGH. [Official reference](https://www.lfp.fr/article/ligue-2-bkt-le-calendrier-de-la-saison-2026-2027) — Third-party schedules show 19:00 UTC, but this is not official confirmation. Keep pairing/time unverified.
- **Süper Lig:** Alanyaspor vs Konyaspor; source `2026-11-27 18:00`; MATCHED_AFTER_FIXED_CET_PLUS_1_TO_UTC. [Official reference](https://www.tff.org/Default.aspx?hafta=11&hafta=12&kulupID=132&pageId=198) — 18:00 fixed UTC+1 = 17:00 UTC = 20:00 TRT.

## Decision

This sample confirms that the source can provide useful candidate fixtures, but it is not a self-validating schedule. The Ligue 1 date mismatch proves that a fixture can be wrong even when the file is structurally valid. Continue official reconciliation, preserve source clocks separately from UTC, and do not promote ambiguous or mismatched rows into verified kickoff features.
