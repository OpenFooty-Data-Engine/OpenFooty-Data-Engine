# Goal API Single Source Candidate Verification (2026-12-06)

This document verifies the successful retrieval of fixture data using the Goal API, adhering strictly to the single-source mandate.

**Source Configuration:**
- Repository: `src/openfooty/goal_api_fixture_collection.py`
- Base URL: `https://api.goal-api.com/v1`
- Authentication: Requires `secrets.GOAL_API_KEY` to be present in the execution environment.

**Fixture Retrieval Details:**
- Artifact ID: #15932846882
- Raw Data File: `raw/003_544e33edf516.json`
- API Endpoint: GET `/fixtures/date/2026-12-06`
- HTTP Status: 200/COMPLETE
- Retrieval Timestamp: `2026-12-05T12:38:56.626309Z`
- Response SHA-256: `544e33edf5160c0e6cb93739d9cead83ba6cc214c16f41654bf3653a777223bd`
- Fixture ID: `cmu74jmj3p3u8qu07wiaw9f4i`
- Competition: Premier League (`eng-pl`), Season: `eng-pl:2026-27`
- Everton Provider Team: `cmr7hvaw43yv8rx0660amc6is`
- Fulham Provider Team: `cmr7hvaw63yvarx06ut7n85z0`
- Kickoff Time: `2026-12-06T14:00:00Z`
- Status: SCHEDULED

**Verification Notes:**
- This successful Premier League query is distinct from unrelated overall collector STOPPED/HTTP_400 events.
- One provider suffices; corroboration is not required.
- Canonical Everton ID: `9a1b3a22-3f75-4e27-ab05-244db9bcf971`
- Canonical Fulham ID: `afc8affa-f823-454d-baee-826ec761f2d0`