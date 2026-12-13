# Cycle 5 — source qualification and execution priorities

**Date:** 2026-11-18  
**Baseline:** `main` at `50605682d6eb2baa47d2911002171cee3f72253d` (PR #189 merged)  
**Evidence report:** `diagnostics/openfooty_cycle5_source_screen_2026-11-18.json`  
**Tracking:** [#190 OpenFootAPI](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/190), [#188 worldcup26.ir](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/188), [#139 11footy](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/issues/139)

## Repository checkpoint

PR #189 was squash-merged as `50605682d6eb2baa47d2911002171cee3f72253d` after its pre-merge workflow #44371366746 completed successfully. Its tests, formatting/lint, and live OpenFootball smoke test passed; the Football.TXT candidate smoke test was skipped.

Post-merge workflow #44372335726: unit tests and formatting/lint passed. At the time of this report, the live OpenFootball smoke test was still uploading its CSV/audit artifact; the Football.TXT candidate smoke test was skipped. Do not describe the post-merge workflow as fully complete until that upload job concludes.

PR #189 changed documentation/diagnostics only. It did not qualify a source or change canonical records, adapters, training inputs, weights or predictions.

## New candidate — OpenFootAPI (Issue #190)

**Decision: qualification candidate only; not approved for ingestion.**

The provider's documentation describes fixtures, results, standings and competition metadata; stable IDs; UTC ISO-8601 kickoff timestamps; and scheduled/live/finished/postponed/cancelled statuses. Complete result sets require a free Starter key; the public demo is limited and is not intended as a production integration.

Its terms (updated 7 September 2026) are unusually explicit for this project: they permit caching, storing normalized fields, retaining exact responses and derived aggregates, and internal statistical research/model training/evaluation/validation on data lawfully received. However, the same terms state that upstream source licences remain binding and cannot be waived by the API provider. Documentation says responses include `meta.sources` and competition entries carry applicable licence metadata.

**Critical upstream constraints:**
- The documented source families include OpenLigaDB, ESPN, Football-Data.co.uk and OpenFootball.
- Football-Data.co.uk-derived data must remain excluded from automated AI/model training absent written permission.
- OpenLigaDB La Liga observations remain quarantined under existing integrity findings.
- OpenFootball's stale current-season Football.TXT files remain quarantined; a downstream API or daily mirror build does not refresh the underlying source.

**Next qualification actions:** perform a low-volume read-only test of `/v1/health`, `/v1/competitions` and representative `/v1/matches`; archive exact responses and UTC retrieval times; map all 20 target competitions by upstream, licence, data type, season and freshness; inspect whether source attribution is present per record; verify free-tier quota/rate limits; reconcile future fixtures and timezone-aware kickoffs; test corrections, postponements, cancellations, missing fields and duplicate IDs. Keep restricted or already-held source layers quarantined.

References: [API docs](https://openfootapi.com/docs), [terms](https://openfootapi.com/terms), [coverage catalogue](https://openfootapi.com/coverage).

## Official schedule source screen

Public visibility does not imply permission for automated collection or model training.

- **Premier League:** the official site publishes the 2026/27 fixture list, but its terms reserve copyright/database rights and restrict reuse, redistribution and creation of a database without prior written approval. Treat the page as a manual reference only unless written permission is obtained.
- **UEFA:** its platform terms explicitly prohibit systematic collection, automated scraping, database creation and use of its content to develop or train software/AI. UEFA competition regulations also reserve fixture-list and schedule rights. Do not scrape or ingest UEFA content absent explicit permission or a separately licensed source.

References: [Premier League 2026/27 fixture list](https://www.premierleague.com/en/news/4675097/all-380-fixtures-for-2026-27), [Premier League terms](https://www.premierleague.com/en/terms-and-conditions), [UEFA terms](https://www.uefa.com/termsconditions/), [UEFA Champions League 2026/27 IP rules](https://documents.uefa.com/r/Regulations-of-the-UEFA-Champions-League-2026/27/Article-12-Intellectual-property-rights-Online).

## worldcup26.ir — direct endpoint recheck

The audit retrieval path again could not access the documented live `/get/soccer/meta`, `/get/soccer/leagues?kind=all`, or representative fixtures endpoint. This does not prove the API is down; it means live payload, current coverage and freshness remain unverified. Issue #188 now records this recheck. Keep the discovery-only hold until the maintainer supplies auditable responses and upstream lineage/rights evidence.

## Updated execution priorities

1. **11footy (#139):** authenticate signer identity independently; obtain table/layer-level upstream provenance and rights; clarify non-commercial model-training/evaluation/derived-output scope; independently reconcile stratified records; verify subsequent release/corrections. Do not ingest or award coverage credit.
2. **OpenLigaDB (#77, #88, #115):** resolve La Liga contamination and match 85382 event discrepancy; complete exact kickoff evidence; continue roster, identity, score and result-kind reconciliation. Preserve quarantines.
3. **OpenFootAPI (#190):** conduct bounded free-tier read-only verification and source/licence matrix. This is the most promising new API candidate because its own terms expressly permit internal model research, but upstream restrictions remain controlling.
4. **worldcup26.ir (#188):** obtain direct endpoint payloads, listener repository/provider lineage, per-row source IDs/timestamps, and rights for automated retrieval, retention and model use.
5. **Official competition/club schedules:** continue screening only where automated access and reuse rights are compatible. Premier League and UEFA are currently permission-blocked for automated collection/model use.
6. **open-matchday (#11):** retain hold pending fixture-row lineage and each upstream's independent rights; do not ingest its combined feed.
7. **Historical/research sources:** continue bounded rights and integrity audits; do not count historical datasets as future-fixture providers. Keep OpenFootball stale files quarantined and repositories/mirrors grouped as one source family.
8. **Coverage matrix and Layer 12:** publish an evidence-based 20-competition/data-type matrix only after source-level audits. Reassess production readiness after enabled-source integration, repeat-collection, recovery, diagnostics and manual/daily automation tests.

## Layer and production status

This source-screening cycle does not justify marking any additional roadmap layer COMPLETE. The project guideline requires implementation, acceptance evidence, automated tests, real-world extraction where applicable, documentation and no unresolved critical defects. No new source has passed all qualification gates. No adapters, canonical observations, training inputs, model weights or prediction behaviour changed.

**No-promotion rule:** free access, a free API key, a large competition catalogue, an official fixture page, a permissive API-provider contract, or green CI is insufficient by itself. Rights must be checked against every upstream source and data category; freshness, provenance, identity and quality must be independently evidenced.
