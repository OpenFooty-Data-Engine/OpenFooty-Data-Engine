# OpenFootAPI live public-demo audit — 2026-11-18

**Decision: technical probe passed; source remains unqualified for ingestion.**

## Execution evidence

- Workflow run: [#44379854941](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44379854941)
- Artifact: `openfootapi-public-demo-44379854941` (ID `14463906200`), retained by GitHub Actions for 90 days
- Artifact SHA-256: `96770f928a2441e778e7abaea46e194e9b402abceabc1be60ccd81f8b15255af`
- Probe timestamp: `2026-11-18T19:22:51.132298Z`
- Requests: 9/9 valid JSON HTTP 200 responses: health, competitions, and seven date-scoped scheduled-fixture requests
- Health endpoint reported operational beta service, with 101 ms latency at retrieval

The raw responses and per-response hashes are represented in the archived workflow artifact. A machine-readable audit summary is committed beside this report.

## Competition catalogue findings

The live response contained 120 competition rows. Exact country-qualified matching found **19 of the 20 OpenFooty target competitions**:

| Competition source assignment | Target count | Treatment |
|---|---:|---|
| FotMob | 9 | Hold: catalogue labels the source `Unlicensed-Beta (owner-approved factual data)`; obtain evidence of owner approval and exact rights scope |
| Football-Data.co.uk | 9 | Hold: automated collection/model-training use remains blocked without written permission |
| OpenLigaDB | 1 | Apply existing ODbL attribution/share-alike and integrity controls; no automatic promotion |
| Not listed | 1 | Africa Cup of Nations was not present in the catalogue |

The 19/20 figure is **catalogue presence only**. It is not proof that future fixtures, historical results, standings or statistics are actually retrievable and complete for all 19 competitions.

The global catalogue metadata names nine source families: OpenLigaDB, OpenFootball, Football-Data.co.uk, Understat, ESPN, LPF, TheSportsDB, FotMob and Livesport. In the 120 competition rows, per-competition source assignments were observed only for FotMob (9 target competitions), Football-Data.co.uk (9), OpenLigaDB (1), plus Livesport for a non-target Malta Premier League row. The global source list must not be treated as proof that every named source is active for every competition.

## Future-fixture sample

The seven date queries from 18–24 November 2026 returned 33 scheduled records: 3 on 18 November and 5 on each of the following six days. The public demo is capped at five records per request/day. The sample therefore demonstrates endpoint reachability and UTC-shaped kickoff fields, not exhaustive future-fixture coverage.

The sampled response metadata identified FotMob as the source at response level. Individual match records in the sample did not contain a source field. This is insufficient row-level lineage for independent source attribution.

## Required next qualification gates

1. Obtain the free Starter tier's permitted automated-access and quota details; do not use a paid tier.
2. Establish written evidence for FotMob's stated owner approval, including automated collection, retention, non-commercial research/model training, evaluation and derived outputs.
3. Keep Football-Data.co.uk-derived competitions blocked until written permission covers automated access, retention and intended model use.
4. Preserve OpenLigaDB's ODbL obligations and all existing competition/match-level quarantine decisions.
5. Verify source lineage per competition and preferably per fixture; the global source list is insufficient.
6. Test competition-filtered future fixtures, pagination/limits, postponements, cancellations, corrections, duplicate IDs, and missing fields. The public demo's five-record cap prevents a complete coverage test.
7. Verify AFCON absence and continue source discovery for that target.
8. Reconcile a stratified fixture sample and exact UTC kickoff instants against independently permitted evidence.

**No ingestion, canonical promotion, model training, prediction input or competition-coverage credit is granted.** The API is a useful qualification candidate, not yet a production source.
