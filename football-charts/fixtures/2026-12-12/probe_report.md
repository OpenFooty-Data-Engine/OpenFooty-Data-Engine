# Football Charts fixture quarantine probe

- Retrieved: 2026-12-12T22:00:06.718736+00:00
- Status: **CANDIDATE_ONLY**
- API key used: False
- Requests: 15/15
- Successful league responses: 15/15
- Total fixtures: 185
- Fixtures in next seven source-calendar dates: 81
- Peak single-day count in the seven-date window: 50
- Dates with published fixtures in the seven-date window: 7/7
- Scheduled fixtures: 181
- Duplicate fixture rows: 0
- Provider-supplied kickoff_utc present: 0
- Kickoff UTC derived under documented contract: 185
- Provider model predictions present (not used): 181

## Per-competition results

| Target | API status | Fixtures | Scheduled | Next 7 dates | First date | Last date |
|---|---|---:|---:|---:|---|---|
| Premier League (premier) | OK | 16 | 16 | 6 | 2026-12-13 | 2026-12-21 |
| Championship (cha) | OK | 13 | 13 | 2 | 2026-12-13 | 2026-12-19 |
| La Liga (spain1) | OK | 16 | 15 | 6 | 2026-12-12 | 2026-12-21 |
| Segunda División (spain2) | OK | 18 | 17 | 7 | 2026-12-12 | 2026-12-21 |
| Bundesliga (germany1) | OK | 12 | 12 | 4 | 2026-12-13 | 2026-12-20 |
| 2. Bundesliga (germany2) | OK | 12 | 12 | 5 | 2026-12-13 | 2026-12-20 |
| Serie A (italy1) | OK | 16 | 16 | 8 | 2026-12-13 | 2026-12-20 |
| Serie B (italy2) | OK | 15 | 15 | 6 | 2026-12-13 | 2026-12-20 |
| Ligue 1 (france1) | OK | 3 | 3 | 3 | 2026-12-13 | 2026-12-13 |
| Ligue 2 (france2) | OK | 1 | 1 | 1 | 2026-12-14 | 2026-12-14 |
| Eredivisie (holland1) | OK | 16 | 15 | 8 | 2026-12-12 | 2026-12-20 |
| Primeira Liga (portugal1) | OK | 15 | 14 | 6 | 2026-12-12 | 2026-12-20 |
| Scottish Premiership (scot-premier) | OK | 9 | 9 | 3 | 2026-12-13 | 2026-12-20 |
| Süper Lig (turkey1) | OK | 14 | 14 | 7 | 2026-12-13 | 2026-12-21 |
| Saudi Pro League (saudi1) | OK | 9 | 9 | 9 | 2026-12-15 | 2026-12-18 |

## Quality and operating boundary

- Source match_date/time are retained unchanged; normalized kickoff UTC is derived under the provider's published UTC contract. Cross-competition empirical checks remain pending.
- Provider model probabilities are not imported.
- This is private quarantine collection only; no canonical ingestion, training or prediction.
- The free tier is personal/research only, not for public apps/sites/bots/channels.
- Fixture volume is descriptive only; no minimum daily or weekly fixture count is required.
