# SportsEvents24 — bounded technical qualification

**Review date:** 23 November 2026  
**Decision:** `TECHNICAL_TEST_ONLY`; qualification-only  
**Source switch:** OFF  
**Layer 4 effect:** candidate evidence only; no approved fixture coverage added

## What was checked

The public API documentation describes an anonymous beta with no signup, approval or API key. It explicitly directs automated tools to use its structured API. The documented limits are 100 data requests/day/IP, 10 requests/minute/IP, 100 rows/page and 5,000 returned rows/month/IP. Requests must be scoped to a country plus sport or one tournament; unfiltered bulk downloads are not available. The future event window is limited to 30 days.

A bounded review made 11 API data requests: tournament-catalogue pages for GB, EN, ES, DE, IT, FR, PT, NL and SA, plus a 10-row Premier League sample and a 9-row Saudi Pro League sample. Catalogue entries were observed for Premier League, EFL Championship, Bundesliga, 2. Bundesliga, Serie A, Ligue 1, Ligue 2, Eredivisie, Keuken Kampioen Divisie and Roshn Saudi League. Pagination was not completed; absence from the first page is not evidence of no coverage.

## Technical sample findings

- **Premier League:** 10 returned sample fixtures matched the official Premier League November schedule 10/10 for ordered teams, date and kickoff time. The sample's timezone-confidence distribution was 6 high, 1 medium and 3 null.
- **Saudi Pro League:** 9 sample fixtures were returned, all with high timezone confidence. All nine MW13 fixtures for 26–28 November matched the official revised SPL schedule for ordered teams, date, UTC kickoff and venue. Their latest `updatedAt` value was 10 November 2026, 13 days before review.
- **Ligue 2 BKT:** two 23 November fixtures (Nantes–Grenoble and Sochaux–Dunkerque) matched the LFP's official J13 programming at 20:45 Europe/Paris. Both API timezone-confidence values were null; one event had an `updatedAt` of 1 November (22 days before review).
- The event schema provides `startsAt`, `localStartsAt`, `timeZone`, `timeZoneConfidence`, venue and `updatedAt`. It does **not** provide a documented official scheduled/live/postponed/cancelled status. Its `category` values are `upcoming` and `result`, and the schema says this is based on elapsed time rather than confirmation of completion.
- The API documentation says external source and federation links are excluded. The publisher's About page says it collects and organizes public data from many sources, but does not provide row-level upstream lineage. One `updated_since=2026-11-16T00:00:00Z` test returned the Nantes–Grenoble event updated on 18 November after its 16 November reschedule notice; it did not return the older Sochaux–Dunkerque event. This supports recent-update discovery, but the filter is not a deletion/cancellation feed.
- No explicit data reuse licence was found in the API documentation or About page. The documentation's permission to access the API for automated structured requests does not establish rights to retain, redistribute, train on or use the records for predictions.
- Quota accounting was not fully reconcilable: per-response usage objects reported one request per call, while a later anonymous account endpoint read returned zero usage. This needs clarification before any quota-managed recurring process.

## Decision and restrictions

Register SportsEvents24 as `TECHNICAL_TEST_ONLY`, with qualification as the only allowed operation and its source switch OFF. Do not retain fixture payloads, create a recurring collector, ingest canonically, redistribute, use for analytics, train a model or generate predictions from its records until data reuse rights and upstream lineage are established. This test does not change the project's 19/20 discovery candidate count or 15/20 automated/collection-approved coverage.

## Evidence

- API documentation: https://sportsevents24.com/api
- OpenAPI schema: https://sportsevents24.com/api/openapi.json
- Publisher About page: https://sportsevents24.com/about
- Official Premier League November fixture amendments: https://www.premierleague.com/en/news/4725574
- Aggregate machine-readable report: `diagnostics/sportsevents24_technical_qualification_2026-11-23.json`

No raw event rows were retained and no payload hash is claimed.
