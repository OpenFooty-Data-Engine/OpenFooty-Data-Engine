# Canonical and downstream activity gates

The source-status registry is the authority for each source's permitted operations. This layer adds a batch-level preflight for records that may be promoted to canonical storage or used for downstream activities.

## Required call boundary

Use `openfooty.activity_gate.require_records_activity(records, activity, control_path=...)` before any canonical write, training input build, redistribution/export, analytics, or prediction consumption. Supported activity names are:

- `canonical_ingestion`
- `training`
- `redistribution`
- `analytics`
- `prediction`
- `noncommercial_research`

Every record must carry an explicit `source_id`, a list of `source_ids`, or `evidence_refs` containing explicit `source_id` values. The gate checks every contributing source. Missing provenance, unknown sources, disabled switches, status restrictions, or a missing exact operation allowlist entry fail the entire batch. Callers must complete this preflight before any side effect; do not partially write or consume a batch after a denial.

The helper does not infer source identity, resolve conflicts, change raw observations, or grant permissions. A successful result is only an authorization decision under the current registry, not a data-quality or canonical-identity approval.

## Current execution-path boundary

As of this change, the repository has no general canonical-promotion command, model-training pipeline, or redistribution/export execution path to wire into. Existing collectors remain source-specific and preserve their current raw/quarantine/canonical boundaries. This commit provides the shared fail-closed preflight contract and tests it; it does not claim that those future pipelines exist or are active.

No source's production allowlist is expanded by this change. In particular, OpenFootball remains collection-approved only, OpenLigaDB and Voetbal in België remain quarantine-only, StatsBomb remains limited to its explicitly listed non-commercial research operation, and SportsAPI Pro remains held/disabled. No records are promoted, trained, predicted, or redistributed by this work.
