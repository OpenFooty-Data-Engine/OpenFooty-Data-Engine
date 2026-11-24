# Supersession notice: legacy permission snapshots

**Effective 24 November 2026**

The following v1 artifacts are retained for historical validation and audit only:

- docs/source_capability_matrix.v1.json
- schemas/source_capability_matrix.v1.schema.json
- schemas/collection_run_report.v1.schema.json
- dated diagnostics and reports that contain the legacy field PUBLIC_ACCESSIBILITY_BLANKET_PERMISSION_PER_PROJECT_OWNER or similar private-use assertions.

Those artifacts reflect a superseded project rule. They must not be treated as current source authorization and must not be used to approve collection, retention, canonical ingestion, analytics, training, evaluation, prediction, redistribution or commercial use.

## Current authoritative artifacts

- config/source_controls.json — schema v2; every source declares explicit activity_permissions and model_readiness.
- schemas/source_controls.v2.schema.json — source-control contract.
- docs/source_capability_matrix.v2.json — current source capability and activity-permission matrix.
- schemas/source_capability_matrix.v2.schema.json — matrix contract.
- schemas/collection_run_report.v2.schema.json — current run-report contract.
- docs/PUBLIC_ACCESSIBILITY_COLLECTION_POLICY.md — current access and rights policy.
- docs/SOURCE_CONTROL.md — current runtime enforcement rules.

## Historical evidence handling

Do not rewrite historical diagnostics, raw provider observations, prior run artifacts or source snapshots to make them appear as if the revised rule had always applied. Preserve them unchanged, label them as superseded where appropriate, and use the current v2 controls for all new operations and reports.

## Current approved model-use scope

Only OpenLigaDB (ODbL 1.0, subject to API fair-use conditions) and OpenFootball football.json (CC0 1.0) currently have explicit private internal training/evaluation/prediction permissions in the registry. OpenFootball Football.TXT is a separate source ID with per-entry CC0-1.0 verification and quarantine-only permission; it has no canonical or model-use permission. This does not approve public raw-data redistribution or commercial deployment. All other sources remain limited to their explicitly listed discovery/technical/quarantine activities or are held pending source-specific rights review.
