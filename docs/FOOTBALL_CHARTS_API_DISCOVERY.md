# Football Charts free API — coverage discovery

## Public API surface

- Base URL: `https://api.football-charts.com/api/v1`
- Catalogue: `GET /leagues/` (all leagues and available seasons).
- OpenAPI: `GET /api/v1/openapi.json`.
- This discovery workflow makes exactly two no-key requests, below the published 25 requests/day/IP limit.
- It does not query fixtures, results, tables or match details and does not ingest data.

## Free-tier boundary

The free key is €0/no card and supports 100 requests/day until email confirmation, then 200/day for personal projects; keyless REST is limited to 25/day/IP. Attribution is required. The provider says public apps, sites, bots or channels used by other people require its commercial plan. The free API refreshes daily (about 06:00 UTC), is not live, and does not include player data or paid per-match xG/shots/passes/possession/cards.

This candidate is therefore for private internal research/qualification only under the free tier. It is not approved for a public production app unless the owner later authorizes the applicable commercial plan or selects another source.

## Qualification boundary

The discovery report maps the exact 20 target competitions by country/name and records available seasons. It is a catalogue audit only. Fixture/result identity, score agreement, lifecycle semantics, freshness, pagination, and per-league data quality require a separate bounded qualification. The provider's own baseline probabilities are not imported or used as model labels.

No canonical ingestion, training, feature promotion or prediction is enabled.
