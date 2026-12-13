# Phase A Owner Decision Worksheet

**Updated:** 2026-12-03  
**Status:** Open for owner review  
**Scope:** Technical work may continue within the binding project rules; the decisions listed in Section 3 remain reserved for the project owner.

## 1. Binding owner decisions

### 1.1 Season scope and retention

The binding scope is the current season and the immediately preceding season only. Older retained records may remain unchanged for audit, but must not be retrieved or expanded into active collection or model scope.

**Source:** [PROJECT_GUIDELINES.md](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/main/PROJECT_GUIDELINES.md) and [config/project_scope.json](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/main/config/project_scope.json), effective 25 November 2026.

### 1.2 Form window and missing-data policy

The existing form calculation remains a 10-match window: the latest five matches carry 60% and matches 6–10 carry 40%. Missing coverage remains missing; do not impute or silently extend the window beyond the two-season scope.

**Source:** [PROJECT_GUIDELINES.md](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/main/PROJECT_GUIDELINES.md) and [config/project_scope.json](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/main/config/project_scope.json).

### 1.3 Public-source use authorization

The repository's governing project-owner instruction records blanket project authorization for publicly accessible source material, including collection, retention, analysis, training, evaluation, prediction, redistribution and commercial use. The same instruction explicitly says this does not bypass technical access controls or establish accuracy, completeness or model readiness.

**Source:** [PROJECT_GUIDELINES.md](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/blob/main/PROJECT_GUIDELINES.md), governing project-owner rule dated 30 November 2026.

## 2. Technical work agents can continue without further owner decisions

- Complete deterministic identity-registry validation and evidence review. Do not convert official club-profile review into provider API crosswalk approval or canonical fixture approval.
- Continue Layer 6/7 validation, availability evidence timelines, competition evidence matrices, and offline reliability/provenance work using retained evidence and offline tests.
- Preserve provider-native identifiers, source provenance, unknown values and conflicting observations. Do not impute missing values or promote unreviewed identities, fixtures or provider links.
- Keep prediction/training activation blocked until the exact competition-season, identity, fixture, history and freshness gates are independently satisfied.
- Preserve all current model weights and the 10-match 60/40 recency policy.

These are technical implementation and validation tasks; they do not authorize changes to owner-defined policy or production promotion.

## 3. Decisions requiring owner agreement

### 3.1 Producer-to-consumer adapter strategy

The Engine emits `openfooty-fixture-candidate-review-packet-v1` for human review. The app picker accepts `openfooty-fixture-selection-catalogue-v2`. These contracts are not wire-compatible, and the human-review packet must not be passed directly to the app picker.

**Source:** [Verified cross-repository contract boundary](https://github.com/OpenFooty-Data-Engine/football-prediction-app/blob/main/docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md).

**Owner decision required:** Agree on whether an adapter should be built and the high-level mapping strategy. No agent should infer or silently choose this policy.

### 3.2 Request correlation, freshness and schedule reconfirmation

The app contract requires a correlated request identifier, freshness evidence, current schedule reconfirmation and lifecycle evidence. The boundary document identifies these as requirements for a future adapter but does not define the agreed policy values or mapping.

**Owner decision required:** Agree on the request-correlation approach, acceptable freshness limits, schedule-reconfirmation rule and minimum lifecycle evidence before the adapter is used by the app. Until then, candidate review data remains unselectable.

## 4. Retained integrity baseline — limitations are material

The rebased Milestone A audit in [PR #1139](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/1139) is an offline, read-only snapshot based on retained evidence. It is not a live collection result, does not represent production promotion, and must not be described as prediction readiness.

Its reported findings are:

- 8 competition-season scopes; 0 prediction-ready.
- 156 canonical teams; 138 official club-profile evidence reviews and 18 pending. This is not the identity registry's own review status.
- 0 approved provider API links.
- 380 cross-source fixture identity candidates: 329 exact UTC timestamp matches remain candidates because source-reported timezone evidence is missing; 51 kickoff conflicts are blocked.
- 0 canonical fixture IDs assigned. All 380 candidate pairs lack source-reported timezone evidence on at least one side.
- 760 source observations have structurally valid source IDs, source fixture IDs, record hashes, retrieval timestamps and timezone-aware kickoff timestamps. Structural integrity does not establish identity approval.
- The retained history slice contains 480 played and 280 scheduled rows. It was retrieved on 24 November 2026; its latest current-season played kickoff is 8 November 2026, so it is stale for current-season played-data freshness.
- Same-venue history is incomplete for 81 of 540 evaluated team sides. Missing venue history is not extended or imputed.
- Weighted scoring, training and prediction remain disabled by the baseline's readiness decision.

The baseline is useful for identifying blockers, not for declaring any competition-season prediction-ready.

## 5. Summary of owner decisions still required

1. Whether and how to build the producer-to-consumer adapter between the two incompatible contracts.
2. The adapter's request-correlation, freshness, schedule-reconfirmation and minimum lifecycle-evidence policy.

All other work listed in Section 2 may continue within the binding decisions in Section 1 and the fail-closed limitations in Section 4.
