# 2. Bundesliga Matchday 34 kickoff audit — 24 November 2026

**Result:** nine additional exact raw kickoff instants verified; no correction required.

## Official DFB schedule and timezone

The official DFB Datencenter Matchday 34 page lists all nine fixtures for Sunday 23 May 2027 at **15:30 Uhr**:
https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/34

The DFB Datencenter states that kickoff times correspond to the time currently valid in Germany (MEZ or MESZ depending on the season). The EU 2027 summer-time calendar places 23 May inside the summer-time period (CEST, UTC+02:00):
https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX%3A52026XC01660

Therefore 15:30 CEST on 23 May 2027 equals 13:30 UTC.

## OpenLigaDB comparison

The live public endpoint `GET https://api.openligadb.de/getmatchdata/bl2/2026` returns the same nine Matchday 34 fixtures with:
- `matchDateTime=2027-05-23T15:30:00`;
- `timeZoneID=W. Europe Standard Time`;
- `matchDateTimeUTC=2027-05-23T13:30:00Z`.

All nine provider UTC instants match the official DFB schedule after the documented local-time conversion. Raw provider observations are already correct; no model-feature correction or raw-data edit is needed.

| OpenLigaDB ID | Official fixture | DFB local time | Provider timezone ID | Provider UTC |
|---:|---|---:|---|---|
| 84067 | VfL Wolfsburg – Dynamo Dresden | 15:30 CEST | W. Europe Standard Time | 13:30Z |
| 84068 | FC St. Pauli – Eintracht Braunschweig | 15:30 CEST | W. Europe Standard Time | 13:30Z |
| 84069 | 1. FC Heidenheim 1846 – 1. FC Magdeburg | 15:30 CEST | W. Europe Standard Time | 13:30Z |
| 84070 | Hannover 96 – DSC Arminia Bielefeld | 15:30 CEST | W. Europe Standard Time | 13:30Z |
| 84071 | SV Darmstadt 98 – VfL Osnabrück | 15:30 CEST | W. Europe Standard Time | 13:30Z |
| 84072 | 1. FC Nürnberg – Hertha BSC | 15:30 CEST | W. Europe Standard Time | 13:30Z |
| 84073 | VfL Bochum – Holstein Kiel | 15:30 CEST | W. Europe Standard Time | 13:30Z |
| 84074 | Karlsruher SC – SpVgg Greuther Fürth | 15:30 CEST | W. Europe Standard Time | 13:30Z |
| 84075 | Energie Cottbus – 1. FC Kaiserslautern | 15:30 CEST | W. Europe Standard Time | 13:30Z |

## Remaining unscheduled rounds

The official Bundesliga match-detail pages for every Matchday 19–33 currently state `Dieser Spieltag ist noch nicht fix terminiert.` One representative match page was checked for each round:

- [Matchday 19](https://www.bundesliga.com/de/2bundesliga/spieltag/2026-2027/19)
- [Matchday 20](https://www.bundesliga.com/de/2bundesliga/spieltag/2026-2027/20)
- [Matchday 21](https://www.bundesliga.com/de/2bundesliga/spieltag/2026-2027/21)
- [Matchday 22](https://www.bundesliga.com/de/2bundesliga/spieltag/2026-2027/22)
- [Matchday 23](https://www.bundesliga.com/de/2bundesliga/spieltag/2026-2027/23)
- [Matchday 24](https://www.bundesliga.com/de/2bundesliga/spieltag/2026-2027/24)
- [Matchday 25](https://www.bundesliga.com/de/2bundesliga/spieltag/2026-2027/25)
- [Matchday 26](https://www.bundesliga.com/de/2bundesliga/spieltag/2026-2027/26)
- [Matchday 27](https://www.bundesliga.com/de/2bundesliga/spieltag/2026-2027/27)
- [Matchday 28](https://www.bundesliga.com/de/2bundesliga/spieltag/2026-2027/28)
- [Matchday 29](https://www.bundesliga.com/de/2bundesliga/spieltag/2026-2027/29)
- [Matchday 30](https://www.bundesliga.com/de/2bundesliga/spieltag/2026-2027/30)
- [Matchday 31](https://www.bundesliga.com/de/2bundesliga/spieltag/2026-2027/31)
- [Matchday 32](https://www.bundesliga.com/de/2bundesliga/spieltag/2026-2027/32)
- [Matchday 33](https://www.bundesliga.com/de/2bundesliga/spieltag/2026-2027/33)

These 15 rounds contain 135 fixtures (15 × 9). The official DFB Datencenter pages for Matchdays 19–33 were also checked individually; none publishes an exact kickoff time on those pages:
- [DFB Datencenter Matchday 19](https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/19)
- [DFB Datencenter Matchday 20](https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/20)
- [DFB Datencenter Matchday 21](https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/21)
- [DFB Datencenter Matchday 22](https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/22)
- [DFB Datencenter Matchday 23](https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/23)
- [DFB Datencenter Matchday 24](https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/24)
- [DFB Datencenter Matchday 25](https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/25)
- [DFB Datencenter Matchday 26](https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/26)
- [DFB Datencenter Matchday 27](https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/27)
- [DFB Datencenter Matchday 28](https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/28)
- [DFB Datencenter Matchday 29](https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/29)
- [DFB Datencenter Matchday 30](https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/30)
- [DFB Datencenter Matchday 31](https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/31)
- [DFB Datencenter Matchday 32](https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/32)
- [DFB Datencenter Matchday 33](https://datencenter.dfb.de/datencenter/2-bundesliga/2026-2027/33)

This independently confirms that the 135 fixtures in Matchdays 19–33 remain unscheduled to exact kickoff times in both the DFL/Bundesliga match-detail pages and the DFB Datencenter.

The DFL/Bundesliga announcement says the next exact scheduling block will be published no later than calendar week 52 (21–23 December 2026):
https://www.bundesliga.com/en/bundesliga/news/confirmed-kick-off-times-dates-2026-27-fixtures-23955

## Updated coverage

- Previous verified exact kickoff instants: 162/306 (Matchdays 1–18).
- Newly verified: nine Matchday 34 fixtures.
- **Current verified exact kickoff instants: 171/306.**
- **Remaining without exact kickoff instants: 135/306 (Matchdays 19–33).**

This audit does not impute or infer any kickoff time. It uses the explicit DFB local-time convention and the provider's timezone-aware UTC values.