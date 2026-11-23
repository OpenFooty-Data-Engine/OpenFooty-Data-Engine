## Football-Data.co.uk CSV qualification correction (23 November 2026)

A bounded test of the actual 2026/27 CSV files corrects the earlier page-only assumption: these files are completed-match result datasets, not upcoming-fixture schedules.

| Competition | File | Rows | Latest match date | Future-dated rows | Missing full-time result rows |
|---|---|---:|---|---:|---:|
| Spanish Segunda | SP2.csv | 151 | 16 Nov 2026 | 0 | 0 |
| Italian Serie B | I2.csv | 110 | 8 Nov 2026 | 0 | 0 |
| French Ligue 2 | F2.csv | 108 | 7 Nov 2026 | 0 | 0 |

Each file has 113 columns and zero duplicate date/home/away keys in the inspected sample. The rows contain full-time scores/results, statistics and extensive odds fields. None contains a future-dated fixture row. These datasets therefore do **not** qualify as Layer 4 upcoming-fixture sources. They may be assessed separately as completed-results research data, subject to their existing source restrictions.

The CSVs were fetched only for this bounded qualification check; no raw file was retained in the repository and no payload hash is claimed. Football-Data.co.uk's Notes.txt attributes current results to XScores, match statistics to BBC, Flashscore, ESPN Soccer, Bundesliga.de, Gazzetta.it and Football.fr, and odds to Betbrain/individual bookmakers. The complete upstream rights chain remains unresolved.

The source stays `ASSESSMENT_REQUIRED`, with `qualification` and `permission_followup` only. No collection switch changed. The separate Open-matchday fixture feed for these three competitions remains quarantine-only and does not count as approved automated coverage.

## Original discovery evidence

# Layer 4 — second-division fixture source discovery update (23 November 2026)

## New discovery evidence

Football-Data.co.uk's current-season pages list 2026/27 CSV data for three of the five remaining target competitions:

| Target | Listed data | Page last updated in the retrieved search result | Discovery status |
|---|---|---:|---|
| Spanish Segunda División | La Liga Segunda Division | 16 November 2026 | Current-season candidate found |
| Italian Serie B | Serie B | 9 November 2026 | Current-season candidate found |
| French Ligue 2 | Division 2 | 26 October 2026 | Current-season candidate found |

Evidence pages:
- Spain: https://www.football-data.co.uk/spainm.php
- Italy: https://www.football-data.co.uk/italym.php
- France: https://www.football-data.co.uk/francem.php
- General data and update information: https://www.football-data.co.uk/data.php

The pages advertise 2026/27 season CSVs for these divisions. The source describes its files as free for quantitative testing and publishes a twice-weekly update cadence. The repository's existing rights screen limits any use to non-commercial research, manual download or light automation at most twice per week, and excludes automated daily collection and model training without written permission. The source also acknowledges upstream data providers; the complete upstream rights chain has not been established.

## Decision under the revised guideline

- Source status remains `ASSESSMENT_REQUIRED`.
- Allowed operations remain `qualification` and `permission_followup` only.
- No `quarantine_collection`, production collection, canonical ingestion, redistribution, training or prediction use is enabled.
- The initial page-only review did not download files; the subsequent bounded qualification test on 23 November 2026 did fetch the three CSVs and established that they contain completed results only.
- The three CSVs are no longer counted as upcoming-fixture candidates. They remain results-only candidates for separate rights assessment; this does not change the 19/20 overall discovery-source count because the three leagues still have separate Open-matchday fixture candidates in quarantine.

## Coverage accounting

- The earlier 18/20 discovery count was page-discovery evidence, not fixture qualification. These three CSVs do not add to upcoming-fixture coverage.
- Automated/collection-approved coverage remains unchanged at 15/20.
- Saudi Pro League remains without a rights-cleared current-season candidate.
- AFCON 2027 finals remain without a finals fixture source; qualifier schedules are not substituted.

## Next evidence needed

A permitted manual research workflow may be considered separately from the automated daily pipeline. Before any download or retention, document the exact non-commercial research scope, the maximum twice-weekly access limit, the upstream rights status, permitted retention, and the prohibition on redistribution/training. Automated daily use requires written permission. No permission request has been sent.
