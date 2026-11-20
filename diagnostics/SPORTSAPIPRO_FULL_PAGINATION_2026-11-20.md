# SportsAPI Pro full pagination qualification — 20 November 2026

## Decision

**Full pagination integrity: PASS (offline re-check of captured evidence).**

The successful qualification run fetched every page reported for the requested schedule date. The saved evidence contains pages 1–27, all with `totalPages=27`, with 9,731 event rows and 9,731 unique event IDs. No duplicate event IDs, missing event IDs, missing home/away team IDs, or missing kickoff timestamps were found.

This report is a schedule-pagination and structural-integrity result. It is **not** proof of independent fixture accuracy, global coverage completeness, upstream rights, or fitness for prediction-model use.

## Run and evidence provenance

- Workflow: [Qualify candidate football source](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44799888244)
- Workflow run ID: `44799888244` (run #4)
- Captured: 2026-11-20 19:11:55–19:15:19 UTC
- Duration: 3 minutes 18 seconds
- Source: `sportsapipro`
- Requested schedule date: `2026-11-21`
- Run head SHA: `f5c405085170bb47edb8fe2c5c5d105ba232f5de`
- Provider evidence artifact: `candidate-source-sportsapipro-qualification-44799888244`
- Artifact SHA-256: `e308fe3c62672ead986a4e3b84c4f3244b7e6a63929a85c6333d9047c69050aa`
- Qualification report SHA-256: `833b479e0527136e51fdf252052f13a7ad8cd94b54adb151f13cfd0b8f697890`

The run predates PR #252. Therefore its original JSON report does not contain the new `pagination_integrity` field. The saved artifact was independently rechecked offline against the PR #252 acceptance rules before recording this PASS: requested page numbers 1–27 are all present, every page reports page number and `totalPages` consistently, and the complete event-ID set has no duplicates. PR #252 is now merged to main.

## Pagination and response integrity

| Measure | Result |
|---|---:|
| Provider requests | 30 |
| Successful HTTP responses | 30 / 30 |
| HTTP status codes | 200 for all 30 |
| Schedule pages reported | 27 |
| Schedule pages captured | 27 / 27 |
| Event rows across pages | 9,731 |
| Unique event IDs | 9,731 |
| Duplicate event IDs within/across pages | 0 |
| Missing event IDs | 0 |
| Missing home-team IDs | 0 |
| Missing away-team IDs | 0 |
| Missing/invalid kickoff timestamps | 0 |
| Missing tournament/category objects | 0 |

Each schedule page reported `totalPages=27`; the returned page values covered every integer from 1 through 27. The three date-scoped schedule probes also returned HTTP 200, as did the Premier League search request.

## Schedule date boundaries

The requested endpoint was `/api/schedule/2026-11-21`. Its timezone metadata was `America/New_York` with UTC offset `-05:00`. The full response spans 20–22 November in UTC, so the date-only endpoint must **not** be treated as an exact UTC-day feed.

| UTC kickoff date | Events | Share of all returned events |
|---|---:|---:|
| 20 Nov 2026 | 632 | 6.5% |
| 21 Nov 2026 | 6,149 | 63.2% |
| 22 Nov 2026 | 2,950 | 30.3% |
| **Total** | **9,731** | **100%** |

Only 6,149 of 9,731 events (63.2%) fall inside the requested UTC calendar day. The other 3,582 events (36.8%) fall on adjacent UTC dates.

For downstream use, select the half-open UTC interval `[2026-11-21T00:00:00Z, 2026-11-22T00:00:00Z)` using each event's raw kickoff timestamp. Preserve the provider timezone metadata and raw timestamp. Do not silently discard or rewrite the original provider values.

## Status distribution

| Status | All returned pages | Events on 21 Nov UTC |
|---|---:|---:|
| Not started | 9,215 | 6,098 |
| Finished | 339 | 13 |
| In progress | 104 | 0 |
| Postponed | 41 | 21 |
| Canceled | 32 | 17 |
| **Total** | **9,731** | **6,149** |

Postponed and canceled events must remain distinct from ordinary upcoming fixtures. The endpoint includes completed and in-progress events as well as future events, so kickoff date alone is not a sufficient upcoming-fixture filter.

## Catalogue diversity observed in this response

- 188 distinct category/country labels.
- 139 distinct ISO alpha-2 country codes.
- 1,340 distinct unique-tournament IDs.
- 1,996 distinct tournament IDs.
- 1,906 distinct tournament names.
- 19,250 distinct team IDs across home and away participants.
- 51 Premier League events fall on 21 November UTC in this response.

These are counts observed in this particular multi-date response, not guarantees of complete provider coverage or a count of unique national football associations.

## Free-tier quota and request behavior

- Documented response quota: 100 requests per UTC day.
- First captured response reported 85 requests remaining.
- Final captured response reported 56 requests remaining.
- All 30 responses exposed the rate-limit limit, remaining count and reset timestamp.
- No 429 response or `Retry-After` header was observed.
- The qualification client enforces a minimum 6.1-second interval between request starts.

The response `Date` header is only second-granularity and reflects response time, not request-start time; it is not used here to infer the client-side spacing. The final response reported 56 requests remaining before the UTC quota reset at 2026-11-21 00:00 UTC.

## What this proves — and what it does not

**Proven by this captured run and offline re-check**
1. The endpoint's pagination metadata reported 27 pages.
2. All 27 pages were captured successfully.
3. Page numbers and `totalPages` values were consistent.
4. The combined 9,731 event rows had no duplicate or missing event IDs.
5. Event identity fields and kickoff timestamps required for basic fixture checks were present in every row.
6. The date endpoint returned events across three UTC dates, and the response included multiple event statuses.

**Still not proven**
1. That every fixture in the world or every competition is present.
2. That all 9,731 fixtures are correct when checked against independent upstream sources.
3. That sites used for corroboration are genuinely independent of one another.
4. That upstream data rights and downstream model-use permissions have been established.
5. That the provider's data is suitable for canonical ingestion or prediction use.

## Next actions

1. Use [Issue #253](https://github.com/CyGhJa002/OpenFooty-Data-Engine/issues/253) to produce a reproducible stratified fixture-accuracy sample from this frozen frame.
2. Keep the scheduled low-quota snapshots separate; they measure changes and do not replace this full-pagination audit.
3. Preserve postponed/canceled states and apply explicit UTC-day filtering.
4. Keep SportsAPI Pro qualification-only until separate source-rights and downstream-use gates are satisfied.

**Safety decision:** no source operation allowlist was expanded, no canonical ingestion was enabled, and no prediction-model use was authorized by this audit.
