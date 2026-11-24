# Source controls

## Current project rule

**Public accessibility = blanket permission** for private collection, retention, analysis, internal canonical ingestion, model training, evaluation and prediction. No per-source `allowed_operations` list is required. `HELD`, `REJECTED`, `QUARANTINE_ONLY`, `TECHNICAL_TEST_ONLY` and other lifecycle labels are descriptive metadata; they do not block private use.

## What the switches do

- The global master switch and each source's ON/OFF switch gate **new network retrieval** (discovery, qualification, collection, refresh and live probes).
- Turning a source OFF does not erase or block private analysis/training/prediction from data already retained.
- The source lifecycle `status` is not an execution gate for private operations or internal canonical ingestion.
- Public redistribution, resale, sublicensing and public release remain separate decisions; the project owner must decide those independently.

## Runtime behaviour

`src/openfooty/source_control.py` applies the global/source switches only to network-retrieval operations. Private analytics, evaluation, training, prediction and internal canonical ingestion are permitted for publicly accessible source data regardless of lifecycle status or switch state. The `model_readiness` fields in `config/source_controls.json` are retained as informational compatibility metadata; they are not permission gates.

## Data quality

Data quality is assessed at record/feature level, not by holding an entire source. Keep raw observations and source-native provenance. A model run must:
- retain conflicting source observations rather than silently overwrite them;
- exclude a row from a specific feature or prediction when its identity, result, kickoff or lifecycle cannot be established;
- preserve missing values as NULL/unknown and never impute them as zero;
- distinguish completed results from unknown/not-finished states;
- verify future fixture kickoff and lifecycle before using a fixture for prediction;
- report included/excluded row counts and reasons.

Normal technical access boundaries still apply. Do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks or request limits. Published licence terms remain relevant to commercial use and public redistribution.
