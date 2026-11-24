# Source controls

## Project-owner default and explicit overrides

Public accessibility is the default basis for private research collection and analysis. It is **not** a blanket override for explicit source-specific restrictions, technical-access limits, source holds or downstream-readiness gates.

- Global and per-source ON/OFF switches gate new network retrieval.
- Training and prediction require source status `COLLECTION_APPROVED` or `DOWNSTREAM_USE_APPROVED` **and** the matching `model_readiness.training` or `model_readiness.prediction` flag to be true after the Model Data Readiness Gate passes.
- Canonical ingestion requires `DOWNSTREAM_USE_APPROVED`; collection-approved and quarantine observations are not automatically promoted.
- Redistribution, public release, resale and sublicensing require `DOWNSTREAM_USE_APPROVED` and a separate decision consistent with publisher terms.
- An OFF retrieval switch does not itself erase retained data, but it never overrides the model-use or canonical-ingestion gates.

## Runtime behaviour

`src/openfooty/source_control.py` enforces these rules through `operation_is_allowed` and `require_source_operation`:

1. Network operations require the global and source switches.
2. Training/prediction require an approved lifecycle status and the corresponding model-readiness flag.
3. Canonical ingestion and public redistribution require downstream approval.
4. Analytics and evaluation remain subject to provenance, technical-access restrictions and the relevant data-quality checks.

A green test, catalogue entry, public URL or successful quarantine capture does not set a source to `COLLECTION_APPROVED` or `DOWNSTREAM_USE_APPROVED`.

## Current Layer 4 source holds

- Open-matchday: `HELD`, switch OFF; do not call its fixture CSV endpoints.
- SportsEvents24: `TECHNICAL_TEST_ONLY`, switch OFF; no recurring collection or new artifact retention, canonical ingestion, redistribution, training or prediction.
- OpenFootAPI: `TECHNICAL_TEST_ONLY`; manual-only qualification with per-run 18+ confirmation, no raw response artifacts and no training/prediction.
- TheSportsDB: qualification-only; API-Football-linked upstream rights remain unresolved; no training/prediction.
- SportsAPI Pro and the TopMarx Fantasy SPL mirror: switch OFF.
- OpenLigaDB, ESPN and 11footy remain quarantine/qualification sources and are not model-ready.
- Only OpenFootball and StatsBomb currently have source-level model-readiness flags enabled; record-level checks still apply.

## Data quality

- Retain source-native provenance and conflicting observations.
- Exclude a row from a specific feature or prediction when identity, result, kickoff or lifecycle cannot be established.
- Preserve missing values as NULL/unknown; never impute them as zero.
- Distinguish completed results from unknown/not-finished states.
- Verify future fixture kickoff and lifecycle before prediction.
- Report included/excluded row counts and reasons.

Normal technical-access boundaries still apply. Do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks or request limits. Published licence terms remain relevant to commercial use and public redistribution.
