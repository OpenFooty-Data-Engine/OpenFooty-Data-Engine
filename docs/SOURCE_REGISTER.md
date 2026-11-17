# Public Source Register

Last reviewed: 2026-11-17

This register distinguishes data feeds that have a clear reuse grant from ordinary sports websites whose automated-access and reuse rules still need review. A public URL is not, by itself, permission to crawl or republish its contents.

## Candidate A — OpenFootball public-domain datasets

- Repositories: https://github.com/openfootball/football.json, https://github.com/openfootball/england, https://github.com/openfootball/espana, https://github.com/openfootball/europe, https://github.com/openfootball/world, https://github.com/openfootball/worldcup
- License evidence: the project describes its football datasets as public domain / CC0-1.0.
- Format: static JSON and Football.TXT files hosted in public Git repositories; no sports API key required.
- Data: fixtures and results; coverage spans the major European domestic leagues and several world competitions, with separate regional repositories.
- Update caveat: football.json states its latest season files are auto-updated daily from upstream Football.TXT, but also notes upstream Football.TXT inputs are not currently updated automatically every day. Treat freshness as measured, not assumed.
- Verified 2026-27 files: `en.1.json` (380 match rows), `de.1.json` (306), `es.1.json` (380), `it.1.json` (380), `fr.1.json` (306), `en.2.json` (552), `nl.1.json` (306), and `pt.1.json` (306). These source-row counts were confirmed against the live files and then matched by the normalized collection audit.
- Proposed use: first source adapter for historical fixtures/results and future fixtures actually present in each season file.
- Retrieval design: use a shallow public Git clone (no GitHub API key) and sparse-checkout only the requested season folder. Do not crawl GitHub HTML or use the GitHub `/raw/` web route; GitHub's robots.txt disallows those web paths. The raw.githubusercontent.com host did not publish a robots.txt at review time.
- **Status: `parser_tested`.** Public Git retrieval and parsing of all eight configured 2026/27 files were verified in GitHub Actions on 2026-11-17. The artifact contained 8 competitions, 8 seasons, 156 teams, 2,916 fixtures, and 441 completed results. The initial structural integrity audit reported zero errors and warnings; independent inspection found no duplicate primary keys or orphan relationships.
- **Freshness failure:** the retrieved artifact's latest completed result in every competition was 2026-09-20, although it was retrieved on 2026-11-17. There were 447 fixtures dated before 2026-11-17 without result rows. GitHub commit history for all eight configured JSON files shows the latest update at 2026-09-22 09:33:49 UTC. A successful fetch therefore does not mean the source is current.
- **Not yet `validated` or `active`:** repeated fresh collections, source-update monitoring, and independent identity/coverage corroboration remain outstanding. Keep the 21-day result-age audit warning visible. Do not use stale or uncorroborated results as current prediction inputs. Do not describe standings, match statistics, injuries, or unconfigured competitions as supported by this adapter.

## Excluded — Football-Data.co.uk

- URL: https://www.football-data.co.uk/data.php
- It publishes useful CSV results and match statistics, but its own data page says use is intended for private individuals and not for commercial or data-training products using automated bots/scrapers/AI.
- Decision: do not ingest this source into OpenFooty. Its restriction conflicts with the intended AI/prediction data-engine use. Do not use a third-party mirror to evade the source's restriction.

## Pending website-source review

Potential sports websites are not approved until their own robots.txt, terms, access requirements, attribution rules, and intended reuse are checked. No hidden/undocumented endpoint, login-only page, paywall, CAPTCHA, or anti-bot control may be bypassed.

For each candidate, record:
- exact public page(s) and data types
- robots.txt outcome for the intended user agent
- terms/reuse outcome and review date
- whether pages are accessible without login or subscription
- request interval and caching rules
- parser test evidence and known gaps


## Reviewed candidates — not eligible for activation

### Cornerflick public match exports — held

- Data page: https://cornerflick.com/data
- Advertised datasets: downloadable per-match JSON, timeline CSV, lineups CSV, and team-statistics CSV; the published compilation is offered under CC BY 4.0.
- Rights limitation: Cornerflick states that the CC BY 4.0 licence covers its compilation, while underlying match facts remain subject to the data providers' terms. A reviewed Premier League match record identifies API-Football as its provider.
- Access limitation: the public data page is discoverable, but the intended automated-access/robots policy and provider-level permission for this AI data-engine use have not been verified.
- Decision: hold. Do not ingest or mirror its match statistics unless the provider rights and automated-access permission are independently confirmed in writing or replaced by an eligible source. A downstream compilation licence does not override upstream restrictions.

