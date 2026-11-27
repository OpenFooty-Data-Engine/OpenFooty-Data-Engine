# Independent free football-source screen — 27 November 2026

## Decision

No newly reviewed source passed all of the required gates for **independent** free fixture coverage: transparent upstream lineage, usable current-season coverage, clear retention/reuse terms, stable match IDs, timezone/status fields and independent reconciliation.

No API account was created, no key was requested or stored, no provider endpoint was called, and no paid/trial plan or contact was initiated.

## Candidate assessments

| Source | Free access advertised | Rights / retention evidence | Upstream independence | Decision |
|---|---|---|---|---|
| [football-data.org](https://www.football-data.org/pricing) | 12 competitions, fixtures and delayed schedules, 10 calls/minute | Registration/token required. Published terms are dated 1 June 2018, require attribution and bind a key to one application. Cancellation deletes account data and the terms do not clearly grant a durable historical database right. | Provider lineage per match is not established by the reviewed public terms. | Candidate only; no account/key/request. |
| [StrikerAPI Free](https://strikerapi.com/) | 500 free credits/month, no card | Its rights page says data may be stored while the account remains open and used for research/backtesting/training; raw dataset/feed redistribution is prohibited. | The provider says it combines public sources and archives and does not publish a per-dataset source list. Not independent corroboration. | Candidate only; no account/key/request. |
| [SportStatsAPI Free](https://sportstatsapi.com/developers/free-football-api/) | 100 requests/day, 5/minute, current-season fixtures/results/live scores, up to 15-minute delay, no card | Free plan is non-commercial and requires a visible credit link. Terms allow factual-record caching/history for own use but prohibit raw-feed redistribution. | Terms state that it collects, aggregates and normalises public, open and commercial sources; supplier identities/agreements are confidential. Not independent corroboration. | New candidate screened; exclude from independent-source count. No account/key/request. |
| [OpenFootball football.json](https://github.com/openfootball/football.json) and [Football.TXT](https://github.com/openfootball/europe) | Public, no-key, CC0/public-domain repositories | CC0 is clear for the repository data; freshness is uneven and upstream Football.TXT updates are contribution-driven. | Same OpenFootball project family already represented in the repository. | Retain as open-data reference, not an independent second origin. |
| [Open-matchday](https://github.com/oladeeayo/open-matchday) | Public CSVs | Publisher's informational/non-commercial notice says upstream provider terms remain applicable. | Its published build combines fixturedownload, OpenLigaDB, ESPN, Football-Data.co.uk, FotMob and Soccerway. | Aggregator; owner-directed HELD/OFF; no new requests and no independent-source credit. |
| [TheSportsDB](https://www.thesportsdb.com/) | Limited free next-event endpoint | One-event-per-league limitation; API-Football-linked upstream rights remain unresolved. | Upstream lineage unresolved. | Qualification-only; not independent. |

## Important term details

- football-data.org's public registration page says a registered customer receives an API key, binds that key to a single application and must display attribution. Its terms are still dated 1 June 2018; the cancellation section deletes account data and the intellectual-property section restricts referencing retrieved data on a site/service after cancellation. This is not enough to establish persistent Layer 4 storage rights.
- StrikerAPI's own [timing and rights page](https://strikerapi.com/docs/timing-and-rights) permits storage and model research while an account is open, but says the data combines public sources and archives without a per-dataset source list. The terms do not turn it into an independent upstream origin.
- SportStatsAPI's [terms](https://sportstatsapi.com/legal/terms/) explicitly describe aggregation and normalisation across public, open and commercial suppliers whose identities are confidential. The free tier is non-commercial only, even though factual-record storage is permitted. It is therefore not an independent source for reconciliation.

## Operational disposition

- Keep football-data.org Free and StrikerAPI Free as candidates only; do not create accounts or keys without explicit user authorization.
- Do not add SportStatsAPI as an independent provider or use it to corroborate another aggregator.
- Do not count OpenFootball regional repositories as independent of OpenFootball football.json.
- Keep Open-matchday HELD/OFF; preserve historical observations but make no new requests.
- Keep ESPN quarantine-only; its Bundesliga and UEFA Champions League samples are bounded official-schedule checks, not full-season or lifecycle qualification.
- Continue seeking primary competition/federation schedules or independently operated datasets with explicit reuse terms and record-level provenance.

