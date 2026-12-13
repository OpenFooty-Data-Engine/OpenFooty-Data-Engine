# GOAL API Single-Source Candidate Verification — 2026-12-06

## Source and retained evidence

- **Provider/source ID:** goal_api
- **Collector:** src/openfooty/goal_api_fixture_collection.py
- **Base URL:** https://api.goal-api.com/v1
- **Authentication:** the workflow uses the repository secret GOAL_API_KEY
- **Artifact:** #15932846882 (workflow run #47520748263)
- **Raw response:** raw/003_544e33edf516.json
- **Request:** GET https://api.goal-api.com/v1/fixtures/date/2026-12-06
- **Request result:** HTTP 200 / COMPLETE
- **Retrieved at:** 2026-12-05T12:38:56.626309Z
- **Response SHA-256:** 544e33edf5160c0e6cb93739d9cead83ba6cc214c16f41654bf3653a777223bd
- **Raw response cache marker:** source=cache

## Single-source fixture candidate

- **Fixture:** Everton vs Fulham
- **Provider fixture ID:** cmu74jmj3p3u8qu07wiaw9f4i
- **Everton provider team ID:** cmr7hvaw43yv8rx0660amc6is
- **Fulham provider team ID:** cmr7hvaw63yvarx06ut7n85z0
- **Competition mapping candidate:** Premier League, Engine canonical competition eng-pl
- **Season mapping candidate:** 2026/2027, Engine canonical season eng-pl:2026-27
- **Kickoff:** 2026-12-06T14:00:00Z
- **Provider lifecycle:** SCHEDULED

The Premier League date query itself completed successfully. The overall multi-competition collector later reported STOPPED after an HTTP 400 on an unrelated competition; that unrelated failure does not invalidate this completed Premier League request.

## Identity status

- Engine canonical-team UUID candidates recorded in official-profile/membership evidence (not yet persisted as canonical registry records): Everton 9a1b3a22-3f75-4e27-ab05-244db9bcf971; Fulham afc8affa-f823-454d-baee-826ec761f2d0.
- These UUIDs are **candidate Engine canonical_team_id values** recorded in evidence and are only proposed mapping targets for the GOAL API provider IDs. The identity-registry design is approved for implementation planning only; the canonical_teams/team_source_links registry schema and production records are not yet implemented. These UUIDs do not approve a GOAL API source link.
- No GOAL API team_source_links are approved in the Engine identity registry.
- No canonical fixture ID has been assigned.
- No canonical ingestion or prediction has occurred.
- These proposed UUIDs belong to the Engine canonical-team namespace, not the app's legacy Sportmonks-derived canonical_entity_id namespace. Engine remains the identity authority. The app's existing provider_entity_links table is legacy compatibility data, not the Engine crosswalk. The Engine-side source mapping belongs in team_source_links.

## Admission conclusion

One valid provider is sufficient for fixture consideration; a second-source corroboration is not required. This GOAL API record supplies a provider fixture ID, provider team IDs, SCHEDULED lifecycle, exact UTC kickoff, retrieval time and retained response hash. It is therefore a valid **single-source fixture candidate** for identity review.

It is not yet an approved canonical fixture: the GOAL API team_source_links and canonical fixture ID remain unassigned. Do not treat the provider IDs as canonical IDs or write app-side crosswalks. The app's current identity namespace is Sportmonks-derived and differs from Engine canonical_team_id; a reviewed Engine-to-app bridge or versioned identity-aware contract is still required before the legacy app prediction ledger can consume this fixture. The v2 picker is read-only and does not execute predictions. This document approves no ingestion, prediction or training.

No licensing or redistribution determination is made by this collector or this review.