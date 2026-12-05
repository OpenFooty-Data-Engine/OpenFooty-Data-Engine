# Engine Model Component Evidence Gap Audit

**Audit date:** 2026-12-05  
**Scope:** Source-level trace of the seven model score fields consumed by the app's OpenFooty path.  
**Decision:** BLOCKED — the app defines the seven fields, but the Engine v2 producer does not compute or emit approved scores for them.

## Executive finding

The earlier claim that the seven fields are not defined anywhere was incorrect. They are explicitly defined in the app's model-profile adapters. The real gap is cross-repository: the app expects approved component scores, while the Engine v2 response carries fixture identity/readiness and supporting history evidence but does not emit those scores. The app deliberately maps the seven fields to null and its prediction gate blocks the selected-fixture action.

The Engine's v2 fixture response contract and the app's seven-field model-profile contract are different contracts. Do not describe the seven fields as missing from the app, and do not treat fixture data availability or home/away descriptive evidence as approved model scores.

## Seven-field status

| Field | Defined in app | Engine score computed | Engine score emitted | Approved score evidence | Current evidence |
|---|---|---|---|---|---|
| `home_rating` | Yes | No | No | No | The Engine can carry home/away performance evidence, but no approved home rating is produced |
| `away_rating` | Yes | No | No | No | The Engine can carry home/away performance evidence, but no approved away rating is produced |
| `player_availability` | Yes | No | No | No | Layer 8 is observations-only; player-to-team impact is not validated |
| `playing_style` | Yes | No | No | No | Tactical raw/feature observations exist, but the feature family is not approved for model use |
| `defensive_structure` | Yes | No | No | No | Tactical raw/feature observations exist, but the feature family is not approved for model use |
| `attacking_approach` | Yes | No | No | No | Tactical raw/feature observations exist, but the feature family is not approved for model use |
| `tactical_compatibility` | Yes | No | No | No | Validation decision is `NOT_VALIDATED_FOR_PRODUCTION_NO_SCORE_GENERATED` |

“Defined in app” means the model-profile field names exist. It does not mean the Engine v2 response schema defines them or that values are available.

## App consumer evidence

- `openfooty_feature_adapter.py`, `MODEL_SCORE_FIELDS` (lines 17–25), defines the seven field names. Its `_model_profile` function (lines 72–75) sets each field to `None`; the adjacent comment says v1 supplies evidence, not approved model component scores.
- `openfooty_v2_compatibility.py`, `MODEL_SCORE_FIELDS` (lines 14–17), repeats the same seven fields. Its `_profile` function (lines 59–60) also sets every field to `None`, and the returned object exposes `model_score_fields_unavailable_from_v2` (line 126).
- `openfooty_prediction_gate.py` checks `prediction_action_ready` (line 69). Its v2 path explicitly adds `openfooty_v2_model_component_scores_not_supplied` (lines 74–77) and states that scores must be separately supplied and reviewed, not derived in the bridge.
- `tests/test_openfooty_feature_adapter.py`, `test_unknown_availability_and_missing_scores_remain_missing`, verifies that missing score fields remain null.
- `tests/test_openfooty_prediction_gate.py`, `test_matching_fixture_still_blocks_until_approved_scores_exist`, verifies that a matching fixture remains blocked without approved scores.

## Engine producer and contract evidence

- `src/openfooty/prediction_response_v2.py`, `_base_response` (lines 160–167), initializes `model_readiness.status` to `blocked`, `approved_evidence_ref` to null, `prediction_action_ready` to false, team profiles to null, and home/away evidence to null. Later producer code may populate team profiles and home/away descriptive evidence when identity and history prerequisites pass. A source-level search of the producer finds none of the seven score field names; it does not emit the seven-field score vector.
- `src/openfooty/prediction_contract_v2.py` validates fixture readiness, model readiness, response status, team profiles and optional home/away evidence. It contains none of the seven score field names.
- `docs/verification/PREDICTION_DATA_RESPONSE_CONTRACT_V2_2026-11-29.md` defines the versioned fixture/data response, identity separation and separate fixture/model readiness. It does not define the app's seven-field score vector.
- `docs/verification/PREDICTION_RESPONSE_V2_PRODUCER_A3_5A_2026-11-29.md` states that each producer response keeps `prediction_action_ready=false` and model readiness blocked because approved model-component evidence is not provided. It also states that home/away evidence is evidence only and does not calculate a home/away model score.
- `src/openfooty/model_feature_record.py` explicitly describes its output as pre-match features “without scoring or predicting”. The builder records incomplete components, adds `WEIGHTED_SCORING_NOT_IMPLEMENTED` and `PREDICTION_AND_TRAINING_USE_DISABLED` blockers, and returns `prediction_ready=false`, `prediction_score=null`, `weights_applied=false`, and `training_use=false`.

## Supporting inputs are not approved scores

- The Engine has temporal, strength-of-schedule, tactical and availability evidence builders. Their existence does not mean the seven app scores have been computed, validated, or emitted.
- `src/openfooty/layer8_prematch_availability.py` retains availability observations but marks `player_impact_score_validated=false` and feature activation false. The current Layer 8 report remains observations-only/partial; unknown availability is not a fit declaration.
- `data/verification/tactical_compatibility_validation_2026-11-27.json` records `NOT_VALIDATED_FOR_PRODUCTION_NO_SCORE_GENERATED`, `compatibility_score_generated=false`, and `tactical_compatibility_component_activated=false`. The retained validation is one competition/source, has unresolved upstream lineage, and its paired confidence interval includes zero.
- Layer 7 semantic equivalence and upstream independence remain unresolved; no metric family is approved for model use. Tactical raw observations cannot be promoted into model scores without those gates.
- The current Engine model-readiness snapshot remains `NOT_PREDICTION_READY`; scoring, training and prediction remain disabled. The existing weights and 10-match 60/40 policy are not to be changed.

## Minimum safe dependencies to close the gap

1. Keep the seven field names as the app consumer contract; define a separate, explicit, versioned Engine model-component evidence schema rather than conflating it with the fixture response schema.
2. For every emitted score, require the exact canonical fixture/team/season identity, algorithm/version, score unit/range, source/evidence references, retrieval and as-of timestamps, and a readiness/approval decision.
3. Complete the underlying feature gates first: ten eligible pre-kickoff histories, valid goals/venue/opponent strength, comparable statistics, validated player-to-team impact, and prospective multi-competition tactical-compatibility evidence.
4. Implement Engine-side component scoring only after its inputs are complete and approved. Preserve the existing weights, tactical split, 10-match window and 60/40 recency weighting. Do not impute, renormalize missing components, or activate training/prediction on partial data.
5. Add positive and negative contract tests across Engine producer/schema and app adapter/gate. Positive tests must use a genuinely evidence-complete fixture; negative tests must prove missing, stale, conflicting or unapproved score evidence remains blocked.

## Conclusion

The seven score fields are defined by the app, but no approved seven-field score vector is currently computed or emitted by the Engine. The immediate blocker is missing Engine-side approved model-component evidence and the corresponding versioned cross-repository contract, compounded by unresolved identity, history, Layer 6/7/8 and tactical-readiness gates. The correct state remains BLOCKED. No data, identity approvals, model weights, TVD, predictions, ledger records or training runs were changed by this audit.
