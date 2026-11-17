# Public Source Register

Last reviewed: 2026-11-17

This register distinguishes data feeds that have a clear reuse grant from ordinary sports websites whose automated-access and reuse rules still need review. A public URL is not, by itself, permission to crawl or republish its contents.

## Candidate A — OpenFootball public-domain datasets

- Repositories: https://github.com/openfootball/football.json, https://github.com/openfootball/england, https://github.com/openfootball/espana, https://github.com/openfootball/europe, https://github.com/openfootball/world, https://github.com/openfootball/worldcup
- License evidence: the project describes its football datasets as public domain / CC0-1.0.
- Format: static JSON and Football.TXT files hosted in public Git repositories; no sports API key required.
- Data: fixtures and results; coverage spans the major European domestic leagues and several world competitions, with separate regional repositories.
- Update caveat: football.json states its latest season files are auto-updated daily from upstream Football.TXT, but also notes upstream Football.TXT inputs are not currently updated automatically every day. Treat freshness as measured, not assumed.
- Verified 2026-27 files: `en.1.json` (380 match rows), `de.1.json` (306), `es.1.json` (380), `it.1.json` (380), and `fr.1.json` (306). These counts describe rows in the source files, not independently verified fixture completeness.
- Proposed use: first source adapter for historical fixtures/results and future fixtures actually present in each season file.
- Retrieval design: use a shallow public Git clone (no GitHub API key) and sparse-checkout only the requested season folder. Do not crawl GitHub HTML or use the GitHub `/raw/` web route; GitHub's robots.txt disallows those web paths. The raw.githubusercontent.com host did not publish a robots.txt at review time.
- **Status: `parser_tested`.** Public Git retrieval and parsing of all five configured 2026/27 files were verified in GitHub Actions on 2026-11-17. The live collection produced 5 competitions, 5 seasons, 96 teams, 1,752 fixtures, and 233 completed results. The integrity audit passed with zero errors and zero warnings. The CI artifact contains the normalized CSV files and `collection_audit.json`.
- **Not yet `validated` or `active`:** this is one successful live run, not a freshness trend. Repeated scheduled runs, source-update monitoring, and independent identity/coverage corroboration remain outstanding. Do not describe standings, match statistics, injuries, or unconfigured competitions as supported by this adapter.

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

## Promotion criteria

A source can move from `discovered` to `access_checked`, `parser_tested`, `validated`, and finally `active` only when each stage has evidence. A dataset or competition is not counted as supported just because a repository lists its name.
