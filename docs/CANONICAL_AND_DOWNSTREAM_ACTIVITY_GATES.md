# Canonical and downstream activity gates

Use `openfooty.activity_gate.require_records_activity(records, activity, control_path=...)` before any canonical write, training input build, redistribution/export, analytics or prediction consumption. The gate checks every contributing source and fails the entire batch before side effects if any source is blocked.

## Source requirements

- `canonical_ingestion`: source status must be `DOWNSTREAM_USE_APPROVED`. Collection-approved, quarantine, technical-test, held and discovered observations are not promoted.
- `training` and `prediction`: source status must be `COLLECTION_APPROVED` or `DOWNSTREAM_USE_APPROVED`, and the matching `model_readiness` flag must be true.
- `redistribution`, `public_release`, `resale` and `sublicensing`: require `DOWNSTREAM_USE_APPROVED` and a separate decision consistent with publisher terms.
- Network retrieval operations separately require the global and source switches to be ON.

Every record must carry an explicit `source_id`, a list of `source_ids`, or `evidence_refs` containing explicit `source_id` values. Missing provenance, unknown sources or a failed operation gate deny the entire batch. Callers must complete this preflight before any side effect; do not partially write or consume a batch after a denial.

A successful result is only an authorization decision under the current registry, not a data-quality or canonical-identity approval. Conflicting identities, unknown status, missing kickoff, stale snapshots and incomplete fields remain subject to the relevant data-quality checks.

## Current execution-path boundary

The repository has no general model-training execution pipeline and the prediction integration remains disabled. Existing collectors preserve their source-specific raw/quarantine boundaries. This shared preflight does not itself promote records, train, predict or redistribute anything.

No Layer 4 quarantine source is promoted by this change. Canonical ingestion remains blocked for all sources except those explicitly marked `DOWNSTREAM_USE_APPROVED`; model use remains blocked for quarantine and technical-test sources.
