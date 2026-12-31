# Football Charts fixture quarantine probe

- Retrieved: 2026-12-31T14:24:07.968469+00:00
- Status: **CANDIDATE_ONLY**
- API key used: False
- Requests: 15/15
- Successful league responses: 15/15
- Total fixtures: 158
- Fixtures in next seven source-calendar dates: 107
- Peak single-day count in the seven-date window: 41
- Dates with published fixtures in the seven-date window: 7/7
- Scheduled fixtures: 157
- Duplicate fixture rows: 0
- Provider-supplied kickoff_utc present: 0
- Kickoff UTC derived under documented contract: 158
- Provider model predictions present (not used): 120

## Per-competition results

| Target | API status | Fixtures | Scheduled | Next 7 dates | First date | Last date |
|---|---|---:|---:|---:|---|---|
| Premier League (premier) | OK | 20 | 20 | 19 | 2027-01-01 | 2027-01-07 |
| Championship (cha) | OK | 12 | 12 | 12 | 2027-01-01 | 2027-01-01 |
| La Liga (spain1) | OK | 14 | 14 | 10 | 2027-01-02 | 2027-01-09 |
| Segunda División (spain2) | OK | 17 | 17 | 11 | 2027-01-02 | 2027-01-09 |
| Bundesliga (germany1) | OK | 7 | 7 | 0 | 2027-01-08 | 2027-01-09 |
| 2. Bundesliga (germany2) | OK | 0 | 0 | 0 | — | — |
| Serie A (italy1) | OK | 23 | 23 | 18 | 2027-01-02 | 2027-01-09 |
| Serie B (italy2) | OK | 8 | 8 | 0 | 2027-01-09 | 2027-01-09 |
| Ligue 1 (france1) | OK | 9 | 9 | 9 | 2027-01-02 | 2027-01-03 |
| Ligue 2 (france2) | OK | 9 | 9 | 9 | 2027-01-02 | 2027-01-04 |
| Eredivisie (holland1) | OK | 5 | 5 | 0 | 2027-01-08 | 2027-01-09 |
| Primeira Liga (portugal1) | OK | 4 | 4 | 4 | 2027-01-02 | 2027-01-04 |
| Scottish Premiership (scot-premier) | OK | 12 | 12 | 6 | 2027-01-02 | 2027-01-09 |
| Süper Lig (turkey1) | OK | 0 | 0 | 0 | — | — |
| Saudi Pro League (saudi1) | OK | 18 | 17 | 9 | 2026-12-31 | 2027-01-09 |

## Quality and operating boundary

- Source match_date/time are retained unchanged; normalized kickoff UTC is derived under the provider's published UTC contract. Cross-competition empirical checks remain pending.
- Provider model probabilities are not imported.
- This is private quarantine collection only; no canonical ingestion, training or prediction.
- The free tier is personal/research only, not for public apps/sites/bots/channels.
- Fixture volume is descriptive only; no minimum daily or weekly fixture count is required.
