# OpenFootball 2026/27 kickoff-time coverage audit

**Reviewed:** 2026-11-17  
**Source:** OpenFootball `football.json`, season `2026-27`  
**Method:** Read-only inspection of the eight configured raw JSON competition files and comparison with the combined collection artifact from GitHub Actions run `44079406971` (artifact `14327160033`). No records were changed or promoted.

## Findings

The eight raw source files contain 2,916 fixture rows. A source `time` field is present in 1,413 rows (48.46%); 1,503 rows (51.54%) have no time field. The normalized `fixtures.csv` `kickoff_time_local` populated counts exactly match the raw JSON counts below. The `kickoff_timezone` field is empty for all 2,916 rows.

| Competition | Fixture rows | Raw source time present | Time missing |
|---|---:|---:|---:|
| Premier League | 380 | 380 (100.00%) | 0 |
| Championship | 552 | 288 (52.17%) | 264 |
| Bundesliga | 306 | 108 (35.29%) | 198 |
| La Liga | 380 | 90 (23.68%) | 290 |
| Serie A | 380 | 120 (31.58%) | 260 |
| Ligue 1 | 306 | 114 (37.25%) | 192 |
| Eredivisie | 306 | 206 (67.32%) | 100 |
| Primeira Liga | 306 | 107 (34.97%) | 199 |
| **Total** | **2,916** | **1,413 (48.46%)** | **1,503** |

## Interpretation and handling

- A missing source `time` remains blank in the canonical CSV. Do not substitute a conventional kickoff time such as 15:00.
- A populated `time` is only a source-provided local clock value. The inspected files do not provide an IANA timezone or UTC offset, and the normalized `kickoff_timezone` is blank. Do not convert these values to UTC or claim an exact kickoff instant without separate timezone evidence.
- Time-field presence is not evidence that the listed kickoff has been independently verified or is still current.
- The Premier League's 380/380 time coverage is a completeness observation, not an accuracy certification.
- Competitions with partial time coverage must be reported as partial for kickoff-time availability. Missing times must not be imputed during fixture ingestion, standings, model features, or prediction preparation.
- These findings concern the 2026/27 OpenFootball source snapshot retrieved on 2026-11-17; coverage can change on later source revisions.

## Reproduction

The source files inspected were:

- `https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/en.1.json`
- `https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/en.2.json`
- `https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/de.1.json`
- `https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/es.1.json`
- `https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/it.1.json`
- `https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/fr.1.json`
- `https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/nl.1.json`
- `https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/pt.1.json`

For each file, count match objects with a non-empty `time` property and compare that count with non-empty `kickoff_time_local` values for the corresponding competition in the combined CSV artifact.

## Decision

No source status or competition readiness changes. OpenFootball remains `parser_tested`, with its separate historical-result freshness warning. This audit adds a measurable kickoff-time completeness constraint; it does not validate source accuracy, timezone semantics, fixture identities, or prediction readiness.
