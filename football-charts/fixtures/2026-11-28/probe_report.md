# Football Charts fixture quarantine probe

- Retrieved: 2026-11-28T07:20:05.388327+00:00
- Status: **CANDIDATE_ONLY**
- API key used: False
- Requests: 15/15
- Successful league responses: 15/15
- Total fixtures: 248
- Fixtures in next seven source-calendar dates: 138
- Peak single-day count in the seven-date window: 53
- Dates with published fixtures in the seven-date window: 7/7
- Scheduled fixtures: 248
- Duplicate fixture rows: 0
- Provider-supplied kickoff_utc present: 0
- Kickoff UTC derived under documented contract: 248
- Provider model predictions present (not used): 240

## Per-competition results

| Target | API status | Fixtures | Scheduled | Next 7 dates | First date | Last date |
|---|---|---:|---:|---:|---|---|
| Premier League (premier) | OK | 29 | 29 | 19 | 2026-11-28 | 2026-12-06 |
| Championship (cha) | OK | 23 | 23 | 12 | 2026-11-28 | 2026-12-06 |
| La Liga (spain1) | OK | 19 | 19 | 11 | 2026-11-28 | 2026-12-07 |
| Segunda División (spain2) | OK | 19 | 19 | 9 | 2026-11-28 | 2026-12-07 |
| Bundesliga (germany1) | OK | 15 | 15 | 8 | 2026-11-28 | 2026-12-06 |
| 2. Bundesliga (germany2) | OK | 14 | 14 | 7 | 2026-11-28 | 2026-12-06 |
| Serie A (italy1) | OK | 19 | 19 | 10 | 2026-11-28 | 2026-12-07 |
| Serie B (italy2) | OK | 16 | 16 | 8 | 2026-11-28 | 2026-12-05 |
| Ligue 1 (france1) | OK | 17 | 17 | 9 | 2026-11-28 | 2026-12-06 |
| Ligue 2 (france2) | OK | 9 | 9 | 5 | 2026-12-04 | 2026-12-07 |
| Eredivisie (holland1) | OK | 17 | 17 | 9 | 2026-11-28 | 2026-12-06 |
| Primeira Liga (portugal1) | OK | 15 | 15 | 8 | 2026-11-28 | 2026-12-07 |
| Scottish Premiership (scot-premier) | OK | 18 | 18 | 12 | 2026-11-28 | 2026-12-07 |
| Süper Lig (turkey1) | OK | 10 | 10 | 5 | 2026-11-28 | 2026-12-07 |
| Saudi Pro League (saudi1) | OK | 8 | 8 | 6 | 2026-12-03 | 2026-12-05 |

## Quality and operating boundary

- Source match_date/time are retained unchanged; normalized kickoff UTC is derived under the provider's published UTC contract. Cross-competition empirical checks remain pending.
- Provider model probabilities are not imported.
- This is private quarantine collection only; no canonical ingestion, training or prediction.
- The free tier is personal/research only, not for public apps/sites/bots/channels.
- Fixture volume is descriptive only; no minimum daily or weekly fixture count is required.
