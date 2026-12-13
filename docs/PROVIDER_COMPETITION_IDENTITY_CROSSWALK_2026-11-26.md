# Provider competition identity crosswalk — 26 November 2026

A competition name is not a globally unique identity. Generic labels such as "Premier League" and "Primera División" must not be mapped by name alone.

- Highlightly records preserve and require the row's country name.
- football-data.org records preserve and require the competition area/country.
- DataSportsAPI fixture summaries do not consistently expose competition country. Only explicit native competition IDs are mapped; unknown IDs remain unmapped.
- If country/region or a native ID is missing or ambiguous, the target competition remains null.
- This is a quarantine classification aid, not proof of official schedule accuracy, source independence or canonical/model readiness.

## DataSportsAPI IDs observed in the 26 November qualification artifact

| Native competition ID | Target competition |
|---|---|
| 195828 | Premier League |
| 168200 | Championship |
| 4408 | La Liga |
| 172802 | Segunda División |
| 195937 | Bundesliga |
| 132906 | 2. Bundesliga |
| 195910 | Serie A |
| 195923 | Serie B |
| 195793 | Ligue 1 |
| 43443 | UEFA Europa League |
| 38322 | UEFA Conference League |
| 130128 | Premiership |
| 195250 | Saudi Pro League |

These IDs were observed in the qualification artifact and reviewed against fixture records, known participating clubs and cross-provider overlaps where available. They remain a quarantine crosswalk. Other IDs sharing generic competition names, including the Paraguay "Primera División" and unrelated "Premier League" competitions, are deliberately unmapped.

Regression tests cover country-specific mapping, false-positive examples, Spanish LaLiga 2, UEFA Europe, DataSportsAPI native IDs and Highlightly country preservation.
