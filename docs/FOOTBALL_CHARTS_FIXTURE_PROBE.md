# Football Charts daily fixture quarantine probe

## Purpose

The Football Charts public REST catalogue verified 15 domestic project targets and both 2026/27 and 2025/26 seasons. This scheduled collector checks whether its documented upcoming-fixture endpoint can supply a useful rolling seven-source-calendar-date pool. It is a secondary candidate only.

## Request budget and schedule

- Endpoint: `GET https://api.football-charts.com/api/v1/leagues/{league}/fixtures/`.
- One call for each of the 15 catalogue-verified domestic league codes.
- Runs daily at **06:15 UTC**, after the provider's approximately 06:00 UTC refresh.
- No API key, paid tier, manual dispatch or retry.
- Four-second delay between requests; at most 15 calls/run.
- Published no-key limits: 25 requests/day/IP and 20 requests/minute. The 15-call budget is below both in isolation; the daily per-IP allowance is shared and other callers may reduce headroom.
- On HTTP 429, 401/403, redirect or upstream 5xx, stop the run and publish a partial report. Do not retry or bypass the restriction.
- The source-control switch is `config/source_controls.json` → `sources.football-charts-free-api.enabled`. It is enabled for quarantine collection only and can be switched off.

## Verified league codes

`premier`, `cha`, `spain1`, `spain2`, `germany1`, `germany2`, `italy1`, `italy2`, `france1`, `france2`, `holland1`, `portugal1`, `scot-premier`, `turkey1`, `saudi1`.

The catalogue does not contain UEFA Champions League, UEFA Europa League, UEFA Conference League, FIFA World Cup or AFCON.

## What the probe measures

- Per-competition response status, fixture count, status counts, source calendar-date range and counts in the next seven and 30 source-calendar dates.
- The aggregate seven-date fixture pool and a separate strict daily-volume check: peak fixtures per source-calendar date, dates meeting 90/day, and whether all seven dates reach 90. A 90-fixture seven-day pool is never treated as 90 fixtures per day.
- Duplicate source fixture keys, missing team/date/time/status fields, and whether `kickoff_utc` is present.
- Presence of provider `model_predictions` without copying or using their values.
- Raw response byte size, SHA-256, HTTP status, ETag, Last-Modified, Date and Retry-After headers.

## Strict boundaries

- The fixture payload supplies `match_date` and `time` but no verified timezone or `kickoff_utc`. The probe retains source values and performs no UTC conversion. Official schedule reconciliation is required before canonical fixture use.
- The source's provider model probabilities are never imported into OpenFooty's model features.
- The free tier is personal/research only; it is not approved for a public app/site/bot/channel. A public deployment would require a separately qualified source or the provider's commercial plan.
- No player data or free per-match xG/shots/passes/possession/cards are provided.
- The 15 domestic competitions do not satisfy the full 20-competition target.
- Raw responses, including provider-only prediction fields, are retained only in the private `source-archive` branch for provenance. Dated reports are published to `diagnostics-reports`.
- This collector does not write canonical fixtures, trigger predictions, train the model or alter any weights.

## Qualification

The source remains `QUARANTINE_ONLY`. It can be considered for secondary fixture discovery only after seven-day coverage, lifecycle, duplicate, identity and official kickoff-time reconciliation pass. If timezone semantics cannot be verified or the fixture pool is insufficient, replace it rather than infer missing values.
