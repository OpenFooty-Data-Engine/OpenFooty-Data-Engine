# Source control and operation gates

All source operations are fail-closed. Public accessibility is not a reuse licence, and source-level controls are not merely descriptive.

## Required checks

An operation is allowed only when:
1. the global source switch is ON;
2. the individual source switch is ON;
3. the source lifecycle status permits the operation;
4. the exact operation appears in that source's `allowed_operations`;
5. source-native terms and upstream rights permit the intended use.

Training, evaluation and prediction additionally require the corresponding `model_readiness` flag. Current Layer 4 sources remain not model-ready.

## Lifecycle meanings

- `DISCOVERED`: discovery only.
- `ASSESSMENT_REQUIRED`: discovery, qualification and permission follow-up only.
- `TECHNICAL_TEST_ONLY`: qualification only.
- `QUARANTINE_ONLY`: qualification and quarantine collection only.
- `COLLECTION_APPROVED`: configured collection and quarantine operations only, subject to the explicit allowlist.
- `DOWNSTREAM_USE_APPROVED`: only individually allowlisted downstream operations, within the source licence and readiness requirements.
- `HELD` / `REJECTED`: no operations.

## Current restrictions

- Open-matchday: `HELD`, individual switch OFF, no fixture CSV endpoint calls.
- SportsEvents24: `TECHNICAL_TEST_ONLY`, qualification only; no recurring collection or artifact retention.
- OpenFootAPI: `TECHNICAL_TEST_ONLY`, manual per-run 18+ qualification only; no raw response retention.
- TheSportsDB: qualification only; API-Football upstream rights unresolved.
- 11footy: qualification only; release integrity does not resolve signer identity or upstream lineage.
- OpenFootball: collection scope only; no canonical promotion or model use.
- OpenLigaDB: quarantine collection only; missing observations do not imply cancellation.

Manual switch workflows may change only the individual ON/OFF bit. They do not expand `allowed_operations`, change lifecycle status, clear a rights hold or set model-readiness flags. The capability matrix must mirror the runtime configuration.
