# Source controls

## Current rule

Public accessibility alone does not grant permission. Source retrieval switches and source rights permissions are separate controls. Every source must have a source-specific activity permission map in `config/source_controls.json` (schema v2).

## What the switches do

- The global master switch and each source's ON/OFF switch gate **new network retrieval**. Offline local-file audits use the separate `local_audit` operation and do not require a network switch, but still require the source's technical-evaluation permission and lifecycle status. OpenFootball football.json (`openfootball`) and Football.TXT (`openfootball_football_txt`) are separately registered sources; permissions never inherit across repository families or formats.
- Turning a source OFF does not erase retained data or automatically revoke a separately approved offline activity.
- Turning a source ON does not grant collection, retention, canonical-ingestion, model-use or redistribution rights.
- A source operation must pass both the retrieval switch (when it makes network requests) and the matching activity permission/status gate.

## Activity permission map

Each source must declare booleans for discovery, technical evaluation, quarantine retention, collection/retention, canonical ingestion, analytics, training, evaluation, prediction, redistribution and commercial use.

Missing permissions, false permissions, unsupported operations and invalid lifecycle states fail closed.

## Lifecycle enforcement

- DISCOVERED: discovery only.
- TECHNICAL_TEST_ONLY: bounded technical evaluation only.
- QUARANTINE_ONLY: approved raw-observation quarantine retention only; no canonical ingestion or model use.
- COLLECTION_APPROVED: collection/retention only for the documented scope; no downstream model use unless separately approved.
- DOWNSTREAM_USE_APPROVED: only the exact activities whose permission flags are true.
- HELD / REJECTED: blocked for collection and downstream use unless a documented review changes the status and scope.

Network `quarantine_collection` requires the source switch and quarantine-retention permission. Offline `quarantine_retention` (writing already-retrieved bytes into the immutable evidence store) requires the same rights/status permission but does not require the network switch. Collection, canonical ingestion, analytics, evaluation, training, prediction, redistribution and commercial use are distinct operations. Training and prediction also require the corresponding `model_readiness` flag.

## Runtime enforcement

`src/openfooty/source_control.py` provides:

- `operation_is_allowed`: non-throwing permission preflight (including `local_audit` for offline files);
- `require_source_operation`: fail-closed gate for a source and exact operation;
- `source_permission_snapshot`: truthful source-specific permission evidence for reports; and
- `source_status`: current lifecycle, rights, permission and switch state.

`src/openfooty/activity_gate.py` authorizes every source contributing to a record batch before a caller writes, exports, trains or consumes it. Unknown source provenance blocks the whole batch.

The CLI source-status command reports the approved activities; it does not display a blanket private-use permission.

## Data quality

Rights and data quality are separate. Preserve raw provider observations and source-native provenance. Keep corrections in separate overlays. Exclude a record or feature when identity, result, kickoff, lifecycle, freshness or completeness cannot be established. Preserve NULL/unknown; do not impute missing values as zero. Do not globally remap a provider entity to fix an isolated conflict.

## Operational safeguards

Do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks, robots rules or rate limits. Follow documented request budgets, caching, jitter, backoff and attribution conditions. Historical reports that use the superseded blanket-permission rule are not current authorization.
