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



## 28 November 2026 addendum — free-source qualification and identity crosswalk screen

The natural scheduled free-tier qualification run [#46106135919](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46106135919) used the already configured repository secrets; no account, API key or secret was created or changed in this review. It made 45 DataSportsAPI requests, 44 Highlightly requests and 3 football-data.org requests. The report retained 10,394 observations (6,283 DataSportsAPI, 3,926 Highlightly, 185 football-data.org), all with unique provider IDs and valid identity/time fields. The bounded future reconciliation selected 480 observations across the 20-target inventory: 403 identity groups, 72 exact cross-provider groups, 2 kickoff conflicts, 329 source-only groups and 0 ambiguous duplicate groups. After lifecycle filtering, 470 observations were active scheduled and 10 postponed; active-only matching yielded 393 groups (72 exact, 2 conflicts, 319 source-only, 0 ambiguous). These are quarantine observations, not deduplicated unique fixtures or proof of independent upstream origins.

- **football-data.org Free:** remains a candidate only. The 28 November scheduled qualification used the existing owner-configured token for three bounded requests; no new account or token was created. The 2018 registration terms, attribution/application restrictions and unresolved persistent-retention/downstream rights remain open. Per-record upstream lineage is not established. No canonical promotion.
- **StrikerAPI Free:** remains a candidate only. No API key was added and no StrikerAPI request was made. Its own timing/rights material describes aggregation of public sources and archives without a per-dataset source list; it does not qualify as an independent upstream origin.
- **Reep Register:** newly screened as a possible *identity crosswalk*, not a fixture source. Its 23 November release advertises a free CC0 download with 2,060,636 entities and 11,157,985 provider-ID bridges. Match entries provide labels and provider IDs, not fixture schedules, team columns or scores; its licence also says CC0 can waive only rights Reep holds in third-party material. The hosted API requires a hand-issued key; production access is paid. No download, API request, account or key was used. Reep is not counted as an independent fixture source. References: [Reep data and licence](https://reep.football/data/), [API documentation](https://reep.football/docs/).
- **Aggregators and mirrors:** DataSportsAPI / Highlightly / StrikerAPI cross-provider agreement remains corroboration only until per-record upstream lineage is established. Open-matchday remains HELD/OFF; OpenFootball regional Football.TXT remains the same source family as OpenFootball JSON. None is counted as an independent origin.
- **API Ninjas:** a prior seven-fixture TFF trial is retained as historical evidence only. No repeat or additional API Ninjas trial call is authorized by this checkpoint; do not use the historical trial to claim an active reusable source.

No new independent free fixture source passed the combined rights, upstream-lineage, freshness, identity, timezone/status and official-reconciliation gates. No paid or trial API call was made by this review. No source was promoted.

