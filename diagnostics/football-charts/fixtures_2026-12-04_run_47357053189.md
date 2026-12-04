# Football Charts fixture quarantine probe

- Retrieved: 2026-12-04T14:44:07.357174+00:00
- Status: **CANDIDATE_ONLY**
- API key used: False
- Requests: 15/15
- Successful league responses: 15/15
- Total fixtures: 271
- Fixtures in next seven source-calendar dates: 149
- Peak single-day count in the seven-date window: 64
- Dates with published fixtures in the seven-date window: 7/7
- Scheduled fixtures: 269
- Duplicate fixture rows: 0
- Provider-supplied kickoff_utc present: 0
- Kickoff UTC derived under documented contract: 271
- Provider model predictions present (not used): 219

## Per-competition results

| Target | API status | Fixtures | Scheduled | Next 7 dates | First date | Last date |
|---|---|---:|---:|---:|---|---|
| Premier League (premier) | OK | 19 | 19 | 10 | 2026-12-05 | 2026-12-13 |
| Championship (cha) | OK | 36 | 36 | 24 | 2026-12-04 | 2026-12-13 |
| La Liga (spain1) | OK | 18 | 18 | 9 | 2026-12-04 | 2026-12-13 |
| Segunda División (spain2) | OK | 20 | 20 | 10 | 2026-12-05 | 2026-12-13 |
| Bundesliga (germany1) | OK | 16 | 16 | 8 | 2026-12-04 | 2026-12-13 |
| 2. Bundesliga (germany2) | OK | 16 | 16 | 8 | 2026-12-04 | 2026-12-13 |
| Serie A (italy1) | OK | 18 | 18 | 10 | 2026-12-04 | 2026-12-13 |
| Serie B (italy2) | OK | 24 | 24 | 16 | 2026-12-04 | 2026-12-12 |
| Ligue 1 (france1) | OK | 18 | 18 | 9 | 2026-12-04 | 2026-12-13 |
| Ligue 2 (france2) | OK | 17 | 17 | 9 | 2026-12-04 | 2026-12-12 |
| Eredivisie (holland1) | OK | 18 | 18 | 9 | 2026-12-04 | 2026-12-13 |
| Primeira Liga (portugal1) | OK | 15 | 15 | 8 | 2026-12-04 | 2026-12-13 |
| Scottish Premiership (scot-premier) | OK | 12 | 12 | 6 | 2026-12-05 | 2026-12-13 |
| Süper Lig (turkey1) | OK | 11 | 11 | 6 | 2026-12-04 | 2026-12-13 |
| Saudi Pro League (saudi1) | OK | 13 | 11 | 7 | 2026-12-04 | 2026-12-12 |

## Quality and operating boundary

- Source match_date/time are retained unchanged; normalized kickoff UTC is derived under the provider's published UTC contract. Cross-competition empirical checks remain pending.
- Provider model probabilities are not imported.
- This is private quarantine collection only; no canonical ingestion, training or prediction.
- The free tier is personal/research only, not for public apps/sites/bots/channels.
- Fixture volume is descriptive only; no minimum daily or weekly fixture count is required.
