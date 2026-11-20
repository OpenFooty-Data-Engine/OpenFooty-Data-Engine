# P0 source-switch runtime audit — 2026-11-19

## Scope and conclusion

This audit inventories provider-facing paths in the repository at the P0 implementation baseline. It distinguishes existing network entry points from sources that do not yet have an adapter or workflow. A master switch is not evidence that a source integration exists.

## Entry-point inventory

| Source | Existing network entry points found | Runtime gate added in this P0 change | Current operational status |
|---|---|---|---|
| 11footy | `elevenfooty_release.py` gates each release-asset and metadata HTTP request; Actions workflow calls this module | Runtime gate before every transport; OFF/no-call and ON/mock-call tests | Release qualification helper; no canonical collection adapter |
| OpenLigaDB | `adapters/openligadb.py`; `openligadb_probe.py`; `openligadb_contamination_probe.py`; `openligadb_fifa_penalty_detail_audit.py`; `openligadb_match_detail_audit.py`; `openligadb_stale_status_probe.py`; `openligadb_team_id_provenance.py`; associated Actions workflows | Added fail-closed gate before each Python HTTP request; adapter collection also checks its operation gate; workflow gates retained | Collection remains quarantined; audits/probes do not promote records |
| OpenFootAPI | `openfootapi_probe.py` public-demo HTTP request | Added fail-closed gate before request construction/transport | Public-demo qualification only |
| StatsBomb Open Data | `candidate_source_probes.py`: small `competitions.json` metadata request | Global/per-source gate before HTTP; OFF/no-call and ON/mock-call tests | Bounded metadata qualification only; no event/lineup bulk import |
| Football-Data.co.uk | `audit_football_data_csv`: local user-supplied CSV only; no network downloader | Global/per-source gate before local audit; OFF/blocked and ON/local-file tests | Local CSV structural qualification; automated download and model use remain permission-gated |
| openplay | `candidate_source_probes.py`: README and data dictionary metadata requests | Global/per-source gate before HTTP; OFF/no-call and ON/mock-call tests | Live probe attempted both URLs; both returned HTTP 404, so source endpoint is currently unavailable and remains blocked; no data import |
| open-matchday | `candidate_source_probes.py`: league index and one Premier League fixture CSV sample | Global/per-source gate before HTTP; OFF/no-call and ON/mock-call tests | Bounded CSV sample qualification; no bulk league ingestion |
| worldcup26.ir | `candidate_source_probes.py`: documented fixtures and standings JSON endpoints | Global/per-source gate before HTTP; OFF/no-call and ON/mock-call tests | Bounded endpoint qualification; no canonical ingestion |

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

The runtime tests exercise the existing OpenFootAPI/OpenLigaDB paths, all four new remote candidate probes, and 11footy's release asset/metadata helpers. For each HTTP path they assert OFF raises the exact skip status and the mocked transport call count remains zero; ON asserts the mocked transport is reached. Football-Data.co.uk is tested as a local CSV path and provably sends zero provider requests.

11footy asset downloads and release metadata now pass through the Python runtime-gated helper; the workflow retains an early skip gate and installs the package before use. A workflow-level test confirms there are no direct curl or urllib HTTP calls left in the workflow. Candidate remote probes have a manual Actions workflow with both global and per-source preflight gates.

The other five candidates currently have no network entry point in this repository. Their switches are isolated in configuration, but there is no adapter request path to exercise until implementation. P0 does not claim otherwise.

The five sources without adapters (StatsBomb, Football-Data.co.uk, openplay, open-matchday and worldcup26) still have no request path to exercise. Their global/per-source switch state is tested centrally, but they are not represented as runtime-tested providers. Adding their adapters remains separate implementation work.

P0 is complete only after the global OFF/no-call tests, per-source OFF/no-call tests, ON/mock-call tests, workflow-gate tests, existing source-control tests and required CI checks pass on the PR head. The 11footy shell workflow is structurally tested rather than live-dispatched; do not describe that as a live provider OFF/ON experiment.


