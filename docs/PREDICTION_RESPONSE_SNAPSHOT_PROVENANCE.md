# Prediction response source-snapshot provenance

The fixture-catalogue and selected-fixture response workflows must identify the
exact canonical collection snapshot they read. A request ID identifies the
app-to-engine request; it does not identify the underlying collection artifact.

Both response contracts therefore carry an additive
`diagnostics.source_snapshot` object with:

- selection status: `validated`, `invalid` or `unavailable`;
- collection workflow, run ID, head commit, created/updated timestamps;
- canonical CSV artifact ID, name and GitHub-reported digest;
- snapshot age at selection time;
- the explicit 36-hour latest-successful-main-run selection policy; and
- a reason when the snapshot is stale, missing or fails validation.

The selected-fixture workflow now runs the same canonical snapshot validator
used by the catalogue workflow before reading CSVs. A missing, stale or invalid
snapshot returns a structured error response and is never silently used.

This metadata proves which stored artifact was selected; it does not certify
fixture lifecycle, kickoff timezone, source independence, feature completeness
or prediction readiness. The app must continue to apply its own strict
record-level and model-component readiness gates. No provider calls, canonical
writes, model execution, ledger writes or model-weight changes are introduced.
