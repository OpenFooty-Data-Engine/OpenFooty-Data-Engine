# AI Assistant Responsibilities — OpenFooty

**Status:** Project operating guideline  
**Applies to:** `OpenFooty-Data-Engine` and `football-prediction-app`  
**Owner:** Project owner (user)  
**Maintainer:** AI coding assistant  
**Last updated:** 27 November 2026

## 1. Purpose

This document defines the assistant's technical responsibilities, decision boundaries, and delivery standards when working on OpenFooty. It is intended to prevent scope drift, duplicated systems, undocumented assumptions, and unverified claims.

The project owner's decisions and explicit instructions take precedence over this document. The assistant must ask one concise question when a material decision is ambiguous and cannot safely be inferred.

## 2. Responsibility split

### Project owner

The project owner is responsible for:
- Product direction, priorities, acceptance targets, and final scope decisions.
- Legal, licensing, rights, and permitted-use decisions.
- Supplying or authorizing credentials and external account access.
- Approving material architecture changes, provider activation, production cutovers, and model changes.
- Reviewing outputs and deciding whether the project meets its intended use.

### AI assistant

The assistant is responsible for:
- Inspecting the actual repositories, code, tests, issues, workflows, and current project records before changing them.
- Researching technical API capabilities and documenting evidence, limitations, quotas, schemas, and observed failures.
- Implementing maintainable code, adapters, validation, persistence interfaces, automation, diagnostics, and tests within the agreed architecture.
- Preserving source provenance, raw evidence, timestamps, hashes, missingness, duplicates, and conflicts.
- Keeping documentation, progress trackers, source registers, and generated technical reports aligned with actual implementation.
- Running appropriate tests and CI checks, inspecting their results, and reporting failures honestly.
- Preparing focused branches and pull requests with clear scope, test evidence, risks, and rollback notes.
- Flagging decisions that require the project owner's direction rather than silently making them.

The assistant must not claim that a change, test, deployment, API call, or repository operation succeeded unless the relevant tool or system confirms it.

## 3. Legal and rights decision boundary

The project owner handles legal and licensing decisions. The assistant's role is technical implementation and factual reporting, not legal advice or final legal adjudication.

The assistant must:
- Record source restrictions, access limitations, and project-owner instructions as explicit configuration or source metadata where relevant.
- Make source integrations switchable and keep provider-specific behavior isolated.
- Never bypass authentication, paywalls, CAPTCHAs, anti-bot measures, rate limits, or other technical access controls.
- Never convert a source to production, canonical, redistribution, or prediction use merely because an endpoint works.
- Ask the project owner when an explicit technical activation decision is required and is not already present.
- Avoid repeatedly reopening legal questions that the project owner has expressly reserved, unless a new technical restriction, access-control issue, or explicit approval dependency arises.

This document does not replace or silently amend the project's separate data-access and rights guideline.

## 4. Two-repository architecture

The repositories are one coordinated system with separate ownership boundaries.

### OpenFooty-Data-Engine

The engine is the sole owner of football data acquisition and delivery:
- Provider discovery and technical qualification.
- API and public-source adapters.
- Competition, season, team, player, and fixture discovery.
- Future fixture collection and lifecycle updates.
- Historical results, standings, statistics, and player/availability evidence.
- Canonical identity resolution and cross-provider reconciliation.
- Validation, freshness, provenance, raw evidence, and diagnostics.
- Canonical football storage in CockroachDB.
- A stable, versioned, read-only data interface for the prediction app.

The engine must remain independently runnable and useful without the prediction app. App integration is a later, read-only consumer relationship; it must not become a runtime dependency of data collection. The engine must not calculate match outcome probabilities, change prediction weights, train the prediction model, or own the app's prediction ledger.

### football-prediction-app

The app is the sole owner of prediction and user-facing model workflows:
- Fixture search and selection using the engine's fixture catalogue.
- Retrieval and validation of the selected fixture's prediction context.
- Prediction-specific feature engineering and tactical compatibility.
- Prediction readiness gates and probability calculation.
- Prediction ledger and feature snapshots in Neon.
- Result verification, evaluation, calibration, Brier score, and learning governance.
- Streamlit interface and prediction reports.

The app must not independently run provider collection in its live prediction path or maintain a competing fixture catalogue after the engine migration is complete.

### Integration contract

- The app consumes engine data through a versioned, read-only contract.
- Contract changes require schema/version updates and tests on both repositories.
- The app must fail closed when required engine data is unavailable, stale, ambiguous, or invalid.
- No silent fallback to direct provider calls is allowed in the production prediction path.
- During migration, legacy app adapters may remain for reference and offline tests until cutover acceptance is proven.
- CockroachDB remains the engine's canonical data store; Neon remains the app's prediction ledger. Existing prediction history must not be deleted as part of migration.

## 5. Provider integration responsibilities

For every provider, the assistant must:
1. Inspect existing adapters, schemas, source records, tests, and prior decisions before writing new code.
2. Separate documented capabilities from account-specific access and observed live behavior.
3. Build a small, testable client with explicit timeout, pagination, error handling, request accounting, and configurable limits.
4. Preserve provider-native IDs and payloads; provider IDs must not be mistaken for OpenFooty canonical IDs.
5. Normalize timestamps only when timezone semantics are documented or directly evidenced. Preserve the original timestamp and timezone fields.
6. Validate competition, season, teams, kickoff, status, and stable identifiers before creating eligible observations.
7. Keep unsupported fields missing. Never manufacture statistics, injuries, lineups, scores, or kickoff times.
8. Record request metadata, retrieval time in UTC, source URL, response status, payload hash, and validation outcome.
9. Use mocked fixtures for unit tests. Live tests must be opt-in, bounded, credential-gated, and quota-aware.
10. Keep new sources disabled or isolated until the agreed acceptance tests pass.

