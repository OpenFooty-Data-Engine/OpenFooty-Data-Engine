# OpenPlay v0.1.0 scope-count reconciliation — 25 November 2026

## Purpose

Resolve the apparent 11-match discrepancy in OpenPlay's public v0.1.0 release documentation and record the remaining binary-integrity gate. This is a source-qualification note, not approval for canonical ingestion or production model use.

## Finding: aggregate count discrepancy explained

The public release page states: **26,547 matches with event data, of which 26,536 are in the v1 scope**. The README's headline and coverage table report the in-scope total of **26,536 matches with event data**. The data dictionary describes `matches.parquet` as 26,547 rows and includes an `in_v1_scope` column.

Therefore, the apparent 11-row difference is an aggregate scope distinction: 26,547 total event-bearing match rows minus 26,536 v1-scope rows = 11 event-bearing rows outside v1 scope. It is not evidence of 11 missing v1-scope matches. Row-level confirmation still requires reading `matches.parquet` and counting `in_v1_scope=true/false`; that filter has not been independently executed in this pass.

The separate in-scope coverage figures remain:
- 26,575 in-scope matches played.
- 26,536 with event data.
- 39 in-scope matches without event data.
- 99.853% weighted event coverage.

## Release metadata observed

Official release: https://github.com/nlbair/openplay/releases/tag/data-v0.1.0  
Release API: https://api.github.com/repos/nlbair/openplay/releases/tags/data-v0.1.0  
Tag: `data-v0.1.0`; published 3 November 2026; preview/pre-release.

The public GitHub release API reports:
- `matches.parquet`: 1,352,422 bytes; publisher-reported digest `sha256:99017d55a38c1c03eda15ffc500e23be7c6e5a380839809732f48e531f8526ac`.
- `checksums.json`: 19,123 bytes; publisher-reported digest `sha256:5d185a3687dc6661a79b0ee9bb4363ed113ecf758142577812ebb9b88c8d0a27`.
- `SHA256SUMS.txt`: 12,668 bytes; publisher-reported digest `sha256:37fa395dead7a67b006ead7ceac37f0e1bf31190eb37761f18599267f58df6b9`.
- `coverage.csv`: 8,189 bytes; publisher-reported digest `sha256:0007ce546378948574ea656a9d0fd814b03373666e2f7fe910439e54835ede0d`.

These are metadata values returned by GitHub's release API. They are **not** local checksum verification. The release assets themselves were not downloaded or hashed in this pass because the available execution environment could not resolve external download hosts. No Parquet bytes were parsed.

## Model/data boundary

- OpenPlay is a historical snapshot, not a live feed; its README says 2025/26 is complete and 2026/27 is not included.
- Under the project's current-plus-immediately-previous-season rule, only relevant 2025/26 competition-season assets may be considered for this qualification. Do not fall back to older seasons to fill a ten-match history.
- Keep OpenPlay separate from current-season fixture discovery and current-season observations.
- Preserve the existing record-level issue exclusions, gaps, score/event disagreements, incomplete lineups and event coverage. Do not impute missing values or silently repair conflicts.
- Do not use personal-data-heavy player tables for this tactical-source qualification.
- The README declares CC BY 4.0 and attribution to “openplay (Noah Bair)”. The match URL field points to WhoScored match pages; upstream collection lineage and independence remain unverified. The project's private-use rule is not a substitute for provenance or quality evidence.

## Remaining acceptance gates

1. Retrieve only the relevant 2025/26 Parquet assets, not the multiyear archive.
2. Verify each downloaded file against both the release API digest and the publisher's checksum manifest before parsing.
3. Count `matches.parquet` rows by `in_v1_scope` and confirm the 26,536 / 11 split.
4. Reconcile the in-scope match keys against `coverage.csv`, `known_gaps.csv` and `data_issues.csv`.
5. Validate event foreign keys, chronology, duplicates, score/event consistency and representative match records against independent official reports.
6. Preserve source lineage as unknown until independently established; do not count OpenPlay as an independent origin merely because it is a distinct public repository.

## Decision

**COUNT DISCREPANCY: EXPLAINED AT AGGREGATE LEVEL. PARQUET INTEGRITY AND ROW-LEVEL AUDIT: NOT YET VERIFIED.**

Keep OpenPlay in qualification-only status. No canonical ingestion, production model input, training run, prediction run or model-weight change is authorized by this report.
