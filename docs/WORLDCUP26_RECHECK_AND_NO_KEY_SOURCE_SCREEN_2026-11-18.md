# Worldcup26 recheck and no-key source screen — 2026-11-18

## Executive decision

**No new source is production-qualified by this screen.** The current `worldcup26.ir` football API is a potentially useful public read interface, but it is not an independently verified upstream data provider. Do not add its advertised 33 competitions to OpenFooty's source-discovery count, do not ingest its records, and do not change prediction readiness.

This note records a recheck prompted by the current `worldcup26.ir/football-api` page. It does not override the prior exclusion of the LiveScoreFootball/worldcup26.ir source family; it tests whether the newer public API materially changes the evidence.

## 1. worldcup26.ir / rezarahiminia/livescoreFootball

### What the current service claims

The current API landing page advertises:
- 33 verified competitions;
- public read endpoints without an API key;
- JSON endpoints for fixtures, scoreboards, standings, match summaries and play-by-play;
- stored MongoDB-backed records, with a separate listener refreshing the data;
- configurable rate limits and freshness/coverage metadata.

Documented endpoint examples include:
- `GET /get/soccer/eng.1/fixtures?status=all`
- `GET /get/soccer/eng.1/scoreboard?dates=20260822`
- `GET /get/soccer/esp.1/standings?season=2026`
- `GET /get/soccer/esp.1/events/{eventId}/plays`
- `GET /get/soccer/meta`

These are provider-published claims, not OpenFooty-verified coverage or completeness measurements.

### What the public repository establishes

The linked `rezarahiminia/livescoreFootball` repository describes itself as the read/delivery layer. It explicitly says:
- a separate external listener fetches upstream football data and writes normalized documents to MongoDB;
- customer requests read stored MongoDB records and do not call an upstream provider;
- the upstream contract is intentionally provider-neutral and does not name the data vendor;
- freshness depends on the external writer's polling interval and last successful update;
- the repository's ISC licence is a software licence.

The README describes the current verified rollout as focused on England and Spain, with additional countries enabled only after their data coverage is verified. This does not independently substantiate the landing page's broader 33-competition count.

### Qualification blockers

1. **Upstream lineage unknown:** the external listener and its supplier are not identified in the public customer API repository or upstream contract.
2. **Rights unknown:** the ISC source-code licence does not grant rights to the underlying football records. No explicit data licence or written permission for automated collection, durable CSV retention, derived features, model training, or commercial model outputs was established.
3. **Coverage not independently verified:** 33 is an advertised count. The live `/meta` and `/leagues` responses, per-competition season counts, fixture completeness, and actual event/statistics availability were not retrievable for a reproducible live audit in this pass.
4. **Freshness not measured:** although the service describes sync metadata, no per-competition `lastSyncedAt` evidence was independently captured.
5. **No independence demonstrated:** because the upstream source is unspecified, this endpoint cannot currently be counted as an independent source relative to existing providers or excluded source families.

### Decision

**HOLD — public API transport candidate only; not an approved independent data source.**

It may be reconsidered only after:
- the maintainer identifies every upstream provider/source by competition and data type;
- written evidence establishes automated access, storage, derived-feature, model-training and commercial-use rights for the exact upstream data;
- OpenFooty can retrieve and archive the live machine-readable catalogue and representative fixture, result, summary and plays responses;
- at least three target competitions are audited for season coverage, completeness, identity stability, duplicates, status semantics, statistics missingness and sync freshness;
- the source is compared with independent official or licensed evidence.

Until then: zero coverage credit, zero ingestion, no model use.

## 2. Other no-key leads screened

| Lead | Public claim / observed evidence | Main blocker | Decision |
|---|---|---|---|
| `open-matchday` | Advertises 75 daily refreshed 2026/27 CSV competitions, including fixtures, results, goal minutes and match stats | Repository lineage points to OpenFootball-derived data; it is not independent corroboration and inherits the existing source-family freshness/provenance limitations | Exclude as derivative; no new source credit |
| Flashscore scraper repository | Advertises no-key scraping of Flashscore fixtures, scores, events and match statistics | No documented permission or data licence for automated extraction, durable storage or commercial model training; scraping is not authorised by a public scraper's code licence | Reject for production; do not run |
| `footballapi.org` | Free complimentary key; documented current-season Premier League access | Terms prohibit bulk downloading to rebuild a collection, raw-data redistribution, and building a competing product; the free key is rate-limited | Reject for this collection/model-training use |

A no-key endpoint is not automatically an open-data licence. A scraper implementation's software licence does not grant rights to the target site's data. A derivative CSV mirror does not become an independent source by changing format or repository owner.

## 3. What this means for project status

- New production-qualified sources: **0**.
- New independently verified target competitions: **0**.
- No prediction-ready competition added.
- No provider credentials, paid plan, or external account created.
- No dataset downloaded or ingested.
- No canonical CSV, source register qualification state, or prediction model changed.
- Layer 7 match-statistics collection remains **BLOCKED**.

## 4. Required next action

Continue discovery outside the already-screened source families. Prioritise providers or datasets with:
1. identifiable upstream ownership and per-competition lineage;
2. explicit automated access and durable private storage permission;
3. explicit derived-feature and model-training permission, including commercial use where applicable;
4. stable competition, season, team and fixture IDs;
5. reproducible live responses and measurable freshness;
6. enough match-level event/statistics depth to address Layer 7.

Do not count a source based on marketing coverage totals, an ISC/MIT software licence, or the mere fact that a URL returns JSON.

## Sources reviewed

- https://worldcup26.ir/football-api
- https://github.com/rezarahiminia/livescoreFootball
- https://github.com/rezarahiminia/livescoreFootball/blob/main/UPSTREAM-LIVE-DATA.md
- https://github.com/L1nu-X/open-matchday
- https://github.com/clearfetch/flashscore-football-scraper
- https://footballapi.org/terms
