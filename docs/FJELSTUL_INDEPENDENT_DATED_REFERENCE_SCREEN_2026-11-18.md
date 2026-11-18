# Independent dated-reference candidate screen for Fjelstul residuals — 2026-11-18

## Decision

**No new source is approved as an independent, rights-cleared, full-scope reference for the 19,732 Fjelstul rows without a Sean identity candidate.** Two candidates merit bounded follow-up; the others are excluded or held for specific reasons. No new data were downloaded into the project, and no match rows were published.

## Candidate screen

| Candidate | Date/coverage evidence | Licence / rights evidence | Independence and scope assessment | Decision |
|---|---|---|---|---|
| `schochastics/football-data` | README describes 1,237,935 dated matches across 207 top-tier domestic leagues and 20 international tournaments, 1888–2023. | Repository declares Open Data Commons Attribution (ODC-By). | Potentially useful as an independent dated cross-check for English top-flight seasons only. README warns older records contain errors and team merge/split/dissolution identities are inconsistent. No row-level upstream citations or source-by-source provenance are supplied in README. It is not a substitute for all four English tiers. | **HOLD — bounded top-flight candidate.** Before any use, inspect the ODC-By terms, pin a release/commit and hash, identify the England competition rows, test overlap and source dependence, and request/record maintainer provenance clarification. No bulk promotion. |
| `jalapic/engsoccerdata` | README describes England top-four-tier results from 1888 to 2025, with match dates. Its England dataset documentation reports 208,028 rows, the same row count as the pinned Fjelstul source. | DESCRIPTION says GPL (>=2) for the R package; README separately says the data are free for non-commercial use. The data rights are not cleanly separated from the package-code licence. | Exact same reported row count and overlapping historical scope create a strong duplication/shared-lineage risk; no evidence establishes independent compilation. The explicit non-commercial statement is incompatible with this commercial-product qualification path unless clarified in writing. | **EXCLUDE as independent/commercial reference** unless the maintainer clarifies both data provenance and commercial reuse rights. |
| `footballcsv/england` / `openfootball/england` | NOTES says top-four-tier coverage 1888–2016 with dates. | Repository declares CC0 1.0. | README says the files are a 1:1 CSV mirror of openfootball/england; NOTES says the data were originally adapted from engsoccerdata. Therefore this is not an independent source family, despite the permissive repository-level declaration. CC0 also cannot waive rights the affirmer does not own. | **EXCLUDE as independent corroboration.** It may be a source-family comparison only where the existing OpenFootball source is already under review. |
| `football-data.co.uk` | Public data page lists match results and named source contributors including Xscores, Sportinglife, BBC Football, ESPN Soccer and Flashscore. Its historical CSVs cover modern seasons (commonly from 1993/94). | Public data page says the data are made available for league match-prediction purposes; it does not establish a broad open-data licence for automated bulk reuse, redistribution or model training. | Potentially useful for a modern-era dated spot-check if permission and precise terms are confirmed. It cannot address 1888–1992 and its compilation is itself secondary. | **HOLD — written permission/terms clarification required** before automated retrieval, retention, training or product display. |
| RSSSF historical domestic results | Season-by-season historical domestic results archive exists and can help locate dated historical records. | RSSSF states its archive data are subject to copyright. | Useful for manual research leads, not a rights-cleared bulk dataset or automated validation feed. | **MANUAL RESEARCH ONLY**, respecting copyright and source-specific terms. |
| Proyecto Libero | Public archive advertises cited match sources and release-specific provenance. The current catalogue screen lists five competitions (Balkan Cup, UEFA European Championship, Confederations Cup, Nordic Championships and World Cup), not English domestic leagues. | Release data described as CC BY 4.0, with data cited under the licences of their sources. | Stronger provenance model but wrong competition scope for this residual English league task. | **OUT OF SCOPE** for this milestone. |

## Required next work

1. Obtain maintainer clarification for the ODC-By candidate on the English top-flight source lineage and the origin of older records. If provenance is sufficiently distinct, run an aggregate-only, date-aware comparison for the top-flight subset only.
2. Ask football-data.co.uk for written permission and a precise statement covering automated collection, retention, historical results, redistribution, evaluation and model training. Do not infer permission from public download access.
3. For lower divisions and pre-1993 fixtures, seek primary or official dated records case by case (league/club records and contemporary newspaper scans). Do not scrape or republish archives whose rights do not permit it.
4. Keep all 19,732 no-candidate rows and 5,639 unresolved team-side occurrences held until an independent dated source actually supports a fixture-level identity.
5. Keep both score disagreements held. The manual spot-checks are targeted research, not qualification.

## Safeguards

- No data downloaded, ingested, transformed or promoted by this screen.
- No source is credited as independent merely because it has a separate repository or licence badge.
- Preserve source family, pinned version, hashes, date coverage, competition scope and rights notes separately.
- No production writes, canonical ingestion, training, prediction-ready credit or source activation.

## References

- schochastics dataset README: https://github.com/schochastics/football-data
- engsoccerdata README and package metadata: https://github.com/jalapic/engsoccerdata
- footballcsv England README, NOTES and CC0 notice: https://github.com/footballcsv/england
- football-data.co.uk data and source page: https://football-data.co.uk/data.php
- RSSSF historical domestic results and charter: https://rsssf.org/histdom.html and https://rsssf.org/charter.html
- Proyecto Libero catalogue: https://proyectolibero.org/en/
