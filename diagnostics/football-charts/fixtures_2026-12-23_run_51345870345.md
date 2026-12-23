# Football Charts fixture quarantine probe

- Retrieved: 2026-12-23T13:38:20.316395+00:00
- Status: **CANDIDATE_ONLY**
- API key used: False
- Requests: 15/15
- Successful league responses: 15/15
- Total fixtures: 92
- Fixtures in next seven source-calendar dates: 59
- Peak single-day count in the seven-date window: 25
- Dates with published fixtures in the seven-date window: 4/7
- Scheduled fixtures: 92
- Duplicate fixture rows: 0
- Provider-supplied kickoff_utc present: 0
- Kickoff UTC derived under documented contract: 92
- Provider model predictions present (not used): 76

## Per-competition results

| Target | API status | Fixtures | Scheduled | Next 7 dates | First date | Last date |
|---|---|---:|---:|---:|---|---|
| Premier League (premier) | OK | 21 | 21 | 13 | 2026-12-26 | 2027-01-01 |
| Championship (cha) | OK | 36 | 36 | 24 | 2026-12-26 | 2027-01-01 |
| La Liga (spain1) | OK | 0 | 0 | 0 | — | — |
| Segunda División (spain2) | OK | 0 | 0 | 0 | — | — |
| Bundesliga (germany1) | OK | 0 | 0 | 0 | — | — |
| 2. Bundesliga (germany2) | OK | 0 | 0 | 0 | — | — |
| Serie A (italy1) | OK | 0 | 0 | 0 | — | — |
| Serie B (italy2) | OK | 10 | 10 | 10 | 2026-12-26 | 2026-12-27 |
| Ligue 1 (france1) | OK | 0 | 0 | 0 | — | — |
| Ligue 2 (france2) | OK | 0 | 0 | 0 | — | — |
| Eredivisie (holland1) | OK | 0 | 0 | 0 | — | — |
| Primeira Liga (portugal1) | OK | 7 | 7 | 6 | 2026-12-27 | 2026-12-30 |
| Scottish Premiership (scot-premier) | OK | 12 | 12 | 6 | 2026-12-26 | 2026-12-30 |
| Süper Lig (turkey1) | OK | 0 | 0 | 0 | — | — |
| Saudi Pro League (saudi1) | OK | 6 | 6 | 0 | 2026-12-31 | 2027-01-01 |

## Quality and operating boundary

- Source match_date/time are retained unchanged; normalized kickoff UTC is derived under the provider's published UTC contract. Cross-competition empirical checks remain pending.
- Provider model probabilities are not imported.
- This is private quarantine collection only; no canonical ingestion, training or prediction.
- The free tier is personal/research only, not for public apps/sites/bots/channels.
- Fixture volume is descriptive only; no minimum daily or weekly fixture count is required.
