# API Ninjas team identity queue — execution summary

**238 provider team IDs assessed from 119 fixture observations.** The identity queue calculation and Markdown rendering both completed successfully. Publication of the full row-level output is still pending.

## Evidence inputs

- API Ninjas workflow run [#21](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46052427098), artifact ID `15224309620`.
- Artifact SHA-256: `0f9d4e71291df3b7b82f0ff37e187ea55d6f66b4dc30a2ce945c0cf0d4ffe3f6`.
- Alias register: `data/identity/team_aliases_2026-27.json`, season `2026-27`, blob SHA `0dcc17f96240384e169794ca987d51191a188d78`.
- Matching is exact normalized name matching within mapped competition scope; no fuzzy matching.

## Results

| Classification | Provider team IDs |
|---|---:|
| Single official-name candidate — manual review | **149** |
| No exact official-name candidate | 77 |
| Competition not in alias register (MLS code unmapped) | 12 |
| Provider ID/name conflicts | 0 |
| Ambiguous official-name candidates | 0 |
| **Total** | **238** |

## Decision

- Canonical team IDs assigned: **0**
- Automatic identity promotions: **0**
- Canonical fixture mappings created: **0**
- Canonical ingestion: **not enabled**
- Prediction use: **not enabled**
- Source priority: **unchanged**

A single exact candidate is only a manual-review lead, not a resolved identity. Teams absent from the bounded alias register remain unverified, not mismatched.

## Publication status

The workflow successfully built the 238-team queue and rendered the Markdown report. Its commit step encountered concurrent pushes to the same branch and was rejected as non-fast-forward. A follow-up run is awaiting workflow approval. This committed record is deliberately summary-only; it does not pretend that the row-level JSON has been published.


## CI workflow split

PR qualification now validates the committed queue offline. Artifact download, regeneration and upload are isolated in the workflow_dispatch-only workflow. The separation follows the CI repair merged in [PR #856](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/856); no identity candidate or canonical mapping was changed.
