# Single-Source Fixture Review: Liverpool FC vs Leeds United FC

**Competition:** Premier League (eng-pl)
**Season:** 2026-27
**Match Date:** 2026-12-12
**Kickoff (Source):** 15:00 GMT
**Kickoff (Official):** 15:00 GMT (Confirmed by Premier League amendment page)
**Venue:** Anfield

## 1. Source Evidence

- **Provider:** openfootball_football_json
- **Fixture Record:** `openfootball:fixture:a614ad212f9d8e049c8f`
- **Source Team IDs:**
  - Home: `openfootball:team:b8ff1b42ab84d2c3dc91`
  - Away: `openfootball:team:0e84fadc314f32aa8198`
- **Retained Artifact:** 15913916175 (Run 47475391545)
- **Retrieval Timestamp:** 2026-12-05T03:50:13Z
- **Source URL:** https://github.com/openfootball/football.json/blob/master/2026-27/en.1.json
- **Fixture Record SHA256:** `be1f15ab459c8b652fe4ea1be0fb47fa4c9e1b43d3df5c8d1f5441d528aaa585`
- **Raw Payload SHA256:** `bb91f0ab3e8359df163bb9ec98549bfed85e200dd4c32f3bd606b5890d932dd2`

## 2. Canonical Identity Mapping

- **Liverpool FC:** `cb2d1b79-11b6-4577-8ce1-eef7d2413436` (Approved)
- **Leeds United:** `d735df4f-891a-406f-a165-0f78885c2089` (Approved)

*Evidence Review Status:* Both team identities have been reviewed and approved.

## 3. Schedule and Timezone Evidence

- **Official Schedule Evidence:** The Premier League fixture amendments page (https://www.premierleague.com/en/news/4743152/fixture-amendments-for-premier-league-matches-in-december/) lists this fixture on Dec 12 and states that all fixtures are GMT/15:00 unless stated.
- **Timezone Status:** The source record is missing a timezone field. The official schedule confirms the GMT/15:00 assumption. This is a **review item** to ensure the assumption is not contradicted by future amendments.

## 4. Prediction Readiness Assessment

**Status: NOT PREDICTION-READY**

- **Historical Data Coverage:** The latest OpenFootball data available for the 2026-27 season shows only 3-5 completed Premier League results per team. This is below the required 10-match window (latest five 60%, previous five 40%) for the model form calculation.
- **Layer2 Report Status:** The app Layer2 report is stale (generated Nov 13; last history Nov 7) and contains statistics conflicts. It cannot be used for reliable feature extraction.
- **Model Form Window:** The 10-match/60-40 model weights are fixed. The current data does not satisfy the input requirements for these weights.

## 5. Unresolved Review Items

1. **Timezone Assumption:** Confirm that the 15:00 GMT assumption remains valid and is not contradicted by any subsequent official schedule amendment.
2. **Model Form Window Coverage:** The current dataset does not provide sufficient historical data to populate the model form window. This is a data collection issue, not a code issue.
3. **Layer2 Report Freshness:** The stale Layer2 report must be regenerated or the data source refreshed before this fixture can be considered for prediction.

## 6. Required Owner Approval

- **Identity Approval:** None required (already approved).
- **Schedule Approval:** None required (confirmed by official source).
- **Canonical Fixture ID:** **NOT ASSIGNED.** This is a fixture consideration only, not a prediction-ready record. A canonical fixture ID will only be assigned after the data quality and historical coverage issues are resolved.

## 7. Provenance and Policy Compliance

- **One-Source Policy:** This review is based on the single source, OpenFootball.
- **No Imputation:** No imputed values are used for missing historical data.
- **Fixed Weights:** The 60/40 model weights are preserved; no changes are made.
- **Fail-Closed Identity:** The identity and schedule are reviewed, but the record is not promoted to a prediction-ready state due to the data quality issues.

---
*Review Date:* 2026-12-05
*Reviewer:* [Pending Owner Sign-off]
*Status:* Pending Owner Review and Sign-off