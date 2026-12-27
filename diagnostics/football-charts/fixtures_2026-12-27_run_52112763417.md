# Football Charts fixture quarantine probe

- Retrieved: 2026-12-27T13:04:46.207274+00:00
- Status: **CANDIDATE_ONLY**
- API key used: False
- Requests: 15/15
- Successful league responses: 15/15
- Total fixtures: 146
- Fixtures in next seven source-calendar dates: 104
- Peak single-day count in the seven-date window: 37
- Dates with published fixtures in the seven-date window: 7/7
- Scheduled fixtures: 144
- Duplicate fixture rows: 0
- Provider-supplied kickoff_utc present: 0
- Kickoff UTC derived under documented contract: 146
- Provider model predictions present (not used): 138

## Per-competition results

| Target | API status | Fixtures | Scheduled | Next 7 dates | First date | Last date |
|---|---|---:|---:|---:|---|---|
| Premier League (premier) | OK | 28 | 28 | 21 | 2026-12-27 | 2027-01-05 |
| Championship (cha) | OK | 24 | 24 | 24 | 2026-12-29 | 2027-01-01 |
| La Liga (spain1) | OK | 10 | 10 | 4 | 2027-01-02 | 2027-01-04 |
| Segunda División (spain2) | OK | 11 | 11 | 0 | 2027-01-03 | 2027-01-03 |
| Bundesliga (germany1) | OK | 0 | 0 | 0 | — | — |
| 2. Bundesliga (germany2) | OK | 0 | 0 | 0 | — | — |
| Serie A (italy1) | OK | 13 | 13 | 5 | 2027-01-02 | 2027-01-05 |
| Serie B (italy2) | OK | 9 | 8 | 9 | 2026-12-27 | 2026-12-27 |
| Ligue 1 (france1) | OK | 9 | 9 | 5 | 2027-01-02 | 2027-01-03 |
| Ligue 2 (france2) | OK | 9 | 9 | 8 | 2027-01-02 | 2027-01-04 |
| Eredivisie (holland1) | OK | 0 | 0 | 0 | — | — |
| Primeira Liga (portugal1) | OK | 11 | 11 | 8 | 2026-12-27 | 2027-01-04 |
| Scottish Premiership (scot-premier) | OK | 13 | 12 | 11 | 2026-12-27 | 2027-01-03 |
| Süper Lig (turkey1) | OK | 0 | 0 | 0 | — | — |
| Saudi Pro League (saudi1) | OK | 9 | 9 | 9 | 2026-12-31 | 2027-01-02 |

## Quality and operating boundary

- Source match_date/time are retained unchanged; normalized kickoff UTC is derived under the provider's published UTC contract. Cross-competition empirical checks remain pending.
- Provider model probabilities are not imported.
- This is private quarantine collection only; no canonical ingestion, training or prediction.
- The free tier is personal/research only, not for public apps/sites/bots/channels.
- Fixture volume is descriptive only; no minimum daily or weekly fixture count is required.
