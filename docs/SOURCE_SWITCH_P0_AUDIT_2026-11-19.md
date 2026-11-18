# P0 source-switch runtime audit — 2026-11-19

## Scope and conclusion

This audit inventories provider-facing paths in the repository at the P0 implementation baseline. It distinguishes existing network entry points from sources that do not yet have an adapter or workflow. A master switch is not evidence that a source integration exists.

## Entry-point inventory

| Source | Existing network entry points found | Runtime gate added in this P0 change | Current operational status |
|---|---|---|---|
| 11footy | `.github/workflows/qualify-11footy-release.yml`: release-asset download and GitHub release metadata request | Existing workflow gate retained; disabled run now emits explicit skip status | Qualification workflow only; no Python collection adapter |
| OpenLigaDB | `adapters/openligadb.py`; `openligadb_probe.py`; `openligadb_contamination_probe.py`; `openligadb_fifa_penalty_detail_audit.py`; `openligadb_match_detail_audit.py`; `openligadb_stale_status_probe.py`; `openligadb_team_id_provenance.py`; associated Actions workflows | Added fail-closed gate before each Python HTTP request; adapter collection also checks its operation gate; workflow gates retained | Collection remains quarantined; audits/probes do not promote records |
| OpenFootAPI | `openfootapi_probe.py` public-demo HTTP request | Added fail-closed gate before request construction/transport | Public-demo qualification only |
| StatsBomb Open Data | No provider-facing adapter/workflow found in current repository tree | No request path exists to gate yet; switch is registered and independent | Not implemented |
| Football-Data.co.uk | No provider-facing adapter/workflow found in current repository tree | No request path exists to gate yet; switch is registered and independent | Not implemented |
| openplay | No provider-facing adapter/workflow found in current repository tree | No request path exists to gate yet; switch is registered and independent | Not implemented |
| open-matchday | No provider-facing adapter/workflow found in current repository tree | No request path exists to gate yet; switch is registered and independent | Not implemented |
| worldcup26.ir | No provider-facing adapter/workflow found in current repository tree | No request path exists to gate yet; switch is registered and independent | Not implemented |

Other source workflows found in the tree include OpenFootball / Football.TXT and Wyscout metadata auditing. OpenFootball is intentionally independent of all eight candidate switches; Wyscout is not one of the eight switches in scope.

## Runtime contract implemented

- A repository-wide `global.enabled` master switch is evaluated before each source's own switch. Global OFF blocks all eight sources; global ON does not override an individual OFF switch or any operation allowlist.
- The CLI exposes `openfooty source-switch all-sources on|off`; `openfooty source-status` displays the effective state. The manual GitHub Actions switch workflow also offers `all-sources`.
- The nine existing provider-facing workflows (11footy, OpenFootAPI, OpenLigaDB qualification/collection and its audits) evaluate the global switch before their provider-facing steps.

- `require_source_enabled(source_id)` raises `SourceControlError` with status `SKIPPED_SOURCE_SWITCH_OFF` before the provider transport is invoked.
- `require_source_operation(source_id, operation)` also returns the same explicit OFF status before checking the operation allowlist.
- OpenLigaDB CLI skip output now emits machine-readable JSON with `status` and `provider_requests_sent: 0`.
- Existing provider workflows retain their pre-request gates and now put an explicit skipped status in the GitHub Actions summary.
- ON is tested using mocked transports; tests do not make live provider calls.
- One source's switch is tested not to mutate the other seven.
- OpenFootball workflow collection is tested to remain unconditional with respect to OpenLigaDB's switch.

## P0 evidence and remaining boundaries

The new runtime tests exercise eight Python HTTP entry points: OpenFootAPI's probe and seven OpenLigaDB request functions/adapter path. For each path they assert OFF raises the exact skip status and the mocked transport call count remains zero; ON asserts the mocked transport is reached.

The workflow checks are still needed because 11footy retrieval is implemented in shell workflow steps rather than a Python adapter. Workflow text tests verify that both the global and individual source gates precede provider steps. The automated runtime transport tests cover the existing Python entry points; the 11footy workflow's shell gate is verified structurally in CI, not by a live workflow-dispatch OFF experiment.

The other five candidates currently have no network entry point in this repository. Their switches are isolated in configuration, but there is no adapter request path to exercise until implementation. P0 does not claim otherwise.

The five sources without adapters (StatsBomb, Football-Data.co.uk, openplay, open-matchday and worldcup26) still have no request path to exercise. Their global/per-source switch state is tested centrally, but they are not represented as runtime-tested providers. Adding their adapters remains separate implementation work.

P0 is complete only after the global OFF/no-call tests, per-source OFF/no-call tests, ON/mock-call tests, workflow-gate tests, existing source-control tests and required CI checks pass on the PR head. The 11footy shell workflow is structurally tested rather than live-dispatched; do not describe that as a live provider OFF/ON experiment.
