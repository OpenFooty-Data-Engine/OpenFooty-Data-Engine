# API Ninjas / ESPN fixture reconciliation — 27 November 2026

**Result: 43 exact fixture-level correspondences; canonical identity remains unresolved.**

## Inputs

- API Ninjas workflow run [#21](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46052427098), artifact `15224309620`, SHA-256 `0f9d4e71291df3b7b82f0ff37e187ea55d6f66b4dc30a2ce945c0cf0d4ffe3f6`.
- ESPN natural collection run [#45704665610](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45704665610), artifact `15064821538`, ZIP SHA-256 `69ec322b1e59ec574d3d0428fc94433c74d2b76fddd0364d65869c408d0f4d1c`.

## Method

- Recovered the full 119-row API Ninjas JSON artifact and the 72-row ESPN natural-run artifact.
- Compared only explicitly aligned competition pairs: EPL/eng.1, Bundesliga/ger.1, Ligue 1/fra.1, Serie B/ita.2, and Primeira Liga/por.1.
- Compared normalized ordered home/away names and exact timezone-aware UTC kickoff instants.
- Did not use fuzzy matching, reversed pairings, or date-only matching.
- Preserved provider-native IDs as provider IDs; no OpenFooty canonical IDs were inferred.

## Results

| Measure | Result |
|---|---:|
| API Ninjas fixture observations | 119 |
| Unique API Ninjas fixture IDs | 119 |
| Distinct API Ninjas team IDs | 238 |
| API Ninjas team IDs with conflicting names in this sample | 0 |
| ESPN fixture observations | 72 |
| Competitions compared | 5 |
| Exact ordered pairing + exact UTC kickoff | **43** |
| Kickoff conflicts among exact pairings | **0** |
| API Ninjas fixtures not represented in this ESPN sample | 76 |
| API Ninjas team IDs corroborated by exact names within matched fixtures | 86 |
| API Ninjas team IDs not cross-checked by this ESPN sample | 152 |

### Exact correspondences by competition

| API Ninjas competition | Exact fixture matches |
|---|---:|
| EPL | 9 |
| Bundesliga | 8 |
| Ligue 1 | 8 |
| Serie B | 10 |
| Primeira Liga | 8 |
| **Total** | **43** |

All 43 exact ordered pairings had identical UTC kickoff instants in the two artifacts.

## Interpretation

This is meaningful fixture-level corroboration for the 43 matched rows. It also supports the observed API Ninjas team names in those matched rows. It does **not** create canonical team mappings: ESPN event/team IDs are provider-native identifiers, not OpenFooty canonical IDs. The remaining 76 fixtures are simply absent from the bounded ESPN artifact; absence is not evidence of a mismatch.

The 152 team IDs not covered by this comparison still need evidence from other retained sources or a separately qualified roster cross-check. Competition mappings for the other API Ninjas codes are also not covered here.

## Next technical steps

1. Cross-check the remaining 152 team IDs against retained source rosters and exact country/competition context.
2. Expand comparison to other independently retained fixture artifacts where competition scope overlaps.
3. Investigate provider ID/name stability through repeated snapshots.
4. Measure observed fixture coverage across all 20 registered competitions. There is no minimum daily fixture count; zero-fixture periods are reported transparently.
5. Keep unresolved identities and fixtures held. No fuzzy auto-approval, canonical ingestion, source-priority change, or prediction activation is made by this report.

## Decision

API Ninjas remains a **promising, unqualified future-fixture candidate**. This report changes no canonical data, model weights, prediction behaviour, or production source priority.


## CI revalidation

The pull-request workflow for API provider qualification was separated from the manual API Ninjas probe in [PR #856](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/856), now merged. The live API call and artifact upload remain manual; pull-request qualification is offline. No reconciliation result or source ranking was changed by this CI repair.
