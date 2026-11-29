# Football Charts fixture quarantine probe

- Retrieved: 2026-11-29T15:28:23.253057+00:00
- Status: **CANDIDATE_ONLY**
- API key used: False
- Requests: 15/15
- Successful league responses: 15/15
- Total fixtures: 202
- Fixtures in next seven source-calendar dates: 145
- Peak single-day count in the seven-date window: 69
- Dates with published fixtures in the seven-date window: 7/7
- Scheduled fixtures: 190
- Duplicate fixture rows: 0
- Provider-supplied kickoff_utc present: 0
- Kickoff UTC derived under documented contract: 202
- Provider model predictions present (not used): 186

## Per-competition results

| Target | API status | Fixtures | Scheduled | Next 7 dates | First date | Last date |
|---|---|---:|---:|---:|---|---|
| Premier League (premier) | OK | 25 | 21 | 22 | 2026-11-29 | 2026-12-06 |
| Championship (cha) | OK | 20 | 20 | 11 | 2026-12-04 | 2026-12-08 |
| La Liga (spain1) | OK | 14 | 14 | 9 | 2026-11-29 | 2026-12-07 |
| Segunda División (spain2) | OK | 13 | 13 | 7 | 2026-11-29 | 2026-12-07 |
| Bundesliga (germany1) | OK | 11 | 10 | 9 | 2026-11-29 | 2026-12-06 |
| 2. Bundesliga (germany2) | OK | 8 | 8 | 5 | 2026-12-04 | 2026-12-06 |
| Serie A (italy1) | OK | 15 | 14 | 9 | 2026-11-29 | 2026-12-07 |
| Serie B (italy2) | OK | 21 | 19 | 13 | 2026-11-29 | 2026-12-08 |
| Ligue 1 (france1) | OK | 12 | 11 | 9 | 2026-11-29 | 2026-12-06 |
| Ligue 2 (france2) | OK | 9 | 9 | 8 | 2026-12-04 | 2026-12-07 |
| Eredivisie (holland1) | OK | 13 | 11 | 9 | 2026-11-29 | 2026-12-06 |
| Primeira Liga (portugal1) | OK | 12 | 12 | 8 | 2026-11-29 | 2026-12-07 |
| Scottish Premiership (scot-premier) | OK | 13 | 12 | 12 | 2026-11-29 | 2026-12-07 |
| Süper Lig (turkey1) | OK | 8 | 8 | 6 | 2026-11-30 | 2026-12-07 |
| Saudi Pro League (saudi1) | OK | 8 | 8 | 8 | 2026-12-03 | 2026-12-05 |

## Quality and operating boundary

- Source match_date/time are retained unchanged; normalized kickoff UTC is derived under the provider's published UTC contract. Cross-competition empirical checks remain pending.
- Provider model probabilities are not imported.
- This is private quarantine collection only; no canonical ingestion, training or prediction.
- The free tier is personal/research only, not for public apps/sites/bots/channels.
- Fixture volume is descriptive only; no minimum daily or weekly fixture count is required.
