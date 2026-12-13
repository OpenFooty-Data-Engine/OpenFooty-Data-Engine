# Football Charts fixture quarantine probe

- Retrieved: 2026-12-13T21:24:15.233704+00:00
- Status: **CANDIDATE_ONLY**
- API key used: False
- Requests: 15/15
- Successful league responses: 15/15
- Total fixtures: 139
- Fixtures in next seven source-calendar dates: 89
- Peak single-day count in the seven-date window: 54
- Dates with published fixtures in the seven-date window: 7/7
- Scheduled fixtures: 134
- Duplicate fixture rows: 0
- Provider-supplied kickoff_utc present: 0
- Kickoff UTC derived under documented contract: 139
- Provider model predictions present (not used): 139

## Per-competition results

| Target | API status | Fixtures | Scheduled | Next 7 dates | First date | Last date |
|---|---|---:|---:|---:|---|---|
| Premier League (premier) | OK | 11 | 11 | 6 | 2026-12-14 | 2026-12-21 |
| Championship (cha) | OK | 12 | 12 | 12 | 2026-12-18 | 2026-12-19 |
| La Liga (spain1) | OK | 12 | 11 | 6 | 2026-12-13 | 2026-12-21 |
| Segunda División (spain2) | OK | 13 | 12 | 7 | 2026-12-13 | 2026-12-21 |
| Bundesliga (germany1) | OK | 9 | 9 | 6 | 2026-12-18 | 2026-12-20 |
| 2. Bundesliga (germany2) | OK | 9 | 9 | 6 | 2026-12-18 | 2026-12-20 |
| Serie A (italy1) | OK | 13 | 12 | 8 | 2026-12-13 | 2026-12-20 |
| Serie B (italy2) | OK | 10 | 10 | 8 | 2026-12-18 | 2026-12-20 |
| Ligue 1 (france1) | OK | 1 | 0 | 1 | 2026-12-13 | 2026-12-13 |
| Ligue 2 (france2) | OK | 1 | 1 | 1 | 2026-12-14 | 2026-12-14 |
| Eredivisie (holland1) | OK | 10 | 10 | 5 | 2026-12-13 | 2026-12-20 |
| Primeira Liga (portugal1) | OK | 11 | 10 | 2 | 2026-12-13 | 2026-12-20 |
| Scottish Premiership (scot-premier) | OK | 8 | 8 | 6 | 2026-12-13 | 2026-12-20 |
| Süper Lig (turkey1) | OK | 10 | 10 | 6 | 2026-12-14 | 2026-12-21 |
| Saudi Pro League (saudi1) | OK | 9 | 9 | 9 | 2026-12-15 | 2026-12-18 |

## Quality and operating boundary

- Source match_date/time are retained unchanged; normalized kickoff UTC is derived under the provider's published UTC contract. Cross-competition empirical checks remain pending.
- Provider model probabilities are not imported.
- This is private quarantine collection only; no canonical ingestion, training or prediction.
- The free tier is personal/research only, not for public apps/sites/bots/channels.
- Fixture volume is descriptive only; no minimum daily or weekly fixture count is required.
