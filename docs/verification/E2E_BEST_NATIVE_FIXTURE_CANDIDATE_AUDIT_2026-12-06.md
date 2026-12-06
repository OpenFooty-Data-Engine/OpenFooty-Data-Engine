# E2E Candidate Audit Findings (2026-12-06)

## Decision

No retained candidate currently meets every E2E admission and model-readiness requirement. However, the GOAL API Everton–Fulham candidate is materially stronger for fixture identity than the OpenFootball Millwall–Sheffield United candidate. One source is sufficient to establish fixture existence; the remaining gaps are canonical identity approval, history depth and component evidence, not cross-provider corroboration.

## Candidate comparison

| Candidate | One-source existence | Provider-native fixture ID and kickoff | Canonical identity | Prior results | Current disposition |
|---|---|---|---|---|---|
| Everton vs Fulham — GOAL API | Present in retained GOAL API response | Native fixture ID and exact UTC kickoff present; source fetch time/hash retained | Candidate Engine team UUIDs exist in evidence, but no approved GOAL API team_source_links and no canonical fixture ID | OpenFootball retained artifact reports 4 current-season completed results per team; GOAL API history endpoints have not been probed | Best next candidate for a bounded single-provider history/statistics probe; not prediction-ready |
| Millwall vs Sheffield United — OpenFootball | Present in one OpenFootball source | Collector fixture key exists, but no separate source-native fixture ID or timezone is retained | Canonical team/fixture identity not approved | Millwall 8, Sheffield United 6 completed results in artifact openfooty-csv-47603544671 | Useful evidence of fixture existence; admission and full model readiness remain blocked |
| 11footy EPL catalogue | 380 EPL rows; 271 future-dated after 23 November in retained checklist | Minute-precision UTC kickoff and venue IDs are reported; a provider-native fixture ID is not established in the retained evidence | Source link not approved in the identity registry | No verified 10-per-side fixture-specific history established by this audit | Structural schedule coverage, but not a selectable canonical candidate |

## GOAL API candidate — exact retained evidence

- Provider/source namespace: goal_api
- Request: GET /v1/fixtures/date/2026-12-06
- Request outcome: HTTP 200 / COMPLETE
- Fixture: Everton vs Fulham
- Provider fixture ID: cmu74jmj3p3u8qu07wiaw9f4i
- Everton provider team ID: cmr7hvaw43yv8rx0660amc6is
- Fulham provider team ID: cmr7hvaw63yvarx06ut7n85z0
- Competition mapping candidate: Premier League / eng-pl
- Season mapping candidate: 2026/2027 / eng-pl:2026-27
- Kickoff: 2026-12-06T14:00:00Z
- Provider lifecycle: SCHEDULED
- Retrieved at: 2026-12-05T12:38:56.626309Z
- Raw artifact: #15932846882, file raw/003_544e33edf516.json
- Response SHA-256: 544e33edf5160c0e6cb93739d9cead83ba6cc214c16f41654bf3653a777223bd
- Raw response cache marker: source=cache

The retained artifact proves one-source fixture existence and preserves the provider-native fixture/team IDs, scheduled lifecycle, UTC kickoff, retrieval time and payload hash. The candidate Engine canonical team UUIDs are only proposed targets in official-profile evidence; no GOAL API team_source_links are approved and no canonical fixture ID is assigned.

## History and feature gaps

- OpenFootball's retained 2026/27 results artifact reports 4 completed results for Everton and 4 for Fulham. These counts are from OpenFootball, not from the GOAL API response, and do not establish GOAL API history coverage.
- The retained GOAL API artifact is schedule-only. Its team results, team statistics, fixture statistics and lineups endpoints were not probed in that artifact. Endpoint documentation is not response evidence.
- OpenFootball match_statistics.csv has 0 rows in the cited retained artifact.
- Availability observations in the FPL artifact are not a validated player-impact score.
- No approved scores are available for recent form, goals scored, goals conceded, home/away, strength of schedule, player availability or the four tactical subcomponents.
- The Engine's approved model-component score vector remains unavailable; do not infer scores from raw observations or feature completeness.

## Evidence-based conclusion

The GOAL API Everton–Fulham record is the strongest retained candidate for the next single-source probe because it has a true provider fixture ID, provider team IDs, scheduled lifecycle, UTC kickoff, retrieval timestamp and payload hash. It still fails canonical identity admission because source links and a canonical fixture ID are not approved. Its 10-match history and statistics coverage are unknown because the relevant GOAL API endpoints have not been queried. The Millwall–Sheffield United OpenFootball record proves fixture existence from one source, but lacks timezone/native source identity and has only 8/6 retained completed results.

No second provider is required to establish fixture existence. Do not create or approve identity links, ingest records, predict, write the ledger, train, impute missing values, or change model weights as part of this audit.

## 2025/26 history volume update (raw availability only)

The prior-season OpenFootball Championship file `2025-26/en.2.json` (commit `f27dcbef681db2c3195f9def62316ce497278781`, 2026-05-26) contains 44 full-time-score records involving Millwall and 45 involving Sheffield United. This means the candidate has abundant raw history volume in the immediately preceding season, in addition to current-season counts of 8 and 6.

It does **not** change the readiness decision: the OpenFootball source has no native match IDs or declared timezone, and the adapter leaves source_record_id, kickoff_timezone and row record_hash blank. Those records are not eligible for the strict UTC/provenance history window. The current-season file was last updated upstream on 2026-09-22, so the retained 2026-12-06 artifact is stale for current-season results.

GOAL API Everton–Fulham remains the stronger candidate for the next probe because the retained schedule response contains a provider-native fixture ID, provider team IDs, exact UTC kickoff and retrieval/hash evidence. Its team links still require approval, and its history/statistics endpoints remain unprobed.
