# martj42 international results — read-only qualification audit

**Review date:** 2026-11-17  
**Retrieval timestamp:** 2026-11-17T19:20:00+03:00 (East Africa Time)  
**Repository:** https://github.com/martj42/international_results  
**Branch:** `master`  
**Pinned repository commit:** `b0948cb558c927c357db4067eac5b37b96d0e4bb` (2026-10-31T10:12:59Z)  
**Decision:** `discovered` / `held` for historical-only evaluation. Not validated, not active, not a future-fixture source.

## 1. Scope and access review

This was a read-only inspection of the public repository's current Git blobs and README/LICENSE. Retrieval used GitHub's repository API through the connected GitHub integration; no website scraping, private endpoint, sports API key, login-wall bypass, CAPTCHA, or data ingestion was performed.

The repository is public and the README identifies the data as an openly shared collection. The repository includes a `CC0-1.0` LICENSE. GitHub's `github.com/robots.txt` disallows crawling the HTML `/raw/` route and other web paths; the raw.githubusercontent.com host returned 404 for `/robots.txt`. Do not use HTML crawling. If a future adapter is approved, use a shallow public Git clone or documented Git API retrieval, with bounded polling and source-version pinning.

The README says records were gathered from multiple sources including Wikipedia, RSSSF, and individual football associations. It does not provide record-level citations or a source field per match. The repository is a separate data family from OpenFootball, but the absence of row-level lineage prevents confirming the provenance and rights of every underlying record. The CC0 statement is positive licence evidence for the repository author's contribution; it does not independently prove that the author can waive all rights in every upstream contribution.

## 2. Pinned files and integrity

All hashes below refer to the exact UTF-8 content retrieved from the pinned repository state on the review date. Git blob SHA is included to bind each file to Git's object database; SHA-256 is calculated over the retrieved file bytes.

| File | Rows (excluding header) | Date range | Git blob SHA | SHA-256 |
|---|---:|---|---|---|
| `results.csv` | 49,940 | 1872-11-30 to 2026-10-06 | `9999a4b380b16189825884a8dab4dc869c847f72` | `09aac809e317f3004c69720a38addb656c49ebb19f1937deab96f96e3362257a` |
| `shootouts.csv` | 700 | 1967-08-22 to 2026-10-05 | `f2434094637a790c05a9e73a5b26cecdf75bab2f` | `072b445adf5183fbe981087857e5b64c8f17abfdbf257b1822ceacb4a37919fa` |
| `goalscorers.csv` | 47,914 | 1916-07-02 to 2026-07-19 | `3f0f9aa163afadba4d22b7d2f4955af901f330bb` | `e02b25cfcad3fca9af79a5cf075c33a6875416d6d80e5ab42514535cb0d639fe` |
| `former_names.csv` | 36 | n/a | `3d12ea7b4ee88682e4cdd33837f518d17be13300` | `2d57f59a3ac13b24c2fcf208ced5a38710529d122da38929838d0980b002677e` |

The README is stale relative to the pinned CSVs: it describes 49,459 results through 2024, while the actual `results.csv` contains 49,940 rows through 2026-10-06 (481 more rows and a later date range). The actual `goalscorers.csv` has nine columns, including `minute` and `assist`; the README's listed schema omits those two columns. Any future adapter must validate actual headers rather than trust README counts/schema.

## 3. Competition coverage observed in the files

Counts below are exact matches on the dataset's tournament labels; they are not a completeness certification.

| Tournament label | Rows |
|---|---:|
| FIFA World Cup (final tournaments) | 1,068 |
| FIFA World Cup qualification | 8,771 |
| African Cup of Nations (final tournaments) | 845 |
| African Cup of Nations qualification | 2,387 |

Additional targeted checks:
- The 2026 FIFA World Cup label contains 104 rows, matching the official tournament's 104-match format.
- The 2025 Africa Cup of Nations edition contains 52 rows across 2025-12 and 2026-01 (36 rows dated in 2025 and 16 in 2026).
- The latest AFCON-qualification row in this file is dated 2026-10-06.
- The dataset is men's senior international matches only, as stated in the README. It excludes Olympic matches, youth/B teams and league selections.
- The CSV contains completed-result records only. It does not provide upcoming fixtures, kickoff times, time zones, fixture status, competition IDs, season IDs, or provider-native match IDs. It therefore receives no future-fixture coverage credit.

## 4. Structural and semantic quality checks

For `results.csv`:
- 49,940 data rows; all dates matched the expected `YYYY-MM-DD` form.
- No missing home or away scores were found.
- One duplicate key exists when keyed by `date + home_team + away_team`: 1974-02-17, Tahiti vs New Caledonia. The two rows conflict: 2-1 and 1-2. There is no source-native match ID to disambiguate them. Both rows must remain held; neither score should be selected automatically.
- Team names in historical rows are mapped to current team names, while country names reflect the country name at the time of the match. `former_names.csv` supplies 36 explicit historical-name mappings. This is useful for broad historical analysis but is not a source-native identity history.

