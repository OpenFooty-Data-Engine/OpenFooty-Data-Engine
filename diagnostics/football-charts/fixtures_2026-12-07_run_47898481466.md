# Football Charts fixture quarantine probe

- Retrieved: 2026-12-07T19:06:45.498611+00:00
- Status: **CANDIDATE_ONLY**
- API key used: False
- Requests: 15/15
- Successful league responses: 15/15
- Total fixtures: 162
- Fixtures in next seven source-calendar dates: 151
- Peak single-day count in the seven-date window: 55
- Dates with published fixtures in the seven-date window: 7/7
- Scheduled fixtures: 160
- Duplicate fixture rows: 0
- Provider-supplied kickoff_utc present: 0
- Kickoff UTC derived under documented contract: 162
- Provider model predictions present (not used): 159

## Per-competition results

| Target | API status | Fixtures | Scheduled | Next 7 dates | First date | Last date |
|---|---|---:|---:|---:|---|---|
| Premier League (premier) | OK | 10 | 10 | 9 | 2026-12-12 | 2026-12-14 |
| Championship (cha) | OK | 24 | 24 | 24 | 2026-12-08 | 2026-12-13 |
| La Liga (spain1) | OK | 10 | 10 | 10 | 2026-12-07 | 2026-12-13 |
| Segunda División (spain2) | OK | 11 | 10 | 11 | 2026-12-07 | 2026-12-13 |
| Bundesliga (germany1) | OK | 8 | 8 | 8 | 2026-12-11 | 2026-12-13 |
| 2. Bundesliga (germany2) | OK | 8 | 8 | 8 | 2026-12-11 | 2026-12-13 |
| Serie A (italy1) | OK | 12 | 11 | 10 | 2026-12-07 | 2026-12-14 |
| Serie B (italy2) | OK | 16 | 16 | 16 | 2026-12-08 | 2026-12-12 |
| Ligue 1 (france1) | OK | 9 | 9 | 9 | 2026-12-11 | 2026-12-13 |
| Ligue 2 (france2) | OK | 10 | 10 | 9 | 2026-12-07 | 2026-12-14 |
| Eredivisie (holland1) | OK | 9 | 9 | 9 | 2026-12-12 | 2026-12-13 |
| Primeira Liga (portugal1) | OK | 9 | 9 | 8 | 2026-12-07 | 2026-12-14 |
| Scottish Premiership (scot-premier) | OK | 7 | 7 | 7 | 2026-12-07 | 2026-12-13 |
| Süper Lig (turkey1) | OK | 6 | 6 | 5 | 2026-12-12 | 2026-12-14 |
| Saudi Pro League (saudi1) | OK | 13 | 13 | 8 | 2026-12-10 | 2026-12-16 |

## Quality and operating boundary

- Source match_date/time are retained unchanged; normalized kickoff UTC is derived under the provider's published UTC contract. Cross-competition empirical checks remain pending.
- Provider model probabilities are not imported.
- This is private quarantine collection only; no canonical ingestion, training or prediction.
- The free tier is personal/research only, not for public apps/sites/bots/channels.
- Fixture volume is descriptive only; no minimum daily or weekly fixture count is required.
