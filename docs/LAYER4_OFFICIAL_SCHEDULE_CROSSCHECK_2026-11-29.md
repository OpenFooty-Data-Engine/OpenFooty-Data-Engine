# Layer 4 official fixture schedule cross-check — 29 November 2026

**Scope:** 12 three-source candidate fixtures for 29 November–6 December 2026. Checked against official competition or club schedules on 29 November 2026. This is an offline evidence review; no provider API calls were made.

## Result

- Official schedules corroborate the existence of all **12/12** candidate fixtures.
- football-data.org and Football Charts kickoff values match the official schedules on **12/12** after applying only the timezone conversions explicitly supported by the official schedule context.
- OpenFootball has a local kickoff clock on 9/12 fixtures: **2 match**, **7 mismatch**, and **3 are missing**.

This is a field-level quality failure for the OpenFootball kickoff-clock field in this sample. It does not justify rejecting all OpenFootball fixture identity data globally.

## OpenFootball kickoff findings

| Competition | Fixture | Official schedule time | OpenFootball time | Finding |
|---|---|---:|---:|---|
| Bundesliga | SC Freiburg vs RB Leipzig | 15:30 CET | 15:30 | Match |
| Bundesliga | Eintracht Frankfurt vs Werder Bremen | 18:30 CET | Missing | Missing |
| Championship | Watford vs Millwall | 12:30 GMT | 15:00 | Mismatch (+150 min) |
| Premier League | Aston Villa vs Everton | 20:15 GMT | 20:00 | Mismatch (-15 min) |
| Premier League | Brentford vs Arsenal | 20:15 GMT | 20:00 | Mismatch (-15 min) |
| Premier League | Chelsea vs Crystal Palace | 19:30 GMT | 20:00 | Mismatch (+30 min) |
| Premier League | Liverpool vs Sunderland | 19:30 GMT | 20:00 | Mismatch (+30 min) |
| Premier League | Aston Villa vs Crystal Palace | 15:00 GMT | 15:00 | Match |
| Premier League | Brentford vs Manchester City | 20:00 GMT | 15:00 | Mismatch (-300 min) |
| Premier League | Chelsea vs Liverpool | 12:30 GMT | 15:00 | Mismatch (+150 min) |
| Ligue 1 | Paris FC vs Le Mans | 20:45 CET | Missing | Missing |
| Serie A | Roma vs Monza | 18:00 CET | Missing | Missing |

Differences above compare the OpenFootball local clock with the official local kickoff clock. Positive means the OpenFootball time is later; negative means it is earlier.

## Source interpretation

- **Premier League:** its 19 October 2026 fixture-amendment notice states that all listed times are GMT and that fixtures without another time shown default to 15:00. It confirms all seven Premier League fixtures in this sample.
- **Bundesliga:** the DFB Datencenter lists Freiburg–Leipzig at 15:30 on 29 November and Frankfurt–Werder at 18:30 on 5 December. These are German local times (CET); the corresponding UTC values are 14:30 and 17:30.
- **Championship:** the EFL's published TV selections list Watford–Millwall at 12:30 on 5 December. Millwall's own fixture list independently shows the same pairing and time.
- **Ligue 1:** the LFP's Matchday 13 schedule lists Paris FC–Le Mans at 20:45 on 5 December. This is France local time (CET), corresponding to 19:45 UTC.
- **Serie A:** AS Roma's official club schedule states Roma–Monza at 18:00 CET on 29 November, corresponding to 17:00 UTC. The Lega Serie A calendar result also lists 17:00, but the timezone is not stated in the retrieved content; that value is retained as a secondary official observation, not used to infer the timezone.

## Official sources

1. Premier League, [Fixture amendments for Premier League matches in December](https://www.premierleague.com/en/news/4743152/fixture-amendments-for-premier-league-matches-in-december), published 19 October 2026.
2. DFB Datencenter, [Bundesliga Matchday 11](https://datencenter.dfb.de/datencenter/bundesliga/2026-2027/11) and [Matchday 12](https://datencenter.dfb.de/datencenter/bundesliga/2026-2027/12).
3. The English Football League, [See the latest Sky Sports TV selections](https://www.efl.com/news/2026/july/30/see-the-latest-sky-sports-tv-selections/), published 30 July 2026; Millwall FC, [First-team fixtures](https://www.millwallfc.co.uk/matches/first-team).
4. Ligue 1 / LFP, [TV programming for Matchdays 13–18](https://ligue1.com/en/articles/l1_article_5979-programmation-tv-de-la-j13-a-la-j18), published 20 October 2026.
5. AS Roma, [Serie A and Coppa Italia fixtures from 29 November to 12 January](https://www.asroma.com/en/news/75998/serie-a-and-coppa-italia-as-romas-fixtures-from-29-november-to-12-january), published 25 September 2026; Lega Serie A, [Calendar and results](https://en.legaseriea.it/serie-a/fixtures-results).

## Layer 4 decision

**Do not promote or ingest these records into canonical production tables from this report alone.**

1. Keep fixture identity as a candidate until the normal entity and schedule acceptance gates pass.
2. Hold OpenFootball kickoff-clock values from prediction use pending a wider source-level timezone and schedule audit.
3. Preserve OpenFootball raw values and provenance; do not silently overwrite or globally remap the provider.
4. Continue independent comparison of football-data.org and Football Charts; their agreement does not prove their upstream data pipelines are independent.
5. Continue lifecycle, cancellation, postponement, duplicate, coverage and daily-volume validation.

No source promotion, canonical write, provider activation, training, prediction or model-weight change was performed.

Machine-readable evidence: `diagnostics/layer4_official_schedule_crosscheck_2026-11-29.json`.
