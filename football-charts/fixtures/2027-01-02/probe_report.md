# Football Charts fixture quarantine probe

- Retrieved: 2027-01-02T13:33:40.902986+00:00
- Status: **CANDIDATE_ONLY**
- API key used: False
- Requests: 15/15
- Successful league responses: 15/15
- Total fixtures: 172
- Fixtures in next seven source-calendar dates: 100
- Peak single-day count in the seven-date window: 38
- Dates with published fixtures in the seven-date window: 7/7
- Scheduled fixtures: 168
- Duplicate fixture rows: 0
- Provider-supplied kickoff_utc present: 0
- Kickoff UTC derived under documented contract: 172
- Provider model predictions present (not used): 166

## Per-competition results

| Target | API status | Fixtures | Scheduled | Next 7 dates | First date | Last date |
|---|---|---:|---:|---:|---|---|
| Premier League (premier) | OK | 19 | 18 | 19 | 2027-01-02 | 2027-01-07 |
| Championship (cha) | OK | 0 | 0 | 0 | — | — |
| La Liga (spain1) | OK | 20 | 19 | 11 | 2027-01-02 | 2027-01-11 |
| Segunda División (spain2) | OK | 22 | 21 | 12 | 2027-01-02 | 2027-01-11 |
| Bundesliga (germany1) | OK | 9 | 9 | 1 | 2027-01-08 | 2027-01-10 |
| 2. Bundesliga (germany2) | OK | 0 | 0 | 0 | — | — |
| Serie A (italy1) | OK | 29 | 29 | 19 | 2027-01-02 | 2027-01-11 |
| Serie B (italy2) | OK | 10 | 10 | 0 | 2027-01-09 | 2027-01-10 |
| Ligue 1 (france1) | OK | 9 | 9 | 9 | 2027-01-02 | 2027-01-03 |
| Ligue 2 (france2) | OK | 9 | 9 | 9 | 2027-01-02 | 2027-01-04 |
| Eredivisie (holland1) | OK | 9 | 9 | 1 | 2027-01-08 | 2027-01-10 |
| Primeira Liga (portugal1) | OK | 12 | 12 | 4 | 2027-01-02 | 2027-01-11 |
| Scottish Premiership (scot-premier) | OK | 12 | 11 | 6 | 2027-01-02 | 2027-01-09 |
| Süper Lig (turkey1) | OK | 0 | 0 | 0 | — | — |
| Saudi Pro League (saudi1) | OK | 12 | 12 | 9 | 2027-01-02 | 2027-01-09 |

## Quality and operating boundary

- Source match_date/time are retained unchanged; normalized kickoff UTC is derived under the provider's published UTC contract. Cross-competition empirical checks remain pending.
- Provider model probabilities are not imported.
- This is private quarantine collection only; no canonical ingestion, training or prediction.
- The free tier is personal/research only, not for public apps/sites/bots/channels.
- Fixture volume is descriptive only; no minimum daily or weekly fixture count is required.