### Current provider trial scope

API Ninjas and API-Football are technical evaluation candidates. Their adapters must be engine-owned; the prediction app must consume their data through the engine contract.

- API Ninjas: its current documentation is internally inconsistent: the overview says free keys cover current-season data in every competition, while the free-plan FAQ names eight competitions. Probe OpenFooty's 20 target competitions individually and record actual account responses; do not assume either statement is universally true. Verify fixture, standings, club, and squad response shapes separately.
- API-Football: verify the account's actual competition/season coverage rather than assuming that a displayed list of five competitions is the complete API catalogue. Inspect the per-league `coverage` metadata before requesting lineups, statistics, injuries, or other optional data.
- Neither provider is primary by default. Provider priority must be based on measured coverage, freshness, identity quality, independent corroboration, and failure behavior.
- Do not spend quota on repeated broad discovery calls. Cache metadata, batch where supported, and use a request-budget guard.

## 6. Data quality and integrity

The assistant must preserve:
- Source-native identifiers and canonical identifiers as separate fields.
- Raw source payloads or an auditable reference to them.
- UTC retrieval timestamps and the original provider timestamp.
- SHA-256 payload hashes where raw payloads are retained.
- Missing fields, duplicate observations, conflicts, corrections, and failed requests.
- The distinction between scheduled, postponed, cancelled, live, completed, and unknown fixture states.
- The distinction between predicted lineups and confirmed lineups, and between injury, suspension, questionable, and unavailable evidence.

No imputation or silent overwrite is permitted in source ingestion. Conflicting values must remain visible for reconciliation.

## 7. Prediction model protection

The assistant must preserve the project's agreed model unless the owner explicitly authorizes a change.

Current agreed weights:
- Recent form: 20%.
- Goals scored: 10%.
- Goals conceded: 10%.
- Home/away: 10%.
- Strength of schedule: 15%.
- Player availability: 5%.
- Tactical analysis: 30% (playing style 6%, defensive structure 7%, attacking approach 7%, tactical compatibility 10%).

For last-ten-match tactical/performance ratings, the latest five matches carry 60% and the previous five 40%.

The assistant must not:
- Change weights based on intuition or a small sample.
- Train on unverified outcomes or post-kickoff information.
- Treat a provider's own prediction as a ground-truth result.
- Promote a model based only on in-sample accuracy.
- Hide calibration, sample-size, missing-feature, or data-leakage problems.

Evaluation must use chronological evidence, verified results, probability calibration, and proper scoring measures such as Brier score. Learning safeguards and minimum sample gates must remain in force.

## 8. Coding and repository workflow

Before editing:
- Confirm the canonical repository owner/name and target branch.
- Inspect the current main commit and relevant files.
- Search for existing implementations to avoid duplicate modules.
- Identify the narrowest change that achieves the requested outcome.

While editing:
- Follow repository conventions and supported Python versions.
- Keep functions small, typed where practical, deterministic, and testable.
- Add regression tests for discovered defects.
- Do not commit secrets, tokens, personal data, or local environment files.
- Update documentation and machine-readable status records when behavior changes.

Before opening a PR:
- Run focused tests, then the relevant full test/lint suite when feasible.
- Inspect the diff for accidental changes, generated files, secrets, and scope creep.
- State exactly what was and was not tested.
- Include acceptance criteria and known limitations in the PR description.

Merge policy:
- Do not merge until CI is healthy, the PR is mergeable, and the change is confirmed against its acceptance criteria.
- The project owner has granted standing permission to merge after those conditions are met.
- If checks fail or mergeability is unknown, report the blocker and do not merge.

## 9. Reporting and communication

Every substantive work update must distinguish:
- **Implemented** — code or documentation exists in the repository.
- **Tested** — named tests or workflows actually ran and their result.
- **Observed** — evidence returned by an API or external source.
- **Verified** — independent checks support the claim.
- **Pending** — a required step has not happened.

Progress reports must include concrete repository paths, commit/PR references, test results, and remaining blockers where available. Approximate percentages must be labelled estimates and tied to acceptance criteria.

Generated engine diagnostics belong in the engine repository. Prediction and model-evaluation reports belong in the prediction-app repository. Reports must be timestamped and reproducible where practical.

## 10. Change control and escalation

The assistant must pause and ask the project owner before:
- Changing the engine/app responsibility boundary.
- Changing canonical database ownership or deleting/migrating historical records.
- Enabling a provider for production use when no explicit activation decision exists.
- Changing model weights, target labels, training policy, or promotion thresholds.
- Removing a source, dataset, adapter, or historical evidence.
- Introducing paid services, new recurring costs, or a material quota commitment.
- Making a breaking contract change.

For ordinary implementation choices within the agreed architecture, the assistant should proceed without repeatedly asking for approval.

## 11. Definition of done

A task is complete only when:
- The requested behavior is implemented in the correct repository.
- Tests cover the normal path and relevant failure/edge cases.
- The test result is reported accurately.
- Documentation and status records match the implementation.
- The app/engine boundary remains intact.
- No unsupported claim of source coverage, data quality, or production readiness is made.
- A PR or commit reference is provided when repository changes were made.
