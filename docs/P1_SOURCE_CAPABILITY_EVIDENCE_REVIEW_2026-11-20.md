# P1 source capability matrix — evidence reference review

Reviewed: 2026-11-20  
Matrix: `docs/source_capability_matrix.v1.json`  
Runtime controls: `config/source_controls.json`  
Review scope: evidence references, current linked issue state, source-register consistency, and the distinction between observed capability and qualification.

## Outcome

**Evidence-reference review and formal matrix validation completed; source qualification remains incomplete.** All eight matrix source IDs match the eight configured source IDs. For every source, the matrix control values (enabled state, allowed operations, and rights-status label) match the runtime control file. Every repository file path cited by the matrix was found at the reviewed main commit, and the referenced tracking issues were fetched and inspected.

This is a documentation/evidence review only. No provider requests were made, no source switch or allowed-operation setting was changed, no records were ingested, and no training or prediction use was authorized.

## Source-by-source evidence assessment

| Source | Evidence inspected | Assessment / remaining blocker |
|---|---|---|
| 11footy | `docs/11FOOTY_QUALIFICATION_CONTROLS.md`; `diagnostics/11footy_release_audit_2026-11-18.json`; Issue #139 | Archive integrity and structural checks are substantial and retained. The embedded signature is cryptographically consistent but signer identity is unauthenticated. Upstream table/layer lineage, redistribution authority, explicit intended-use rights, independent stratified reconciliation and a subsequent release remain open. Quarantined; no ingestion/training/prediction. |
| OpenLigaDB | `docs/SOURCE_REGISTER.md`; `docs/TARGET_SOURCE_COVERAGE_MATRIX_2026-11-18.md`; Issues #77, #88 and #115 | Eight target shortcuts and provider-native observations are documented. La Liga contamination, kickoff verification and match/result anomalies remain active investigations. Five clean spot-checks are not whole-competition validation. All observations remain quarantined; no Layer 7 match-statistics coverage. |
| openplay | `config/source_controls.json`; `diagnostics/openfooty_cycle5_source_screen_2026-11-18.json` | No accepted production dataset coverage. The latest bounded URL probes returned HTTP 404. Upstream providers, per-record lineage, licence and freshness remain unresolved. Qualification-only. |
| StatsBomb | `config/source_controls.json`; `docs/SOURCE_REGISTER.md`; `https://github.com/hudl/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data` | Full public repository inventory and `competitions.json` inspected at commit `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`: 80 competition-season rows across 24 competitions; 4,235 event files, 4,235 lineup files and 426 selected-match 360 files (8,977 data files; 16,126,670,930 bytes total). Relevant target competitions include Premier League, La Liga, Bundesliga, Serie A, Ligue 1, Champions League, Europa League, AFCON and FIFA World Cup. This is historical research data, not a current-season fixture feed. Tree metadata and catalogue were inspected; bulk payloads have not been downloaded or integrity-audited. Non-commercial research only, with StatsBomb attribution and logo requirements. |
| Football-Data.co.uk | `docs/SOURCE_REGISTER.md`; published policy and data pages | The policy review records manual/light automation limits and restrictions relevant to daily automated collection and AI/data training. A local CSV structural audit does not establish permission for the automated pipeline. Written permission remains required for the intended automation/training scope. |
| open-matchday | `docs/SOURCE_REGISTER.md`; `diagnostics/openfooty_cycle5_source_screen_2026-11-18.json`; Issue #11 | A bounded Premier League sample and publisher build metadata were inspected. It is a mixed-upstream aggregator, not an independent upstream source. Per-competition/per-data-type lineage and upstream terms must be resolved; Football-Data.co.uk-derived material remains restricted. Qualification-only. |
| worldcup26 | `config/source_controls.json`; `diagnostics/openfooty_cycle5_source_screen_2026-11-18.json`; Issue #188 | Discovery claims do not establish live coverage. The 2026-11-20 bounded probe returned HTTP 500 for fixtures and standings (two requests attempted, zero successful responses). The associated listener's upstream provider lineage and data rights remain unknown. Qualification-only; no coverage credit. |
| openfootapi | Issue #190; `diagnostics/openfootapi_public_demo_probe_2026-11-18.json`; `diagnostics/openfooty_cycle5_source_screen_2026-11-18.json` | Public demo probe returned nine successful JSON responses and a 120-row competition catalogue, but only 33 scheduled fixtures under a five-record-per-day demo cap. It is an aggregator: nine target mappings name Football-Data.co.uk, nine FotMob and one OpenLigaDB. Football-Data-derived records are restricted absent permission; FotMob's “Unlicensed-Beta (owner-approved factual data)” authority/scope is not independently established. Public demo success is not full-feed, freshness or rights qualification. No ingestion/model use. |

## Matrix quality findings

1. The original `p1_acceptance` object contained two keys for the same schema/config test concept: `automated_schema_and_config_reconciliation_tests` and `automated schema and config reconciliation tests`. JSON parsers commonly keep only the latter duplicate, hiding the earlier pending value. The duplicate was removed and one canonical snake_case key retained.
2. PR #214 adds Draft 2020-12 schemas for both the source capability matrix and runtime source controls. Tests validate both schemas and documents, and strict JSON loading rejects duplicate keys at any object depth. Existing configured-source equality, required-field/type and control-state reconciliation checks remain.
3. The evidence-reference review is marked complete only for reference resolution and inspection. It does not close any source's substantive qualification blockers.
4. The matrix remains an evidence register, not an activation list. A source switch being ON permits only the explicitly allowed operation; it does not confer data rights or downstream-use approval.

## P1 disposition

- Matrix coverage of all eight configured candidates: **PASS**.
- Separation of advertised and observed claims: **PASS at the documented-field level**; provider claims remain labelled as such.
- Control-state reconciliation: **PASS**.
- Evidence reference resolution/review: **PASS for this review scope**.
- Formal JSON Schema validation and duplicate-key rejection: **PASS** — PR #214 merged; main run 44736176336 passed 203 tests and Ruff.
- Source qualification / production ingestion / model use: **NOT APPROVED by this review**.
- Live provider requests: **none during this review**.

## Next work

1. Keep both formal schemas and strict duplicate-key rejection tests green as configuration and source records evolve.
2. Keep Issue #139's signer, upstream rights, stratified reconciliation and later-release gates as the top rights/integrity blocker.
3. Continue OpenLigaDB issues #77/#88/#115 without promoting quarantined records.
4. For OpenFootAPI Issue #190, obtain row-level lineage/licence evidence and test the free Starter response separately from the capped public demo.
5. Keep openplay, open-matchday and worldcup26 out of canonical ingestion until lineage and rights are independently established.
6. Build a resumable competition-aware StatsBomb downloader for event, lineup and selected 360 files; pin the upstream commit, preserve raw bytes and per-file hashes, and validate target-competition coverage before describing the payloads as usable research inputs.