For `shootouts.csv`:
- 700 rows; all rows have a winner.
- 431/700 rows have an empty `first_shooter` field.
- The README describes shootout winners separately from the full-time score. The 2022 World Cup final is represented as 3-3 in `results.csv`, with Argentina as the shootout winner in `shootouts.csv`. This is the correct separation of played score and shootout outcome for that example.

For `goalscorers.csv`:
- 47,914 rows with nine actual columns: `date, home_team, away_team, team, scorer, minute, own_goal, penalty, assist`.
- 44 rows have an empty/NA scorer value; 45,838 rows have an empty/NA assist value. Treat scorer/assist coverage as partial, not complete.

The README says result scores include extra time but exclude penalty shootouts. The files do not include a general outcome-type field distinguishing played scores from later administrative/forfeit decisions. That omission matters for at least one current AFCON record described below.

## 5. Targeted independent spot-check

A small, deliberately selected sample was compared with FIFA/CAF official material. This is not a random sample, does not establish a dataset-wide error rate, and does not validate all records.

| Competition / match | CSV value | Independent official evidence | Finding |
|---|---|---|---|
| 2026 FIFA World Cup final, Spain vs Argentina (2026-07-19) | 1-0 | FIFA's final report records Spain 1-0 Argentina | Agrees |
| 2022 FIFA World Cup final, Argentina vs France (2022-12-18) | 3-3; shootout winner Argentina | FIFA records 3-3 and Argentina winning 4-2 on penalties | Agrees; shootout is separately represented |
| 2019 AFCON final, Senegal vs Algeria (2019-07-19) | 0-1 | CAF records Algeria winning 1-0 | Agrees |
| 2023 AFCON final, Côte d'Ivoire vs Nigeria (2024-02-11) | 2-1 | CAF's final live report records Côte d'Ivoire 2-1 Nigeria | Agrees |
| 2025 AFCON final, Morocco vs Senegal (2026-01-18) | 3-0 Morocco | CAF's 2026-03-17 Appeal Board decision later declared Senegal to have forfeited the final and recorded 3-0 for Morocco. CAF's original match report records the played result as Senegal 1-0 Morocco after extra time. | Matches the later official administrative result, not the played score. Without an outcome-type/provenance field, this row is ambiguous for match-performance training and must be held for that use. |

Official references:
- FIFA 2026 final: https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/articles/spain-argentina-final-report-highlights
- FIFA 2022 final: https://www.fifa.com/en/tournaments/mens/worldcup/articles/argentina-france-2022-final-greatest-games
- CAF 2019 AFCON: https://www.cafonline.com/afcon2025/news/a-year-ago-algeria-ruled-the-continent/
- CAF 2023 AFCON: https://www.cafonline.com/caf-africa-cup-of-nations/news/re-live-updates-cote-divoire-2-1-nigeria-totalenergies-caf-afcon-final/
- CAF original 2025 AFCON final report: https://www.cafonline.com/afcon2025/news/gueye-extra-time-stunner-hands-senegal-totalenergies-caf-afcon-2025-title/
- CAF Appeal Board decision: https://www.cafonline.com/news/caf-appeal-board-media-statement

## 5.1 Expanded 2026 tournament-stage cross-check (2026-11-17)

A second targeted sample checked recent tournament records across knockout stages. It remains a purposive sample, not a random sample or a dataset-wide accuracy estimate.

### 2026 FIFA World Cup — 10 knockout matches

The following 10 results in `results.csv` matched FIFA's official 2026 knockout-stage schedule/results page:

| Date | Match | CSV score | FIFA score | Finding |
|---|---|---:|---:|---|
| 2026-07-04 | Canada vs Morocco | 0-3 | 0-3 | Agrees |
| 2026-07-05 | Brazil vs Norway | 1-2 | 1-2 | Agrees |
| 2026-07-06 | Portugal vs Spain | 0-1 | 0-1 | Agrees |
| 2026-07-07 | Argentina vs Egypt | 3-2 | 3-2 | Agrees |
| 2026-07-09 | France vs Morocco | 2-0 | 2-0 | Agrees |
| 2026-07-10 | Spain vs Belgium | 2-1 | 2-1 | Agrees |
| 2026-07-11 | Norway vs England | 1-2 | 1-2 | Agrees |
| 2026-07-11 | Argentina vs Switzerland | 3-1 | 3-1 | Agrees |
| 2026-07-14 | France vs Spain | 0-2 | 0-2 | Agrees |
| 2026-07-19 | Spain vs Argentina | 1-0 | 1-0 | Agrees |

