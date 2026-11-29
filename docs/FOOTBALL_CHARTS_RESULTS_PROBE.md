# Football Charts current-season results quarantine probe

## Purpose

Collect completed current-season matches for the same 15 catalogue-verified domestic target competitions as the fixture probe. The results endpoint supplies full-time and half-time scores and first-goal timing. This is a separate raw-evidence stream for subsequent exact-match reconciliation and recent-form research.

## Daily request allocation

- The existing fixture probe retains 15 requests (one per catalogue-verified domestic competition).
- This results probe adds 10 requests, for a combined maximum of 25 no-key REST requests per IP per daily workflow.
- Ten of the fifteen leagues are queried each day. The 15 competitions are divided into three stable groups of five; one group is omitted each day, rotating by UTC date. Every league is therefore queried on two of every three days.
- Requests use the current season string `2026-2027`, as published in the Football Charts league catalogue.
- Four-second spacing keeps the sequence below the documented 20 requests/minute no-key limit.
- The 25/day allowance is per IP and shared with other callers. Stop on HTTP 429, 401/403, redirect, upstream 5xx, network failure or invalid schema. Do not retry or route around a denial.
- If the fixture probe already stopped due to rate limiting, access restriction, redirect, upstream failure or network failure, skip the results requests for that run.

## Fields captured

- Source date and time, ordered home/away names, full-time score, half-time score, first-goal minute and stoppage time, and goalless flag.
- A deterministic hash of the exact league/season/date/time/ordered-team identity candidate. This is a reconciliation key, not a canonical fixture ID.
- UTC kickoff is separately normalized from the provider's documented API-wide UTC date/time contract. Raw source values remain unchanged.
- Raw JSON bytes, SHA-256, HTTP status, response headers, ETag, Last-Modified, Date, Retry-After and retrieval timestamp.

## Model and identity safeguards

- No provider model probabilities, public baseline ratings, or season projections are imported as OpenFooty model features or labels.
- No fuzzy team-name aliases or inferred canonical IDs are created.
- Results remain raw candidate observations until exact competition/season/team/date/time identity and official score reconciliation pass.
- Missing, malformed or conflicting values remain explicit. No score or kickoff is imputed.
- No canonical ingestion, model training, prediction, or ledger writes occur in this probe.

## Project-owner instruction

The project owner has directed that publicly accessible sources be used for the fullest technically available private internal collection and research. Provider terms/lifecycle labels are not treated as engineering permission gates for private internal use under the project's operating rule. This does not change technical access controls, published rate limits, record-level quality requirements, or the separate treatment of redistribution and commercial deployment.

Attribution: **Data by football-charts.com**.
