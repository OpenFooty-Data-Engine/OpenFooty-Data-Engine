# Layer 9 integrated probe-aware audit — 21 November 2026

## Result

GitHub Actions run [#44911286440](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44911286440) completed successfully after being triggered by the owner-only `/run-layer9-audit` issue-comment command on Issue #372.

- Workflow: `.github/workflows/replicated-layer9-event-context-audit.yml`
- Commit: `838ea23d356e42af53c5c5d87bf530de028378f0`
- Event: `issue_comment`
- Run attempt: 1
- Job: `audit` — success
- All 20 workflow steps completed, including both private artifact downloads and probe-state lineage validation.
- Private artifact: [sportsapipro-replicated-event-context-audit-44911286440](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44911286440/artifacts/14709693240)
- Artifact ID: `14709693240`
- Artifact ZIP SHA-256 (GitHub): `7ba0e7daf06e1ecdd81e9bf68ad1b86ad759b1751a9f8ce59a7c479e0e66f300`
- Artifact expires: 21 December 2026.

## Verified probe lineage

The workflow downloaded the detail-probe artifact from run `44903035487` and the exact sample artifact referenced by its `probe_state.json`, run `44894720364`. The validator emitted `probe_state_validated.json` with `lineage_verified=true`.

- Qualification/source run: `44799888244`
- Probe run: `44903035487`
- Exact probe sample run: `44894720364`
- Probe attempted event IDs: 40
- Failed event IDs: 0
- Sample/frame SHA-256: `d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec`
- Validated probe-state SHA-256: `d6a9fec71179b888dcfcb8be6a7090a3ff53b5e149b8208d39d953702809794d`

## Updated audit results

| Measure | Result |
|---|---:|
| Eligible frozen frame | 6,149 |
| Replicated sample | 1,001 |
| Strata | 548 |
| Evidence observations | 309 |
| Same-event | 85 |
| Explicitly rescheduled same-event | 7 |
| Different-event | 18 |
| Insufficient context | 24 |
| Not assessed | 175 |
| Identity-eligible event-context observations | 92 |
| Public evidence cases in sample | 42 |
| Public evidence cases outside sample | 28 |
| Fixtures with all six fields checked | 42 |
| Fixtures with no fields checked | 959 |
| Checked field outcomes | 252 |
| Not-checked field outcomes | 5,754 |
| Identity register entries | 148 |
| Unresolved queue items | 5,359 |
| Source families observed | 50 |
| Verified independent source families | **0** |

The 36 in-sample competition-season metadata observations are now explicitly represented as `source_metadata_observed_unmapped`; `missing_season_metadata` is 694. Four probe season observations fall outside the sampled frame and remain recorded as unmatched probe metadata.

Queue statuses:
- `unverified`: 4,571
- `missing_season_metadata`: 694
- `source_metadata_observed_unmapped`: 36
- `held_uncertain`: 45
- `held_conflict`: 12
- `missing_source_identifier`: 1

The total unresolved queue remains 5,359. Probe metadata from the same provider does not establish canonical cross-source season identity or independent corroboration.

## Field-verification and statistical limits

Only 42 of 1,001 sampled fixtures have all six fields checked. The remaining 959 have no checked fields. All six field-category population estimates and confidence intervals remain `NOT_ESTIMABLE_INCOMPLETE_VERIFICATION`. Descriptive mismatch rates among adjudicated cases are not population estimates. Missing values are not dropped or imputed. `prediction_ready=false`.

## Authorization boundary

The uploaded `execution_boundary.txt` confirms:

- `provider_requests_attempted=0`
- `canonical_ingestion=false`
- `model_use_authorized=false`

This is a successful integrated offline audit, not source-independence qualification and not production authorization.

## Next priorities

1. **Publisher and upstream identity:** resolve the legal publisher/operator and canonical source-family identity for each of the 50 candidates. Obtain SportsAPI Pro's written V2 upstream disclosure or retain `unknown`; do not infer independence from domains, API versions, response fields, or odds-provider names.
2. **Canonical season/entity resolution:** work through 694 missing-season metadata and 4,571 unverified queue entries using documented authoritative mappings; retain the 36 observed-but-unmapped cases until canonical mapping evidence exists.
3. **Event-context assessment:** investigate the 175 `not_assessed` and 24 `insufficient_context` observations, prioritizing first-party schedules with explicit competition, home/away order, date and timezone.
4. **Field verification expansion:** extend complete six-field checks beyond 42 fixtures. Do not publish population estimates until the relevant sample field is fully adjudicated or a separately validated nonresponse method is approved.
5. Repeat the offline audit after accepted evidence/code changes. Keep provider calls, ingestion, prediction use and model training disabled pending separate qualification and authorization.
