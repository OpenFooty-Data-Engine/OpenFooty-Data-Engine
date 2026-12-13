# API Ninjas technical qualification checkpoint — 29 November 2026

## Scope and evidence

This is a technical evidence report only. The project owner has explicitly authorized API Ninjas for intended project uses; this document records technical qualification and does not provide legal interpretation.

- Collector implementation: [PR #862](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/862), merged as e411e137d6ed695d1634a12f2188d5dc07da202c.
- App-side authorization: [football-prediction-app PR #623](https://github.com/OpenFooty-Data-Engine/football-prediction-app/pull/623), merged as 696236f618d4827959a58ffcdbc2f0a46b098d55. The app no longer requires the removed API Ninjas acknowledgement flags; credentials remain required and technical fixture gates remain in force.
- Three-date qualification run: [#46052427098](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46052427098), 27 November 2026.
- Retained artifact: #15224309620, api-ninjas-multidate-trial-46052427098, SHA-256 0f9d4e71291df3b7b82f0ff37e187ea55d6f66b4dc30a2ce945c0cf0d4ffe3f6.
- Artifact expiry: 27 December 2026.
- Row-level team queue: data/verification/api_ninjas_team_identity_queue_2026-11-27.json and docs/verification/API_NINJAS_TEAM_IDENTITY_QUEUE_2026-11-27.md.
- Fixture comparison: data/verification/api_ninjas_espn_reconciliation_2026-11-27.json.

## Three-date fixture collection

The trial queried 21 provider competition codes (including MLS) over 28–30 November 2026:

| Measure | Result |
|---|---:|
| Requests | 63 |
| Request errors | 0 |
| Rate limits | 0 |
| Fixture observations | 119 |
| Unique provider fixture IDs | 119 |
| Duplicate IDs across date queries | 0 |
| Distinct provider team IDs | 238 |
| Missing home/away team IDs | 0 |
| Missing or non-UTC kickoff timestamps | 0 |
| Queried-date/provider-date mismatches | 0 |
| Competitions with at least one observation across the window | 15 of 21 |

Daily observation counts were 67, 43 and 9. All 119 records carried provider status scheduled. That status is a single-snapshot observation, not proof that the fixture remained scheduled; lifecycle requires repeated observations of the same fixture at separate times.

The client retained raw request/response evidence, including response status, retrieval time, byte count and SHA-256. The request budget was 21 competitions × 3 dates = 63 requests.

## Cross-provider fixture comparison

The retained ESPN comparison covered five competitions and 72 ESPN observations:

- 43 exact ordered home/away pairing plus UTC-kickoff matches.
- Zero kickoff conflicts among those matched pairs; all 43 matched rows also had scheduled status in both feeds.
- 76 API Ninjas fixtures were not represented in this ESPN sample.
- 86 distinct API Ninjas team IDs were corroborated by exact names and one-to-one ESPN team IDs in the matched fixtures.
- 152 provider team IDs were not cross-checked by this ESPN sample.

This is limited provider-to-provider corroboration, not proof of complete fixture identity, upstream independence, or canonical identity. No canonical fixture/team mappings were created.

## Team identity candidate queue

The season-scoped exact-name comparison assessed 238 API Ninjas provider team IDs against the existing 2026–27 official-event alias register:

| Classification | Count |
|---|---:|
| Single official-name candidate — manual review only | 149 |
| No exact official-name candidate | 77 |
| Competition absent from the alias register | 12 |
| Provider ID/name conflicts | 0 |
| Ambiguous official-name candidates | 0 |

The 12 records outside the alias register are associated with MLS, which was included in this 21-code trial but is not part of the 20-competition project registry.

A single exact candidate is not a resolved identity. The 77 no-candidate cases are unverified against the bounded alias register, not proven mismatches. No fuzzy matching was used. Zero canonical team IDs and zero automatic promotions were made.

## Implementation and current operational state

PR #862 added the separate daily snapshot workflow for exactly the 20 registered project competitions, with a maximum of 20 requests per scheduled run. It excludes MLS, performs no retries, and retains the daily report/artifact for 90 days. This workflow is quarantine-only.

PR [#930](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/930) is merged as 5a26cd5b11003f2acafea19451b384fc72842c3c. It adds a hard technical gate: the scheduled/manual workflow makes no provider request unless the repository variable API_NINJAS_QUARANTINE_ENABLED is explicitly set to true. When unset or false, the run records SKIPPED_SOURCE_SWITCH_OFF, reports zero requests, and uploads the skip evidence. The project owner has stated that this repository variable has been added. The first actual scheduled workflow artifact must still verify that the switch is effective, the API credential works, and the resulting request/record counts and hashes are correct. Do not infer successful collection from the variable's reported presence.

The three-date technical trial is complete. The first naturally scheduled 20-competition daily snapshot remains a separate operational verification; it does not block offline identity reconciliation, retained-artifact comparison or other work that does not need a new provider call. Do not manufacture natural-collection evidence by manually dispatching the workflow. The existing identity-queue workflow now produces a downloadable artifact rather than pushing generated files from concurrent workflow runs; the earlier publication failures were branch-push races, not identity-queue calculation failures.

## Technical decision

**PROMISING, BUT NOT QUALIFIED FOR CANONICAL OR MODEL USE.**

Completed: bounded collection, raw evidence retention, fixture-ID/time/team-ID completeness checks, duplicate/date checks, limited ESPN comparison, and a conservative season-scoped identity candidate queue.

Still required:
1. Review the 149 manual-review identity candidates against the linked official event evidence; do not auto-promote.
2. Expand identity evidence for the 77 unverified teams and extend the alias register where official event context is available.
3. Collect repeated snapshots to verify postponement, cancellation, abandonment and kickoff-change behavior.
4. Validate the new 20-competition daily workflow on its first scheduled artifact and check its actual request count, records, hashes, missing competitions and errors.
5. Expand independent fixture comparison beyond the five-competition ESPN sample and assess upstream lineage separately.

No canonical ingestion, provider activation, source-priority change, training, prediction, ledger write or model-weight change follows from this checkpoint.
