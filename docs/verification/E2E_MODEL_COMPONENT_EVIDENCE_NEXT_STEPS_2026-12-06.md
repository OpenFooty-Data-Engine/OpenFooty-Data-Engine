# E2E Model Component Evidence Audit and Next Steps

**Audit date:** 2026-12-06  
**Decision:** BLOCKED — the active App picker is read-only; the Engine feature-record/evidence producer deliberately does not calculate approved model scores.

## Verified active application path

- app.py enables OpenFooty main-picker mode, calls render_openfooty_picker(st), and then calls st.stop(). The legacy provider-specific prediction path below that stop is unreachable in the active configuration.
- openfooty_picker_ui.py requests the OpenFooty v2 fixture catalogue and correlated fixture data, validates the App identity bridge, displays descriptive feature evidence and invokes assess_openfooty_prediction_action().
- The picker explicitly says it does not populate model inputs, create a prediction or write the ledger.
- data/openfooty_app_team_identity_bridge.v1.json currently has an empty mappings array. Thus no Engine canonical team UUID is mapped to an App football_teams.team_id by the active bridge.

## Engine feature evidence versus approved scores

- src/openfooty/model_feature_record.py assembles temporal, goals, home/away, strength-of-schedule, tactical and availability feature evidence. It is a feature-record builder, not a scoring engine. It enforces identity/chronology/provenance and reports completeness.
- src/openfooty/model_component_evidence_v1.py maps that feature record into exactly ten fixed component entries. It intentionally sets every score to null and scoring_enabled=false. It adds weighted_scoring_not_implemented, prediction_and_training_use_disabled and feature_completeness_does_not_equal_production_approval blockers. Complete observations are not automatically approved scores.
- The ten fixed weights are explicitly implemented in the producer and contract: recent_form 20%, goals_scored 10%, goals_conceded 10%, home_away 10%, strength_of_schedule 15%, player_availability 5%, playing_style 6%, defensive_structure 7%, attacking_approach 7%, tactical_compatibility 10%. Total 100%; no weight changes are proposed.
- contracts/model-component-evidence.v1.schema.json permits scoring_enabled=true only when the top-level blockers are empty and every component is approved with a non-null score, score unit, algorithm version and at least one evidence reference. Unapproved components must have null scores.

## App client and gate behavior

- openfooty_client.py reads model_component_evidence_v1.json from the returned artifact, validates it with validate_openfooty_model_component_evidence(), and returns it as data_result['model_component_evidence'].
- openfooty_picker_ui.py displays that evidence read-only; a missing artifact is shown as unknown, not zero.
- openfooty_prediction_gate.py v2 path validates the response/request ID and selected canonical fixture ID, carries fixture-readiness and model-readiness blockers, checks prediction_action_ready, and unconditionally adds openfooty_v2_model_component_scores_not_supplied. It does not currently consume the separate model_component_evidence object to enable a prediction. The Engine v2 producer initializes model readiness blocked, approved_evidence_ref null and prediction_action_ready false unless an approved evidence path is supplied.
- The gate returns model_invoked=false and ledger_write_performed=false. No prediction or persistence path is reached.

## Component-level scoring gap

| Component | Feature evidence available | Approved score algorithm/status |
|---|---|---|
| Recent form (20%) | Temporal match history and 10-match 60/40 policy | Weighted scoring not implemented/approved |
| Goals scored (10%) | Goals-for observations from verified results | Scoring not implemented/approved |
| Goals conceded (10%) | Goals-against observations from verified results | Scoring not implemented/approved |
| Home/away (10%) | Venue-specific history and home/away evidence builders | Scoring not implemented/approved |
| Strength of schedule (15%) | Opponent ratings and as-of historical-kickoff evidence builders | Scoring/feature approval not complete |
| Player availability (5%) | Layer 8 observations | Player-to-team impact score not validated |
| Playing style (6%) | Tactical metric groups | Score not approved |
| Defensive structure (7%) | Tactical metric groups | Score not approved |
| Attacking approach (7%) | Tactical metric groups | Score not approved |
| Tactical compatibility (10%) | Compatibility validation artifact | NOT_VALIDATED_FOR_PRODUCTION_NO_SCORE_GENERATED |

## Dependency sequence

1. Establish one-source fixture existence, then separately complete approved canonical identity, schedule and freshness evidence. Do not require a second provider merely to establish existence.
2. Prepare and owner-review the Engine-to-App team identity bridge for the selected competition/season; current mappings array is empty. Do not auto-approve names or IDs.
3. Verify the current and immediately preceding season data supplies ten unique, completed, strictly pre-kickoff matches per team, with latest five weighted 60% and previous five 40%. Preserve shortfalls; no older-season expansion or imputation.
4. Complete source/feature validation for all ten component entries, including validated player impact and tactical semantic/upstream lineage.
5. Audit existing App scoring functions for possible reuse, validate algorithm definitions and tests, then implement Engine-side scoring only after explicit review. Preserve the fixed 100% weights.
6. Emit a fixture-bound model-component evidence artifact with approved scores, score units, algorithm versions, evidence references and no blockers.
7. Update the App gate to consume only that validated artifact and the v2 prediction-action approval; add negative tests for wrong fixture/team/season, missing/stale evidence, unapproved component, wrong weight and missing evidence refs.
8. Implement the gated model invocation and durable prediction ledger with distinct canonical fixture ID, source namespace/native fixture ID, competition/season and team identity fields. No execution until the prior gates pass.
9. Add provider-native final-result verification and learning eligibility only after a stored prediction exists; do not treat unverified results as training data.

## Current milestone

Fixture selection evidence exists in retained sources, but there is no approved team identity bridge, no approved component score vector, and no active prediction/ledger handoff. Overall E2E remains NO PASS. No data, identity approvals, predictions, ledger records, training runs, model weights or TVD were changed.