Result: **10/10 matched**. FIFA's official page confirms the tournament comprised 104 matches; the pinned CSV contains 104 rows labelled `FIFA World Cup` for 2026. This checks a recent knockout sample only; it does not verify every group-stage row or historical World Cup season.

### 2025 AFCON — 8 matches across group, quarter-final, semi-final, bronze and final

| Date | Match | CSV score | Official CAF evidence | Finding |
|---|---|---:|---|---|
| 2025-12-26 | Morocco vs Mali | 1-1 | CAF match-day record lists Morocco 1-1 Mali | Agrees |
| 2025-12-29 | Morocco vs Zambia | 3-0 | CAF match report records Morocco 3-0 Zambia | Agrees |
| 2026-01-09 | Senegal vs Mali | 1-0 | CAF live report records Senegal 1-0 Mali | Agrees |
| 2026-01-09 | Cameroon vs Morocco | 0-2 | CAF live report records Cameroon 0-2 Morocco | Agrees |
| 2026-01-14 | Senegal vs Egypt | 1-0 | CAF live report records Senegal 1-0 Egypt | Agrees |
| 2026-01-14 | Morocco vs Nigeria | 0-0 | CAF records 0-0 after extra time; shootout winner is separate | Agrees for played score |
| 2026-01-17 | Nigeria vs Egypt | 0-0 | CAF records 0-0; Nigeria won the shootout | Agrees for played score |
| 2026-01-18 | Morocco vs Senegal | 3-0 | CAF Appeal Board later recorded a 3-0 forfeit win for Morocco; original match report records Senegal 1-0 after extra time | Agrees with current CAF administrative result, not the played score |

The 2025 AFCON final requires a time- and outcome-aware interpretation. CAF's Appeal Board decision of 17 March 2026 recorded a 3-0 forfeit win for Morocco, overturning the 1-0 on-field win for Senegal. Senegal appealed to the Court of Arbitration for Sport (CAS); after the 8 October 2026 hearing, CAS said a complete award was expected at the end of November 2026. As of this audit date (17 November 2026), that appeal is pending. The CSV's 3-0 value matches the current CAF administrative ruling, but its schema has no field identifying it as an awarded/forfeit result or preserving the earlier played score. Keep this row held for match-performance training until the CAS process and event semantics are resolved.

Official references:
- FIFA 2026 knockout results and 104-match tournament: https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/articles/knockout-stage-match-schedule-bracket
- CAF Morocco 1-1 Mali and other match-day scores: https://www.cafonline.com/afcon2025/news/totalenergies-caf-men-of-the-match/
- CAF Morocco 3-0 Zambia: https://www.cafonline.com/afcon2025/news/el-kaabi-brace-powers-morocco-to-win-bafana-brave-fightback-egypt-top-group-and-mali-reach-knockout-stage/
- CAF Senegal 1-0 Mali and Cameroon 0-2 Morocco: https://www.cafonline.com/afcon2025/news/re-live-afcon-2025-rolling-updates-of-todays-action-cameroon-0-2-morocco-and-senegal-1-0-mali/
- CAF Senegal 1-0 Egypt and Morocco 0-0 Nigeria: https://www.cafonline.com/afcon2025/news/re-live-afcon-2025-rolling-updates-of-todays-action-morocco-4-2-on-pen-nigeria-and-senegal-1-0-egypt/
- CAF Nigeria 0-0 Egypt: https://www.cafonline.com/afcon2025/news/afcon-2025-nwabali-comes-big-as-nigeria-clinch-bronze-in-casablanca/
- CAF Appeal Board 3-0 forfeit decision: https://www.cafonline.com/news/caf-appeal-board-media-statement
- CAS current media updates and procedure status: https://www.tas-cas.org/en/media/media-releases

## 6. Decision and required follow-up

**Status remains `discovered` / `held` for historical-only evaluation.** The repository provides useful breadth for World Cup and AFCON historical results and its stated CC0 licence is promising. However, it is not promoted because:
1. record-level upstream provenance and rights cannot be established from the available README/CSV;
2. the duplicate Tahiti–New Caledonia key has conflicting scores;
3. administrative/forfeit outcomes are not distinguishable from played scores in the schema; the 2025 AFCON final currently reflects CAF's 3-0 forfeit ruling while the played score was 1-0 Senegal, and a CAS appeal remains pending with an award expected at the end of November 2026;
4. the README's counts and goalscorer schema are stale;
5. it has no future fixtures, kickoff times, or fixture IDs.

Before any adapter or canonical ingestion, obtain/record a clearer upstream provenance and rights basis, define a deterministic quarantine for the duplicate, and define how awarded/forfeit results are represented separately from played scores. If later accepted, pin each repository commit, preserve original CSV rows and file hashes, derive stable observation identifiers without inventing provider-native IDs, and keep all source observations separate from canonical results until independently verified.

**No adapter, download into project data directories, canonical CSV write, identity mapping, training, or prediction use was performed as part of this audit.**