## Live qualification smoke evidence — 2026-11-18

The bounded candidate-source smoke workflow ran against the four remote endpoints (run `44411975393`):

| Source | Live result | Evidence |
|---|---|---|
| StatsBomb | PASS — HTTP 200; valid JSON catalogue with 80 competition-season records | Artifact `14478405046` |
| open-matchday | PASS — HTTP 200 for league index and fixture CSV; sample contained 280 fixture rows with columns `gw,date,time,home,away` | Artifact `14477506744` |
| worldcup26 | PASS — HTTP 200 for documented fixtures and standings endpoints | Artifact `14477761230` |
| openplay | BLOCKED — both README and data-dictionary raw URLs returned HTTP 404 | Artifact `14477436944` |

The openplay probe correctly remains an incomplete qualification and is non-blocking in the matrix workflow so one unavailable candidate does not hide successful results from the other providers. It is not marked live-qualified. The two raw URLs must be revalidated against the maintainer's current public release location before any retry. All successful probes are limited metadata/sample checks; no canonical ingestion or model-use authorization resulted.

11footy's asset and metadata request functions now have immediate runtime source gates and mocked OFF/ON transport tests. The workflow invokes those helpers rather than calling curl/urllib directly. A live workflow-dispatch OFF experiment was not run; the no-request behaviour is demonstrated by runtime tests.


## P0 follow-up correction — 2026-11-19

A full review of all 15 workflow YAML files found malformed Python preflight expressions in the OpenFootAPI and OpenLigaDB qualification workflows, five OpenLigaDB reconciliation audit workflows, and the OpenLigaDB collection workflow. The malformed expressions were fail-closed (they failed before the guarded provider step) but prevented those workflows from operating. The corrective PR repairs these expressions and adds a static AST-parse regression test for the affected gate shapes. A scan of all 15 workflow files on the corrective branch found no remaining malformed `)nd` gate lines.

The corrected workflow operation requirements are:
- OpenFootAPI and OpenLigaDB qualification workflows: `qualification`.
- 11footy qualification workflow: `qualification` (existing workflow gate retained).
- OpenLigaDB audit workflows: `reconciliation`.
- OpenLigaDB collection workflow: both `quarantine_collection` and `reconciliation`.

The corresponding OpenLigaDB Python request boundaries now enforce the same operation allowlists immediately before transport: qualification probe, reconciliation audits, and quarantine collection adapter. OpenFootAPI now enforces `qualification` at its request boundary. Mocked-transport regression tests cover disallowed operations and assert zero provider calls.

**Verification boundary:** GitHub Actions still has not executed the test steps on the corrective PR head. The latest test job completed in approximately two seconds with `runner_id: 0`, zero recorded steps and no runner log. This is not a passing CI result and is not evidence of a Python assertion failure. No PR is merged on this basis. The 11footy workflow OFF-path remains structurally tested but not live-dispatched. P0 remains open until real CI execution and the remaining workflow verification gates are complete.


## 11footy OFF-path workflow hardening — 2026-11-19

The qualification workflow was changed to make accidental provider requests harder:
- The workflow no longer runs automatically on a push to main; this prevents merging a workflow edit from silently initiating a release download.
- Manual dispatch now has an explicit run_mode choice that defaults to off. Release retrieval requires the operator to select on, and still requires global/source switches plus the qualification allowlist.
- A pull-request-triggered run is forced OFF regardless of the checked-in source switch values. It records provider_requests_sent=0 and skips all download, metadata, signature, and artifact-upload steps.
- A static regression test asserts the PR forced-OFF condition, the manual OFF default, and absence of the push trigger.

The PR-triggered OFF-path workflow was created on the corrective PR head, but its GitHub Actions job failed before any recorded step (runner_id: 0, no job log). Therefore the new safety gate is code-reviewed/static-tested but has not yet been observed executing on a hosted runner. Do not call the live OFF-path verification complete until a run records the OFF message and zero provider requests.
