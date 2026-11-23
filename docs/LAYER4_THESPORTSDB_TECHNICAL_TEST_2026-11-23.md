# TheSportsDB — Layer 4 fixture API technical qualification

**Review date:** 23 November 2026  
**Status:** `TECHNICAL_TEST_ONLY`  
**Allowed operation:** `qualification` only

## API terms and access

TheSportsDB's official Terms of Service (last updated 17 September 2026) state that content returned from official API endpoints may be copied and modified, subject to image licensing and third-party rights requirements. The same terms state that third-party content may only be used where the owner has granted permission or the use is legally permitted. Website scraping is not allowed. The free API is for development projects; publishing an app-store application requires a paid subscription. The API documentation provides the shared public key `123`, a 30 requests/minute free-tier rate limit, and endpoint-specific result caps.

This is not blanket approval for all underlying football fixture records. The sample payloads expose `idAPIfootball`, but no record-level upstream source/rights schedule was established. The source therefore remains technical-test-only.

## Bounded test observations

| Competition | Provider league ID | Endpoint | Observed sample |
|---|---:|---|---|
| Saudi Pro League 2026/27 | 4668 | `eventsday.php?d=2026-11-26&s=Soccer&l=4668` | 3 fixtures |
| Italian Serie B 2026/27 | 4394 | `eventsday.php?d=2026-11-24&s=Soccer&l=4394` | 3 fixtures |
| English Premier League 2026/27 | 4328 | `eventsnextleague.php?id=4328` | 1 next-event fixture |

Saudi sample:
- Event 2573410 — Al-Faisaly vs Al-Diriyah, 26 November, API timestamp 17:30
- Event 2573411 — Al-Fateh vs Al-Riyadh, 26 November, API timestamp 14:25
- Event 2573416 — Abha vs Al-Shabab, 26 November, API timestamp 15:05

All three pairings and dates match the SPL's official revised Matchweek 13 schedule. The SPL PDF lists local Saudi times 20:30, 17:25 and 18:05 respectively, three hours ahead of the API times; this is consistent with the API's UTC timestamp convention. TheSportsDB forum guidance from its staff states that strTime is UTC; the sample is also consistent with the official SPL local schedule at UTC+3. Because strTimezone is not populated and the formal API field contract does not clearly define every region/DST case, the conversion remains a sample-level reconciliation, not a general assumption for every competition.

Serie B sample:
- Event 2547796 — Benevento vs Empoli, 24 November, API timestamp 19:00
- Event 2547797 — Cesena vs Ascoli, 24 November, API timestamp 19:00
- Event 2547799 — Palermo vs Südtirol, 24 November, API timestamp 19:00

No official independent Serie B reconciliation was performed in this bounded test.

## Premier League 2026/27 next-event sample

- Endpoint: `https://www.thesportsdb.com/api/v1/json/123/eventsnextleague.php?id=4328`
- HTTP response: 200; one event returned under the documented free-tier league-next endpoint.
- Event 2494106 — Brentford vs Everton, 23 November 2026, API timestamp `2026-11-23T20:00:00`, status `NS`, postponed flag `no`.
- The event also carries `idAPIfootball=1557469`, which is evidence of an API-Football-linked upstream identifier, not proof of the underlying rights chain.
- The Premier League's official November fixture-amendment page confirms Brentford vs Everton on Monday 23 November at 20:00 GMT. Pairing and displayed kickoff matched 1/1.
- The API timestamp contains no UTC offset or timezone identifier, and local-time fields are null. The displayed 20:00 value agrees with the official GMT schedule, but one event does not establish a general timezone contract.
- This is a single next-event sample, not full matchday or season coverage. It does not increase approved-coverage counts.

## Free-tier limits observed

- `eventsday.php`: maximum 3 events returned in the test.
- `eventsseason.php`: maximum 15 events returned; the sample contained the earliest two rounds only, not the full season.
- `eventsnextleague.php`: one next event returned in the test.
- API documentation states 30 requests/minute for free users.

The service can provide useful rolling daily samples, but the tested free endpoint limits do not establish full-season completeness. A complete rolling-window collector would need explicit missing-event detection and comparison against an independent schedule.

## Evidence and provenance limits

- API terms: https://www.thesportsdb.com/docs_terms_of_use.php
- API documentation: https://www.thesportsdb.com/docs/api
- TheSportsDB staff timezone guidance: https://www.thesportsdb.com/forum_topic.php?t=5871
- Saudi official revised schedule: https://www.spl.com.sa/en/news/rsl-schedule-2026-27
- Saudi official fixtures: https://www.spl.com.sa/en/fixtures-results
- API endpoints are listed in `config/source_controls.json` and `docs/source_capability_matrix.v1.json`.
- No raw response bytes were retained in the repository; no payload SHA-256 is claimed.
- No TheSportsDB website scraping occurred.

## Decision

Register as `TECHNICAL_TEST_ONLY` with qualification-only operations. Do not enable recurring collection, canonical ingestion, redistribution, analytics, training or prediction until the upstream lineage and rights for the exact data are established, fixture completeness is measured, and time/status semantics are independently verified.

This test does not increase the project's discovery candidate or automated/collection-approved coverage counts. Layer 4 remains in progress.


## Upstream rights review — API-Football-linked records

The Premier League sample includes `idAPIfootball=1557469`. This is an upstream-lineage indicator, not evidence that TheSportsDB owns the underlying fixture data or has sublicensing authority.

The current API-Sports/API-Football Terms of Service (`https://api-sports.io/terms`) state that API-Sports does not provide a licence for use and publication of its data in user applications, websites or products, and that users must request necessary licences or permissions from the competent authorities/rightsholders. The terms also state that sports data may be subject to rights or commercial restrictions imposed by leagues, federations and event organizers.

TheSportsDB's permission to copy/modify API content is expressly subject to third-party rights. No sublicence or rights-holder permission instrument covering API-Football-linked records has been identified. Therefore this source remains `TECHNICAL_TEST_ONLY`, with qualification as its only allowed operation. No recurring collection, canonical ingestion, retention for model use, training, prediction or redistribution is authorized.
