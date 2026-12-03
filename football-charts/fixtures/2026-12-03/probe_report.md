# Football Charts fixture quarantine probe

- Retrieved: 2026-12-03T07:04:16.966146+00:00
- Status: **CANDIDATE_ONLY**
- API key used: False
- Requests: 15/15
- Successful league responses: 15/15
- Total fixtures: 221
- Fixtures in next seven source-calendar dates: 151
- Peak single-day count in the seven-date window: 67
- Dates with published fixtures in the seven-date window: 7/7
- Scheduled fixtures: 221
- Duplicate fixture rows: 0
- Provider-supplied kickoff_utc present: 0
- Kickoff UTC derived under documented contract: 221
- Provider model predictions present (not used): 153

## Per-competition results

| Target | API status | Fixtures | Scheduled | Next 7 dates | First date | Last date |
|---|---|---:|---:|---:|---|---|
| Premier League (premier) | OK | 15 | 15 | 11 | 2026-12-03 | 2026-12-12 |
| Championship (cha) | OK | 35 | 35 | 24 | 2026-12-04 | 2026-12-12 |
| La Liga (spain1) | OK | 9 | 9 | 9 | 2026-12-04 | 2026-12-07 |
| Segunda División (spain2) | OK | 10 | 10 | 10 | 2026-12-05 | 2026-12-07 |
| Bundesliga (germany1) | OK | 13 | 13 | 8 | 2026-12-04 | 2026-12-12 |
| 2. Bundesliga (germany2) | OK | 14 | 14 | 8 | 2026-12-04 | 2026-12-12 |
| Serie A (italy1) | OK | 14 | 14 | 10 | 2026-12-04 | 2026-12-12 |
| Serie B (italy2) | OK | 24 | 24 | 16 | 2026-12-04 | 2026-12-12 |
| Ligue 1 (france1) | OK | 15 | 15 | 9 | 2026-12-04 | 2026-12-12 |
| Ligue 2 (france2) | OK | 17 | 17 | 9 | 2026-12-04 | 2026-12-12 |
| Eredivisie (holland1) | OK | 12 | 12 | 9 | 2026-12-04 | 2026-12-12 |
| Primeira Liga (portugal1) | OK | 12 | 12 | 8 | 2026-12-04 | 2026-12-12 |
| Scottish Premiership (scot-premier) | OK | 9 | 9 | 6 | 2026-12-05 | 2026-12-12 |
| Süper Lig (turkey1) | OK | 8 | 8 | 6 | 2026-12-04 | 2026-12-12 |
| Saudi Pro League (saudi1) | OK | 14 | 14 | 8 | 2026-12-03 | 2026-12-12 |

## Quality and operating boundary

- Source match_date/time are retained unchanged; normalized kickoff UTC is derived under the provider's published UTC contract. Cross-competition empirical checks remain pending.
- Provider model probabilities are not imported.
- This is private quarantine collection only; no canonical ingestion, training or prediction.
- The free tier is personal/research only, not for public apps/sites/bots/channels.
- Fixture volume is descriptive only; no minimum daily or weekly fixture count is required.
