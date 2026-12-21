# SportsAPI Pro cross-source fixture spot-check — Kenya FKF Premier League (2026-11-20)

## Scope

This is an additional targeted check against the Run #4 schedule artifact for 2026-11-21. It covers all seven SportsAPI Pro event rows classified under its `FKF Kenyan Premier League` tournament in the captured 27-page response.

This is a small competition-specific spot-check, not a random sample of the 9,731 events and not proof of nationwide or global coverage.

## Results

| Provider event ID | Provider fixture | Provider UTC kickoff | Provider status | Cross-source result |
|---|---|---:|---|---|
| 16924350 | Migori Youth FC – AFC Leopards SC | 21 Nov 10:30 | Not started | Match/date/time corroborated |
| 16924358 | Mombasa United FC – Ulinzi Stars | 21 Nov 12:00 | Not started | Match/date/time corroborated; some listings use the name Mombasa Elite |
| 16924359 | Nairobi United – Tusker FC | 21 Nov 12:00 | Postponed | Postponement corroborated; later listings place the rescheduled match on 2 Dec |
| 16924355 | Kenya Police – APS Bomet FC | 21 Nov 12:30 | Not started | Match/date/time corroborated |
| 16924351 | Shabana FC – Mara Sugar FC | 22 Nov 10:30 | Not started | Match/date/time corroborated |
| 16924352 | Kenya Commercial Bank – 3K FC | 22 Nov 12:00 | Not started | Match/date/time corroborated |
| 16924354 | Posta Rangers – Gor Mahia FC | 22 Nov 12:30 | Not started | Match/date/time corroborated |

Times were compared in UTC. Published East Africa Time (EAT, UTC+3) listings convert to the provider's UTC kickoff instants.

## Evidence references

- Kenya Premier League fixtures page, described as syncing fixture status from Football Kenya Federation: https://www.kenyapremierleague.com/fixtures
- Mombasa United official club notice, 20 Nov 2026, confirms Mombasa United vs Ulinzi Stars on 21 Nov at 3:00 PM EAT: https://mombasaunited.com/news/our-supporters-our-strength-united-ready-for-kwale
- League of Africa 2026/27 FKF Premier League fixture list: https://www.leagueofafrica.com/league/kenya-premier-league/fixtures/
- Footy Kenya 2026/27 schedule and postponed-fixture section: https://footykenya.com/2026-27/fixtures/
- TNT Sports FKF Premier League schedule: https://www.tntsports.co.uk/football/fkf-premier-league/2026-2027/calendar-results.shtml
- Goal.com Nairobi United fixtures, showing Nairobi United vs Tusker on 2 Dec: https://www.goal.com/en-ke/team/nairobi-united/fixtures-results/Z5Xjrn14q2mwJlbaVDJh8
- 365Scores Nairobi United fixtures, showing the 21 Nov meeting with Tusker as postponed: https://www.365scores.com/en-us/football/team/nairobi-united-88197

## Findings and caveats

1. Six fixtures remained scheduled on 21–22 November and their team pairings and kickoff instants matched the cross-source fixture listings checked.
2. The Nairobi United–Tusker event was correctly marked postponed by the provider; independent fixture pages show the meeting moved to 2 December. The original event row retains its original 21 November kickoff timestamp while its status is postponed. Consumers must filter by status, not kickoff date alone.
3. Mombasa United is rendered as Mombasa Elite by some fixture sites. The Mombasa United club's own notice uses Mombasa United. Keep this as a team-alias reconciliation item rather than treating the string difference as a fixture mismatch.
4. These sources are cross-source corroboration, but their upstream data independence is not established. Do not describe this as a statistically representative independent accuracy test.
5. No new SportsAPI Pro API requests were made for this audit. The review used the already captured Run #4 artifact.

## Decision

Seven of seven event identities/statuses are consistent with the checked fixture evidence, with one explicit alias note and one correctly postponed event. Add this to the existing 26/26 targeted spot-checks as encouraging evidence only. Keep the broad stratified accuracy and repeated-snapshot freshness work open. No canonical ingestion or model use is activated by this report.
