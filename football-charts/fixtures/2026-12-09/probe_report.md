# Football Charts fixture quarantine probe

- Retrieved: 2026-12-09T20:45:11.639280+00:00
- Status: **CANDIDATE_ONLY**
- API key used: False
- Requests: 15/15
- Successful league responses: 15/15
- Total fixtures: 168
- Fixtures in next seven source-calendar dates: 151
- Peak single-day count in the seven-date window: 62
- Dates with published fixtures in the seven-date window: 7/7
- Scheduled fixtures: 160
- Duplicate fixture rows: 0
- Provider-supplied kickoff_utc present: 0
- Kickoff UTC derived under documented contract: 168
- Provider model predictions present (not used): 156

## Per-competition results

| Target | API status | Fixtures | Scheduled | Next 7 dates | First date | Last date |
|---|---|---:|---:|---:|---|---|
| Premier League (premier) | OK | 10 | 10 | 10 | 2026-12-12 | 2026-12-14 |
| Championship (cha) | OK | 17 | 13 | 16 | 2026-12-09 | 2026-12-18 |
| La Liga (spain1) | OK | 10 | 10 | 10 | 2026-12-11 | 2026-12-14 |
| Segunda División (spain2) | OK | 11 | 11 | 11 | 2026-12-11 | 2026-12-14 |
| Bundesliga (germany1) | OK | 10 | 10 | 9 | 2026-12-11 | 2026-12-18 |
| 2. Bundesliga (germany2) | OK | 11 | 11 | 9 | 2026-12-11 | 2026-12-18 |
| Serie A (italy1) | OK | 12 | 12 | 10 | 2026-12-11 | 2026-12-18 |
| Serie B (italy2) | OK | 15 | 11 | 14 | 2026-12-09 | 2026-12-18 |
| Ligue 1 (france1) | OK | 9 | 9 | 9 | 2026-12-11 | 2026-12-13 |
| Ligue 2 (france2) | OK | 9 | 9 | 9 | 2026-12-11 | 2026-12-14 |
| Eredivisie (holland1) | OK | 10 | 10 | 9 | 2026-12-12 | 2026-12-18 |
| Primeira Liga (portugal1) | OK | 9 | 9 | 9 | 2026-12-11 | 2026-12-14 |
| Scottish Premiership (scot-premier) | OK | 6 | 6 | 6 | 2026-12-12 | 2026-12-13 |
| Süper Lig (turkey1) | OK | 11 | 11 | 9 | 2026-12-11 | 2026-12-18 |
| Saudi Pro League (saudi1) | OK | 18 | 18 | 11 | 2026-12-10 | 2026-12-18 |

## Quality and operating boundary

- Source match_date/time are retained unchanged; normalized kickoff UTC is derived under the provider's published UTC contract. Cross-competition empirical checks remain pending.
- Provider model probabilities are not imported.
- This is private quarantine collection only; no canonical ingestion, training or prediction.
- The free tier is personal/research only, not for public apps/sites/bots/channels.
- Fixture volume is descriptive only; no minimum daily or weekly fixture count is required.
