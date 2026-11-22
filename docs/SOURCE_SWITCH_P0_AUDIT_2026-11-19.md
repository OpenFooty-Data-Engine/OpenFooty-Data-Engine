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

P0 request-gating coverage now includes all eight candidates: 11footy release assets and metadata; OpenFootAPI demo; OpenLigaDB probes, audits and adapter; StatsBomb catalogue; openplay documentation; open-matchday index/sample; worldcup26 fixtures/standings; and Football-Data.co.uk local CSV auditing (zero network requests by design). The five formerly adapter-less candidates now have bounded qualification paths, not full data collection adapters. Their full match, team, event and player ingestion remains future implementation work.

P0 acceptance evidence includes global OFF/no-call and individual OFF/no-call tests, ON/mock-call tests, workflow-gate tests, existing source-control tests, successful main-branch CI, and live smoke checks. 11footy has runtime OFF/ON mock tests at the exact transport helper, while its workflow is not yet proven through a dedicated live OFF dispatch.


## Live qualification smoke evidence — 2026-11-18 (superseded by 2026-11-20 recheck)

The merged main-branch candidate-source workflow (run `44412647296`) and PR validation run (`44412646965`) completed with all four candidate qualification jobs successful. The earlier bounded candidate-source smoke run (`44411975393`) provided the following detailed result summary:

| Source | Live result | Evidence |
|---|---|---|
| StatsBomb | PASS — HTTP 200; valid JSON catalogue with 80 competition-season records | Artifact `14478405046` |
| open-matchday | PASS — HTTP 200 for league index and fixture CSV; sample contained 280 fixture rows with columns `gw,date,time,home,away` | Artifact `14477506744` |
| worldcup26 | Historical HTTP 200 observation; superseded by 2026-11-20 recheck: both endpoints returned HTTP 500 | Earlier artifact `14477761230`; latest artifact `14626697268` |
| openplay | BLOCKED — both README and data-dictionary raw URLs returned HTTP 404 | Artifact `14477436944` |

The openplay probe correctly remains an incomplete qualification and is non-blocking in the matrix workflow so one unavailable candidate does not hide successful results from the other providers. It is not marked live-qualified. The two raw URLs must be revalidated against the maintainer's current public release location before any retry. All successful probes are limited metadata/sample checks; no canonical ingestion or model-use authorization resulted.

## Live recheck — 2026-11-20

Actions run `44732005430` rechecked the candidate sources. StatsBomb and open-matchday passed their bounded probes; openplay again returned HTTP 404 for both raw URLs. WorldCup26 returned HTTP 500 for both fixtures and standings endpoints, each with body `{"error":"Unable to read soccer data"}` (38 bytes; SHA-256 `f373885f4f4a01f75bb65c0f41f424ca4bea3174e10bc96e38b6ff9fa8f68eb3`). The worldcup26 report recorded two attempted requests, zero successful responses and `QUALIFICATION_INCOMPLETE`; raw evidence and report are in artifact `14626697268`. Keep worldcup26 on HOLD; this does not identify the upstream cause or grant any ingestion/model-use permission.

11footy's asset and metadata request functions now have immediate runtime source gates and mocked OFF/ON transport tests. The workflow invokes those helpers rather than calling curl/urllib directly. A live workflow-dispatch OFF experiment was not run; the no-request behaviour is demonstrated by runtime tests.


## Diagnostics correction

The first live qualification workflow output exposed a reporting bug: its CLI printed `provider_requests_sent: 0` despite `requests_attempted` showing one or more requests. The report schema now uses the explicit `provider_requests_attempted` counter, equal to the number of HTTP transport invocations; local Football-Data.co.uk CSV checks remain zero. A request attempt is not proof that the remote server received or processed the request. This correction is covered by tests.
