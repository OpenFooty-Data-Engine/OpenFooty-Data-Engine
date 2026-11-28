# football-data.org free-tier discovery — 28 November 2026

**Decision: strong complementary future-fixture candidate; DISCOVERED. A catalogue-only technical check succeeded, but fixture collection has not been tested.**

## Provider identity and public discovery

- Provider: football-data.org (Freitag Web Tec UG)
- API: v4, base URL https://api.football-data.org/v4
- Official coverage: https://www.football-data.org/coverage
- Official pricing: https://www.football-data.org/pricing
- Official v4 API reference: https://docs.football-data.org/general/v4/index.html
- Official Match resource: https://docs.football-data.org/general/v4/match.html
- Registration and terms: https://www.football-data.org/client/register

One bounded unauthenticated GET to /v4/competitions succeeded and returned 192 competition records. This is permitted by the provider's documentation: unauthenticated clients may make up to 100 requests per 24 hours, but may access only the area and competition catalogue. No fixture endpoint was requested and no API key was used.

The current API catalogue reports 12 TIER_ONE competitions, matching the public Free coverage list.

## Free-tier coverage and project overlap

| Competition | API code | API ID | 2026/27 active season | OpenFooty target |
|---|---|---:|---|---|
| UEFA Champions League | CL | 2001 | Yes | Yes |
| Primeira Liga | PPL | 2017 | Yes | Yes |
| Premier League | PL | 2021 | Yes | Yes |
| Eredivisie | DED | 2003 | Yes | Yes |
| Bundesliga | BL1 | 2002 | Yes | Yes |
| Ligue 1 | FL1 | 2015 | Yes | Yes |
| Serie A (Italy) | SA | 2019 | Yes | Yes |
| Primera División / La Liga | PD | 2014 | Yes | Yes |
| Championship | ELC | 2016 | Yes | Yes |
| Campeonato Brasileiro Série A | BSA | 2013 | Yes, ends 2 Dec 2026 | Not currently a target |
| FIFA World Cup | WC | 2000 | No; 2026 season ended 19 Jul | Yes |
| European Championship | EC | 2018 | No; 2024 season ended | Not currently a target |

Therefore:
- 10 of the 20 OpenFooty target competitions appear in the free-tier list.
- 9 of those 10 currently have active future schedules; the World Cup season has ended.
- Brazil Série A is one additional active free-tier competition outside the current 20-target list.
- Free-tier coverage does not include Segunda División, 2. Bundesliga, Serie B, Ligue 2, UEFA Europa League, UEFA Conference League, Scottish Premiership, Süper Lig, Saudi Pro League or AFCON.

The provider catalogue has 192 competitions overall, but that does not mean those competitions are available on the free tier. Do not infer free access from catalogue presence.

## Fixture capability and response contract

The official v4 Match documentation supports:
- A Match resource with scheduled match records.
- UTC kickoff field: utcDate (ISO-8601 timestamp with Z).
- Lifecycle status values including SCHEDULED, LIVE, IN_PLAY, PAUSED, FINISHED, POSTPONED, SUSPENDED and CANCELLED.
- Filters for competitions, status, stage, group, dateFrom and dateTo.
- Match records with competition, season, home/away team identities, matchday, stage, group and lastUpdated.
- Competition Match subresources return matches for the active season, including upcoming fixtures; the documented active-season rule includes a season beginning within 30 days and retains it until 30 days after its end.

This is suitable in principle for future-fixture discovery and UTC normalization. However, no authenticated fixture request has yet verified the live response, date-boundary behavior, result completeness, update latency, pagination/limit behavior or actual seven-day volume. The reference documents a limit parameter but does not document an offset parameter; do not assume pagination behavior until tested.

## Free-tier operating limits

The current pricing page lists:
- 12 competitions.
- Fixtures and league tables.
- Delayed schedules and delayed scores.
- 10 API calls per minute.

The free tier does not include lineups/substitutions, goal scorers, bookings/cards, squads or match statistics. Those are not needed for the fixture-discovery subtask, but this provider cannot supply the tactical/statistical and player-availability inputs required by the prediction model under the free tier.

The documentation states:
- Unauthenticated clients: 100 requests per 24 hours, limited to area and competition catalogue endpoints.
- Registered free-tier clients: 10 requests per minute.
- The API asks clients to use efficient requests and avoid unnecessary polling.

A single multi-competition, date-bounded request may be efficient, but request aggregation and maximum result size must be verified before implementation.

## Terms, attribution and application boundary

The displayed Terms & Conditions state:
- An API key applies to one application (web/mobile form on any platform); for a web application, the subscription applies to a single domain.
- The key must remain confidential and must not be stored in an open-source code repository.
- Required visible attribution: “Football data provided by the Football-Data.org API”.
- The provider gives no warranty of data accuracy, correctness, reliability or availability.
- After subscription cancellation, the customer may not reference data obtained through the API on their own site or service.
- Cancellation deletes the provider account and its stored/indexed data.

The terms page states “Last updated: June 1, 2018”. This is old relative to the current API catalogue and pricing page. Before production/public-app use, obtain confirmation of current terms and clarify whether the one-application key can be used by the OpenFooty engine backend as the data service for the single prediction-app domain, and how user-retained snapshots may be handled after cancellation. No key has been created or requested in this audit.

The current project-owner rule permits private internal use of publicly accessible sources, subject to technical access controls. That project rule does not override the provider's own contractual conditions.

## Comparison with Football Charts API

Football Charts is already running in QUARANTINE_ONLY:
- 15 domestic competitions, 248 rows in the 28 Nov natural run.
- 138 fixtures in the next seven source-calendar dates, peak day 53.
- 21 unresolved slug-date vs match_date differences.
- 90-fixtures-per-day target remains unmet.
- Free plan is personal/research only; public app feed requires the provider's commercial plan.

football-data.org can add a different source family and UEFA Champions League coverage, and offers a documented UTC timestamp. It overlaps with several domestic competitions and can therefore provide cross-source fixture verification. It does not alone cover all 20 targets or guarantee the 90/day target. No assumption of source independence should be made until upstream lineage is checked.

## Qualification plan

1. Keep source state DISCOVERED; the public catalogue request is a catalogue-only technical check.
2. Do not add a fixture collector until a user-owned API key is stored as a GitHub Actions secret. Never place it in code or chat.
3. Run one bounded 7-day fixture query across the 12 free-tier competitions, respecting 10 requests/minute and provider caching guidance.
4. Retain raw response, response headers, request parameters, retrieval timestamp and SHA-256.
5. Verify fixture counts by day, competition coverage, UTCDate semantics, lifecycle statuses, lastUpdated freshness, dateFrom/dateTo boundaries, duplicates and stable match/team IDs.
6. Reconcile a stratified sample against official competition schedules and Football Charts; preserve disagreements.
7. Measure contribution toward the 90-unique-fixtures/day target. Do not assume 12 competitions will produce 90 daily fixtures.
8. Keep the provider model strictly as a fixture/results/table source on the free tier; no provider predictions, no lineups, no statistics, no player availability.
9. Obtain current terms clarification and add the exact attribution before any public-app integration.

## Decision

**DISCOVERED — complementary candidate, not yet qualified for fixture collection or canonical promotion.** It is a promising free-tier source for nine active target competitions, especially UEFA Champions League and UTC-stamped schedules. The next technical step requires a user-owned API key stored as a repository secret. No fixture requests, canonical writes, source promotion, model feature changes, training, prediction or model-weight changes occurred.
