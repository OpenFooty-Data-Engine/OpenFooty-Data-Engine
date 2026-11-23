# Model Data Readiness Gate

**Purpose:** operational quality gate for private model training, evaluation and prediction under the project-owner public-accessibility policy.

Public accessibility grants project permission to use the data for private model training and prediction. This checklist determines whether the data is technically reliable enough to use. It is not a separate rights-approval gate.

## Required checks before a dataset enters a model run

1. **Identity and provenance** — identify source, competition, season, retrieval time and source-native fixture/team IDs where available. Preserve source URL, payload hash, adapter version and raw observation. Keep unknown upstream lineage explicitly unknown; do not call an aggregator independent corroboration.
2. **Structural integrity** — validate schema, required fields, types, team identity and competition/season mapping. Detect duplicate provider IDs and natural keys. Preserve conflicts; never silently choose one conflicting observation.
3. **Time and lifecycle** — store kickoff instants in UTC with original source timezone/offset. Do not infer a kickoff timezone from a display label. Keep scheduled/live/postponed/cancelled/abandoned/finished/unknown values source-native. Missing fixture rows or a false finished flag do not prove a fixture is scheduled or cancelled.
4. **Freshness and coverage** — measure retrieval freshness and latest completed-result age. Measure competition and season coverage against a bounded expected population. Mark incomplete or stale windows; a successful HTTP response does not prove complete coverage.
5. **Model leakage prevention** — every feature for a fixture must use only information available before its prediction cutoff. Historical rolling form, standings, injuries, lineups and team strength must be time-indexed. Results, post-match statistics and later corrections must not leak into pre-match features. Use chronological train/validation/test splits, never random row splits for time-dependent fixtures.
6. **Evaluation** — compare against a simple baseline. Report sample size, competition/season scope, class metrics and probability calibration. Use multiclass log loss and Brier score for home/draw/away probabilities where applicable. Track results by competition and time window; retain model version, feature snapshot and prediction timestamp.

## Operational rule

- The project policy permits private training, evaluation and prediction from publicly accessible data.
- TECHNICAL_TEST_ONLY, HELD, REJECTED, disabled sources and disabled operations remain blocked by source controls.
- QUARANTINE_ONLY does not itself mean model use is prohibited. It may be used in a controlled model run only after the checks above pass, the source's training or prediction operation is explicitly allowlisted, and the matching model_readiness flag is true.
- A failed check excludes the affected source, competition or field from that model run. It does not erase the source or its raw evidence.
- Do not promote data into canonical production storage merely because it was used in an experimental model run.
- Do not change the model's agreed weights merely because a new source becomes available. Evaluate impact with out-of-sample metrics first.

## Per-run record

Every source starts with model_readiness.training=false and model_readiness.prediction=false. Set a flag true only after the relevant source/competition/field checks above pass. Every training or prediction run should record run ID and timestamp UTC; model and feature-code versions; source snapshot IDs and payload hashes; competitions, seasons and fixture cutoff; rows/features included and excluded, with reasons; leakage checks and validation split; evaluation metrics and calibration; prediction probabilities and eventual result linkage.
