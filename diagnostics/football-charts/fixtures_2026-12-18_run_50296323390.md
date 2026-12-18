# Football Charts fixture quarantine probe

- Retrieved: 2026-12-18T12:34:56.869059+00:00
- Status: **CANDIDATE_ONLY**
- API key used: False
- Requests: 15/15
- Successful league responses: 15/15
- Total fixtures: 157
- Fixtures in next seven source-calendar dates: 118
- Peak single-day count in the seven-date window: 56
- Dates with published fixtures in the seven-date window: 5/7
- Scheduled fixtures: 157
- Duplicate fixture rows: 0
- Provider-supplied kickoff_utc present: 0
- Kickoff UTC derived under documented contract: 157
- Provider model predictions present (not used): 143

## Per-competition results

| Target | API status | Fixtures | Scheduled | Next 7 dates | First date | Last date |
|---|---|---:|---:|---:|---|---|
| Premier League (premier) | OK | 20 | 20 | 10 | 2026-12-19 | 2026-12-27 |
| Championship (cha) | OK | 24 | 24 | 12 | 2026-12-18 | 2026-12-26 |
| La Liga (spain1) | OK | 10 | 10 | 10 | 2026-12-19 | 2026-12-21 |
| Segunda División (spain2) | OK | 11 | 11 | 11 | 2026-12-19 | 2026-12-21 |
| Bundesliga (germany1) | OK | 9 | 9 | 9 | 2026-12-18 | 2026-12-20 |
| 2. Bundesliga (germany2) | OK | 9 | 9 | 9 | 2026-12-18 | 2026-12-20 |
| Serie A (italy1) | OK | 10 | 10 | 10 | 2026-12-18 | 2026-12-20 |
| Serie B (italy2) | OK | 20 | 20 | 10 | 2026-12-18 | 2026-12-27 |
| Ligue 1 (france1) | OK | 0 | 0 | 0 | — | — |
| Ligue 2 (france2) | OK | 0 | 0 | 0 | — | — |
| Eredivisie (holland1) | OK | 9 | 9 | 9 | 2026-12-18 | 2026-12-20 |
| Primeira Liga (portugal1) | OK | 10 | 10 | 9 | 2026-12-19 | 2026-12-27 |
| Scottish Premiership (scot-premier) | OK | 12 | 12 | 6 | 2026-12-19 | 2026-12-27 |
| Süper Lig (turkey1) | OK | 9 | 9 | 9 | 2026-12-18 | 2026-12-21 |
| Saudi Pro League (saudi1) | OK | 4 | 4 | 4 | 2026-12-18 | 2026-12-21 |

## Quality and operating boundary

- Source match_date/time are retained unchanged; normalized kickoff UTC is derived under the provider's published UTC contract. Cross-competition empirical checks remain pending.
- Provider model probabilities are not imported.
- This is private quarantine collection only; no canonical ingestion, training or prediction.
- The free tier is personal/research only, not for public apps/sites/bots/channels.
- Fixture volume is descriptive only; no minimum daily or weekly fixture count is required.
