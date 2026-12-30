# Football Charts fixture quarantine probe

- Retrieved: 2026-12-30T14:11:02.441843+00:00
- Status: **CANDIDATE_ONLY**
- API key used: False
- Requests: 15/15
- Successful league responses: 15/15
- Total fixtures: 134
- Fixtures in next seven source-calendar dates: 112
- Peak single-day count in the seven-date window: 41
- Dates with published fixtures in the seven-date window: 7/7
- Scheduled fixtures: 134
- Duplicate fixture rows: 0
- Provider-supplied kickoff_utc present: 0
- Kickoff UTC derived under documented contract: 134
- Provider model predictions present (not used): 127

## Per-competition results

| Target | API status | Fixtures | Scheduled | Next 7 dates | First date | Last date |
|---|---|---:|---:|---:|---|---|
| Premier League (premier) | OK | 27 | 27 | 22 | 2026-12-30 | 2027-01-07 |
| Championship (cha) | OK | 12 | 12 | 12 | 2027-01-01 | 2027-01-01 |
| La Liga (spain1) | OK | 11 | 11 | 10 | 2027-01-02 | 2027-01-08 |
| Segunda División (spain2) | OK | 12 | 12 | 11 | 2027-01-02 | 2027-01-08 |
| Bundesliga (germany1) | OK | 1 | 1 | 0 | 2027-01-08 | 2027-01-08 |
| 2. Bundesliga (germany2) | OK | 0 | 0 | 0 | — | — |
| Serie A (italy1) | OK | 20 | 20 | 13 | 2027-01-02 | 2027-01-07 |
| Serie B (italy2) | OK | 0 | 0 | 0 | — | — |
| Ligue 1 (france1) | OK | 9 | 9 | 9 | 2027-01-02 | 2027-01-03 |
| Ligue 2 (france2) | OK | 9 | 9 | 9 | 2027-01-02 | 2027-01-04 |
| Eredivisie (holland1) | OK | 1 | 1 | 0 | 2027-01-08 | 2027-01-08 |
| Primeira Liga (portugal1) | OK | 5 | 5 | 5 | 2026-12-30 | 2027-01-04 |
| Scottish Premiership (scot-premier) | OK | 12 | 12 | 12 | 2026-12-30 | 2027-01-03 |
| Süper Lig (turkey1) | OK | 0 | 0 | 0 | — | — |
| Saudi Pro League (saudi1) | OK | 15 | 15 | 9 | 2026-12-31 | 2027-01-08 |

## Quality and operating boundary

- Source match_date/time are retained unchanged; normalized kickoff UTC is derived under the provider's published UTC contract. Cross-competition empirical checks remain pending.
- Provider model probabilities are not imported.
- This is private quarantine collection only; no canonical ingestion, training or prediction.
- The free tier is personal/research only, not for public apps/sites/bots/channels.
- Fixture volume is descriptive only; no minimum daily or weekly fixture count is required.
