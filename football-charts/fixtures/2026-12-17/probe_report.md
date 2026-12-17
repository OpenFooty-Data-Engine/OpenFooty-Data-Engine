# Football Charts fixture quarantine probe

- Retrieved: 2026-12-17T12:54:25.270703+00:00
- Status: **CANDIDATE_ONLY**
- API key used: False
- Requests: 15/15
- Successful league responses: 15/15
- Total fixtures: 143
- Fixtures in next seven source-calendar dates: 118
- Peak single-day count in the seven-date window: 56
- Dates with published fixtures in the seven-date window: 6/7
- Scheduled fixtures: 143
- Duplicate fixture rows: 0
- Provider-supplied kickoff_utc present: 0
- Kickoff UTC derived under documented contract: 143
- Provider model predictions present (not used): 118

## Per-competition results

| Target | API status | Fixtures | Scheduled | Next 7 dates | First date | Last date |
|---|---|---:|---:|---:|---|---|
| Premier League (premier) | OK | 17 | 17 | 10 | 2026-12-19 | 2026-12-26 |
| Championship (cha) | OK | 24 | 24 | 12 | 2026-12-18 | 2026-12-26 |
| La Liga (spain1) | OK | 10 | 10 | 10 | 2026-12-19 | 2026-12-21 |
| Segunda División (spain2) | OK | 11 | 11 | 11 | 2026-12-19 | 2026-12-21 |
| Bundesliga (germany1) | OK | 9 | 9 | 9 | 2026-12-18 | 2026-12-20 |
| 2. Bundesliga (germany2) | OK | 9 | 9 | 9 | 2026-12-18 | 2026-12-20 |
| Serie A (italy1) | OK | 10 | 10 | 10 | 2026-12-18 | 2026-12-20 |
| Serie B (italy2) | OK | 11 | 11 | 10 | 2026-12-18 | 2026-12-26 |
| Ligue 1 (france1) | OK | 0 | 0 | 0 | — | — |
| Ligue 2 (france2) | OK | 0 | 0 | 0 | — | — |
| Eredivisie (holland1) | OK | 9 | 9 | 9 | 2026-12-18 | 2026-12-20 |
| Primeira Liga (portugal1) | OK | 9 | 9 | 9 | 2026-12-19 | 2026-12-22 |
| Scottish Premiership (scot-premier) | OK | 11 | 11 | 6 | 2026-12-19 | 2026-12-26 |
| Süper Lig (turkey1) | OK | 9 | 9 | 9 | 2026-12-18 | 2026-12-21 |
| Saudi Pro League (saudi1) | OK | 4 | 4 | 4 | 2026-12-17 | 2026-12-18 |

## Quality and operating boundary

- Source match_date/time are retained unchanged; normalized kickoff UTC is derived under the provider's published UTC contract. Cross-competition empirical checks remain pending.
- Provider model probabilities are not imported.
- This is private quarantine collection only; no canonical ingestion, training or prediction.
- The free tier is personal/research only, not for public apps/sites/bots/channels.
- Fixture volume is descriptive only; no minimum daily or weekly fixture count is required.