### open-matchday — excluded

- Repository: https://github.com/oladeeayo/open-matchday
- Advertises no-key CSVs for 75 competitions, including results, fixtures, and match statistics.
- Its README describes the compilation as informational/non-commercial and names Football-Data.co.uk among its data sources for match statistics. Football-Data.co.uk is explicitly excluded above because its terms prohibit automated AI/data-training use.
- Decision: do not ingest the compilation or use it as a mirror for excluded provider data. Its other upstream sources must be assessed individually before any independent adapter is considered.

### OpenLigaDB — probed, outside current adapter scope

- Website and terms: https://www.openligadb.de/ and https://www.openligadb.de/en/terms-of-use
- API documentation: https://api.openligadb.de/index.html
- Data licence: ODbL 1.0, with attribution and share-alike obligations for redistributed modified databases.
- Access: the documented public API is available without registration or an API key. Its terms require conservative polling, caching, a descriptive User-Agent, and backoff. This is an API, not a website-page dataset.
- Corrected live probe: GitHub Actions run `44053171617` on 2026-11-17 retrieved the 2026 catalogue. All four documented catalogue fields were populated for all 88 rows; 88 distinct shortcuts were returned.
- Target competition coverage observed in that probe:
  - Premier League (`pl`): 380 match rows; 100 finished flags and 100 rows with result objects; 280 upcoming rows with explicit UTC kickoffs; latest finished match 2026-11-08 16:30 UTC.
  - La Liga (`la1`): 380 match rows; 109 finished flags and 109 rows with result objects; 261 upcoming rows with explicit UTC kickoffs; latest finished match 2026-11-02 20:00 UTC.
  - Bundesliga (`bl1`): 306 match rows; 81 finished flags and 81 rows with result objects; 225 upcoming rows with explicit UTC kickoffs; latest finished match 2026-11-08 18:30 UTC.
  - The configured Serie A (`it1`), Ligue 1 (`fr1`), Eredivisie (`nl1`), and Primeira Liga (`pt1`) shortcuts were not present in the returned 2026 catalogue.
- Quality limitations: the provider describes the records as community-entered and disclaims accuracy, completeness, and timeliness guarantees. The probe observed result type IDs 1 and 2 but has not yet independently verified their score semantics or reconciled representative scores/team identities against a separate permitted reference. The feed does not provide the detailed match-statistics dataset required by the match-statistics milestone.
- **Decision: hold; do not activate.** Keep this candidate probe-only and outside the current website-adapters-only architecture. Do not ingest CSVs, create canonical links, or use it for predictions unless the project owner explicitly expands scope to permitted no-key public APIs and all independent reconciliation gates pass.


### Official league websites — restricted / held

- Premier League: https://www.premierleague.com/en/terms-and-conditions limits downloads to reasonable private/personal use and prohibits creating a database or reproducing/reusing/redistributing website content without prior written approval. Do not build a Premier League scraper from these pages without written permission.
- Bundesliga: https://www.bundesliga.com/en/bundesliga/info/legal-notices expressly reserves text-and-data-mining rights and prohibits automated programmes/bots from accessing, analysing, or downloading website content, specifically including AI training. Do not automate extraction from these pages.
- Other official league sites (including La Liga, Serie A, and Ligue 1) have not yet been individually reviewed; do not assume they permit automated collection.

### StatsBomb Open Data — research-only / held

- Repository: https://github.com/hudl/open-data
- Provides selected competition/season match, event, lineup, and selected 360 JSON data. Its repository describes the release as intended for research projects and genuine interest in football analytics, with attribution/logo requirements.
- Coverage is selected and historical rather than a broad current-season feed for all configured top competitions.
- Decision: do not promote it into the general collector/product pipeline without a separate licence review confirming that the intended prediction-app use is permitted. It may be suitable for a separately governed research evaluation, not as a general no-key website adapter.

## Match-statistics milestone status

No eligible, provider-cleared website source for broad current top-league match statistics has been verified yet. Keep `match_statistics.csv` empty rather than substituting restricted aggregations, undocumented endpoints, or estimated values. Continue source discovery under the same access, rights, provenance, and no-evasion rules.

## Promotion criteria

A source can move from `discovered` to `access_checked`, `parser_tested`, `validated`, and finally `active` only when each stage has evidence. A dataset or competition is not supported merely because its name appears in a repository.
