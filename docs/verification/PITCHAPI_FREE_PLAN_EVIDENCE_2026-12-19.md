# PitchAPI free-plan evidence

Date: 2026-12-19

Status: **quota and historical depth verified; upstream lineage not disclosed.**

This record uses only PitchAPI's public documentation. No API key was used, no
request was sent to the data API, and no paid plan was started.

## Sources read

- Pricing: https://pitchapi.dev/pricing
- Documentation: https://pitchapi.dev/docs
- About: https://pitchapi.dev/about
- Terms: https://pitchapi.dev/terms
- OpenAPI: https://pitchapi.dev/openapi.json
- Machine summary: https://pitchapi.dev/llms.txt

## Free plan

The pricing page states:

> Free Side projects, research and evaluation. €0 forever 15,000 requests per day
> 600 requests/min sustained Live snapshot, 60 requests/min All 77 leagues, every
> data endpoint Current and previous season (2025/2026, 2026/2027) Community
> support

The documentation states:

> The free plan's daily allowance (15,000 requests, reset at 00:00 UTC) is used
> up. ... Exceeding it returns 429 DAILY_QUOTA_EXCEEDED with Retry-After;
> exceeding a per-minute rate returns 429 RATE_LIMIT_EXCEEDED.

Recorded limits:

| Limit | Value |
|---|---:|
| Price | €0 |
| Daily requests | 15,000 |
| Sustained requests per minute | 600 |
| Live-snapshot requests per minute | 60 |
| Daily reset | 00:00 UTC |
| Over-quota response | HTTP 429 with `Retry-After` |

The free plan reaches all 77 leagues and every data endpoint. The difference
from the paid plans is request volume, archive depth, live push, webhooks and
bulk exports, not field-level access.

## Historical depth

The pricing page states:

> Free reads the current season and the one before it; Pro opens the whole
> archive back to 2021 and adds live push and webhooks; Data adds bulk export.

The documentation states:

> Free reads the current season and the one before it, so anything older is Pro.

For 2026/27 this means free access to 2025/26 and 2026/27, plus next-season
fixtures when published. A request for an older season returns
`403 PLAN_UPGRADE_REQUIRED` naming the oldest free season.

This is enough for the current and prior-season team-history window. It is not
enough for a multi-season archive before 2025/26 without a paid plan.

## Upstream lineage

The About page states:

> A finished match is ingested from the competition's event feed, and the same
> feed is archived so the advanced ratings can be recomputed later.

The Terms page states:

> We claim no ownership over third-party competition data that may be contained
> in it.

Neither page names the event-feed operator, rights holder or upstream data
supplier. PitchAPI describes itself as independently run and self-funded, but
that describes the service, not the lineage of the match data.

Recorded status:

- `upstream_lineage.status = NOT_DISCLOSED`
- `independent_corroboration_established = false`

PitchAPI may be used for free-tier breadth. It must not be counted as
independent corroboration of Cornerflick or any other provider for the same
fixture and metric until the upstream feed is established.

## Decision

- Free-tier PitchAPI breadth is authorized within 15,000 requests/day and 600
  requests/minute.
- No paid upgrade is authorized.
- Historical depth is sufficient for 2025/26 and 2026/27 only.
- Independent corroboration remains blocked on lineage.
- Recorded in `config/statistics_source_decisions.v1.json`.
