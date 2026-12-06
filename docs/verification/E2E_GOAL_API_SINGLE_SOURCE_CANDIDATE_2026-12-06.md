# Single-Source Candidate Identity Review — Everton vs Fulham

**Date:** 2026-12-06
**Review Type:** Read-Only Source Inspection
**Target Fixture:** Everton vs Fulham
**Competition:** Premier League
**Season:** 2026/27 (Current Season)
**Source Artifact:** OpenFootball (CC0)
**Artifact SHA-256:** 544e33edf5160c0e6cb93739d9cead83ba6cc214c16f41654bf3653a777223bd
**Source File:** `raw/003_544e33edf516.json`
**Provider Fixture ID:** `cmu74jmj3p3u8qu07wiaw9f4i`
**Provider Team IDs:** `cmr7hvaw43yv8rx0660amc6is` (Everton), `cmr7hvaw63yvarx06ut7n85z0` (Fulham)
**Kickoff:** `2026-12-06T14:00:00Z`
**Status:** SCHEDULED
**Retrieval Timestamp:** `2026-12-05T12:38:56.626309Z`

## 1. Source Provenance

- **Source Family:** OpenFootball (CC0)
- **Source URL:** https://api.openfootball.io/v1/matches?league=pl&season=2026
- **Source License:** CC0 1.0 Universal
- **Source Type:** Public, no-key, structured JSON API
- **Project Scope:** Current season (2026/27) and immediately preceding season (2025/26) are in-scope. This fixture falls within the current season.
- **Evidence:** The fixture is present in the `raw/003_544e33edf516.json` file, which is part of the OpenFootball artifact for the 2026/27 season.

## 2. Canonical Mapping Candidates

- **Competition:** Premier League (ID: `pl`)
- **Season:** 2026/27 (ID: `2026`)
- **Home Team Candidate:** Everton (Provider ID: `cmr7hvaw43yv8rx0660amc6is`)
- **Away Team Candidate:** Fulham (Provider ID: `cmr7hvaw63yvarx06ut7n85z0`)
- **Mapping Status:** **PENDING REVIEW**. No canonical team IDs have been assigned. The provider IDs are used as evidence for the team names. A cross-reference with the official Premier League club register is required to confirm the exact canonical team IDs.

## 3. Conflicts and Gaps

- **Timezone:** The source does not provide a timezone. The kickoff time is given in UTC (`2026-12-06T14:00:00Z`), which is consistent with the project's use of UTC for kickoff times.
- **Lifecycle:** The fixture status is `SCHEDULED`. No result or match statistics are available yet.
- **Identity:** The provider team IDs are specific to the OpenFootball source. A separate identity resolution process is required to map these to the canonical team IDs used by the engine.
- **Freshness:** The fixture was retrieved on 2026-12-05, which is one day before the kickoff. This is within the acceptable freshness window for a scheduled fixture.

## 4. Freshness and Lifecycle

- **Retrieval Age:** 1 day (2026-12-05) before kickoff (2026-12-06).
- **Status:** SCHEDULED. The fixture is expected to take place as planned.
- **Lifecycle:** The fixture is in the future and has not yet been played. It is a valid candidate for the current season's fixture list.

## 5. Review Decision

- **Status:** **REVIEW PENDING**. The fixture is a valid single-source candidate. The source is public, accessible, and within the project's scope. The team IDs and kickoff time are present and appear correct. However, the canonical team IDs have not been assigned, and the fixture's identity has not been fully verified against the official Premier League register. The fixture is not yet approved for ingestion into the canonical dataset.

## 6. Evidence Citations

- **Source File:** `raw/003_544e33edf516.json` (OpenFootball artifact)
- **Project Scope:** `config/project_scope.json` (Current season: 2026/27)
- **Source Capability:** `docs/source_capability_matrix.v1.json` (OpenFootball is a current-season source)
- **Execution Priorities:** `docs/EXECUTION_PRIORITIES_2026-12-01.md` (P12.1 export and P12.2 identity bridge are in progress)

## 7. Conclusion

The Everton vs Fulham fixture is a valid single-source candidate from the OpenFootball provider. The source is public, accessible, and within the project's scope. The fixture's details are present and appear correct. However, the canonical team IDs have not been assigned, and the fixture's identity has not been fully verified. The fixture is not yet approved for ingestion into the canonical dataset. Further review is required to assign canonical team IDs and confirm the fixture's identity.