# Football Charts free API — coverage discovery

## Public API surface

- Base URL: `https://api.football-charts.com/api/v1`
- Catalogue: `GET /leagues/` (all leagues and available seasons).
- OpenAPI: `GET /api/v1/openapi.json`.
- This discovery workflow makes exactly two no-key requests, below the published 25 requests/day/IP limit.
- It does not query fixtures, results, tables or match details and does not ingest data.

## Free-tier boundary

The free key is €0/no card and supports 100 requests/day until email confirmation, then 200/day for personal projects; keyless REST is limited to 25/day/IP. Attribution is required. The provider says public apps, sites, bots or channels used by other people require its commercial plan. The free API refreshes daily (about 06:00 UTC), is not live, and does not include player data or paid per-match xG/shots/passes/possession/cards.

**Project-owner authorization update — 30 November 2026:** The owner has explicitly authorized public and commercial use of publicly accessible source data. The earlier project-side restriction to private research only is superseded; no separate owner permission acknowledgement is required. The provider's published plan descriptions remain recorded as source metadata. The collector must still use the configured access path, stay within request quotas/rate limits, preserve attribution and provenance, and pass fixture-level identity, timezone, lifecycle and quality checks.

## Qualification boundary

The discovery report maps the exact 20 target competitions by country/name and records available seasons. It is a catalogue audit only. Fixture/result identity, score agreement, lifecycle semantics, freshness, pagination, and per-league data quality require a separate bounded qualification. The provider's own baseline probabilities are not imported or used as model labels.

No canonical ingestion, training, feature promotion or prediction is enabled.


## Verified 26 November 2026 catalogue result

The bounded no-key discovery completed successfully in workflow run `45752628502` using exactly two requests: `GET /leagues/` and `GET /api/v1/openapi.json`. The actual catalogue contains 98 league records across 44 countries. Exact country+name mapping confirms all 15 domestic project targets and both 2026/27 and 2025/26 seasons for each:

| Target | API code | Catalogue name |
|---|---|---|
| Premier League | `premier` | Premier League |
| Championship | `cha` | Championship |
| La Liga | `spain1` | LaLiga |
| Segunda División | `spain2` | LaLiga2 |
| Bundesliga | `germany1` | Bundesliga |
| 2. Bundesliga | `germany2` | 2. Bundesliga |
| Serie A | `italy1` | Serie A |
| Serie B | `italy2` | Serie B |
| Ligue 1 | `france1` | Ligue 1 |
| Ligue 2 | `france2` | Ligue 2 |
| Eredivisie | `holland1` | Eredivisie |
| Primeira Liga | `portugal1` | Liga Portugal |
| Scottish Premiership | `scot-premier` | Premiership |
| Süper Lig | `turkey1` | Super Lig |
| Saudi Pro League | `saudi1` | Saudi Professional League |

The catalogue does not contain UEFA Champions League, UEFA Europa League, UEFA Conference League, FIFA World Cup or Africa Cup of Nations. The source is a **candidate-only private research source**, not a public-app source under its free tier. It has no player data or free per-match xG/shots/passes/possession/cards. The API's model probabilities are not used.

Permanent report: `diagnostics/football-charts/api_discovery_2026-11-26_run_45752628502.md` on `diagnostics-reports`. Raw catalogue and OpenAPI response files and headers are stored under `football-charts/api-discovery/2026-11-26/` on `source-archive`.
