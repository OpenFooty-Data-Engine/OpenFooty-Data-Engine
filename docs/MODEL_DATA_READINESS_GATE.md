# Model data readiness gate

Model readiness is a downstream-use gate, not a substitute for source rights. A dataset may pass parsing, hashing, schema checks or technical qualification and still remain ineligible for training, evaluation or prediction.

## Required gates (all must pass)

1. **Source-native rights:** the applicable licence/terms permit the exact intended operation, including storage, transformation, training, prediction and redistribution as applicable.
2. **Upstream lineage:** material upstream providers and rights restrictions are established; a provider assertion or compilation licence alone is insufficient.
3. **Source lifecycle and operation allowlist:** the source status and exact `allowed_operations` permit the operation.
4. **Global and individual switches:** both are ON.
5. **Data readiness:** identifiers, timestamps, timezone, lifecycle/status, completeness, freshness, duplicates, missingness and conflicts pass competition-specific checks.
6. **Independent reconciliation:** current fixtures are compared with official competition/organizer evidence; source values are preserved and conflicts are not auto-corrected.
7. **Evaluation readiness:** historical feature definitions, leakage controls, provenance and reproducible evaluation are documented before training/evaluation is enabled.

## Fail-closed rules

- `TECHNICAL_TEST_ONLY` permits qualification only.
- `QUARANTINE_ONLY` permits qualification and quarantine collection only.
- `COLLECTION_APPROVED` does not imply canonical ingestion or model use.
- `HELD` and `REJECTED` permit no operations.
- Missing observations are not cancellations; absent timezone information is not a known local time; a changed kickoff is not a confirmed reschedule without authoritative status evidence.
- No quarantine dataset is promoted because a parser, test suite or CI workflow is green.
- Preserve NULL/unknown values and all source-native conflicts. Never impute unknown lifecycle states as scheduled, postponed, cancelled or live.

## Current Layer 4 model-use state — 24 November 2026

All current Layer 4 source model-readiness flags remain false. OpenFootball is configured for collection only; OpenLigaDB is quarantine-only. Open-matchday is HELD/OFF. SportsEvents24 and OpenFootAPI are technical-test-only, with no retention/recurring collection/canonical ingestion/training/prediction/redistribution. TheSportsDB and 11footy are qualification-only while upstream rights/lineage remain unresolved. No new source has been promoted and no training or prediction has been performed.
