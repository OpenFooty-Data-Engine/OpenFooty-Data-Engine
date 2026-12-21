# Football Charts fixture quarantine probe

- Retrieved: 2026-12-21T15:00:00.935697+00:00
- Status: **CANDIDATE_ONLY**
- API key used: False
- Requests: 15/15
- Successful league responses: 15/15
- Total fixtures: 83
- Fixtures in next seven source-calendar dates: 49
- Peak single-day count in the seven-date window: 25
- Dates with published fixtures in the seven-date window: 4/7
- Scheduled fixtures: 83
- Duplicate fixture rows: 0
- Provider-supplied kickoff_utc present: 0
- Kickoff UTC derived under documented contract: 83
- Provider model predictions present (not used): 69

## Per-competition results

| Target | API status | Fixtures | Scheduled | Next 7 dates | First date | Last date |
|---|---|---:|---:|---:|---|---|
| Premier League (premier) | OK | 21 | 21 | 11 | 2026-12-21 | 2026-12-30 |
| Championship (cha) | OK | 24 | 24 | 12 | 2026-12-26 | 2026-12-29 |
| La Liga (spain1) | OK | 1 | 1 | 1 | 2026-12-21 | 2026-12-21 |
| Segunda División (spain2) | OK | 1 | 1 | 1 | 2026-12-21 | 2026-12-21 |
| Bundesliga (germany1) | OK | 0 | 0 | 0 | — | — |
| 2. Bundesliga (germany2) | OK | 0 | 0 | 0 | — | — |
| Serie A (italy1) | OK | 0 | 0 | 0 | — | — |
| Serie B (italy2) | OK | 10 | 10 | 10 | 2026-12-26 | 2026-12-27 |
| Ligue 1 (france1) | OK | 0 | 0 | 0 | — | — |
| Ligue 2 (france2) | OK | 0 | 0 | 0 | — | — |
| Eredivisie (holland1) | OK | 0 | 0 | 0 | — | — |
| Primeira Liga (portugal1) | OK | 11 | 11 | 5 | 2026-12-21 | 2026-12-30 |
| Scottish Premiership (scot-premier) | OK | 12 | 12 | 6 | 2026-12-26 | 2026-12-30 |
| Süper Lig (turkey1) | OK | 1 | 1 | 1 | 2026-12-21 | 2026-12-21 |
| Saudi Pro League (saudi1) | OK | 2 | 2 | 2 | 2026-12-21 | 2026-12-21 |

## Quality and operating boundary

- Source match_date/time are retained unchanged; normalized kickoff UTC is derived under the provider's published UTC contract. Cross-competition empirical checks remain pending.
- Provider model probabilities are not imported.
- This is private quarantine collection only; no canonical ingestion, training or prediction.
- The free tier is personal/research only, not for public apps/sites/bots/channels.
- Fixture volume is descriptive only; no minimum daily or weekly fixture count is required.
