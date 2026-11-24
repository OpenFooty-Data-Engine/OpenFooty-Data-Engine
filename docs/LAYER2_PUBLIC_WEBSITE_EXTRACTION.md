# Layer 2 — Public website extraction

> **Policy supersession — 24 November 2026:** Public accessibility = blanket permission for private collection, analysis, training, evaluation and prediction. Historical sidecar flags or statements below saying private model use was unauthorized are superseded. `UNVERIFIED` remains a data-quality description, not a permission hold; preserve field-level uncertainty.


## Implementation

`src/openfooty/website_extraction.py` provides a shared extractor for allowlisted HTTPS sources. It enforces source-control operation gates, exact host allowlists, robots.txt permission, same-host/same-scheme redirects, request pacing, bounded retries for transient failures, timeouts and response-size limits. It extracts JSON documents, JSON-LD script blocks and HTML tables.

Every successful extraction writes the exact response bytes to a source-specific raw-evidence directory and a sidecar manifest containing the requested/final URL, retrieval time, HTTP status, content type, SHA-256, byte count, parser version and `canonical_ingestion=false` plus `prediction_use_authorized=true` and `training_use_authorized=true` private-use flags. Failures are written as timestamped failure reports by the CLI. The extractor never normalizes records or writes canonical CSVs.

## Run

The source registry is `config/website_extraction_sources.toml`; each source must also pass `config/source_controls.json`.

```bash
openfooty-extract-public-source openfootball https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/en.1.json
openfooty-extract-public-source statsbomb https://raw.githubusercontent.com/statsbomb/open-data/master/data/competitions.json
openfooty-extract-public-source openligadb https://api.openligadb.de/getmatchdata/pl/2026
```

Output defaults to `data/quarantine/raw_website_evidence/<source_id>/`. Use `--evidence-dir` to select a different evidence directory. A successful fetch is an unverified observation. Public accessibility permits private analysis, training and prediction; the CLI records `canonical_ingestion=false` because the raw observation is not written into canonical tables.

## Source and rights boundaries

- OpenFootball JSON is a CC0 source-family candidate. This extractor captures the public raw document only; freshness, independent corroboration and prediction suitability remain separate gates.
- StatsBomb Open Data is independently published and permitted for non-commercial research within its attribution/logo and no-raw-redistribution terms. The live smoke target is only its competition catalogue; the catalogue is metadata, not a 2026/27 match feed. Do not import historical match/event data under the project current-season-only rule.
- OpenLigaDB is permitted for bounded quarantine collection under the existing source controls and its API access rules. It is a community-entered dataset; completeness, accuracy, upstream independence and downstream model use remain unresolved. Its observations stay quarantined and it is not counted as the second independent source.
- OpenFootball JSON and Football.TXT are one source family and do not count as independent sources.
- No SportsAPI Pro requests are made. No access controls, login walls, paywalls, CAPTCHAs or anti-bot controls are bypassed.

## Verification status

Unit tests cover JSON parsing, JSON-LD and table extraction, exact-byte preservation and hashing, HTTPS/host restrictions, robots denial, redirect restrictions, response limits, and transient retry behavior.

## Live verification — 23 November 2026

Layer 2's extraction acceptance criteria passed in main workflow run [#45125481308](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45125481308). The live source smoke job completed successfully after the PR merge and uploaded artifact [openfooty-live-source-smoke-45125481308](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45125481308/artifacts/14794884906), SHA-256 `d59f09233e1cd1af935802e270b3ad05bf0506b8b715b80f0cac1bd36fa46887`.

Two independent permitted source families returned HTTP 200 and were archived with exact bytes and metadata:
- OpenFootball 2026/27 Premier League JSON: 55,359 bytes; payload SHA-256 `bb91f0ab3e8359df163bb9ec98549bfed85e200dd4c32f3bd606b5890d932dd2`.
- StatsBomb Open Data competition catalogue: 34,887 bytes; payload SHA-256 `e6cd42f5d8956d6aa30fb917ce8d4c3b3df1879a93f02f8feba820930a6971fa`. This was catalogue metadata only; no historical match/event data was imported.

Both sidecar manifests retain `UNVERIFIED`, `canonical_ingestion=false`, `prediction_use_authorized=true` and `training_use_authorized=true`. HTML-table/JSON-LD parsing and failure-report writing are implemented and tested. OpenLigaDB is not counted as independent while its upstream lineage question remains unresolved.

**Layer 2 — COMPLETE for the specified extraction-layer acceptance criteria.** This does not certify any target competition's freshness, completeness or fixture accuracy. Private use is permitted; preserve field-level uncertainty and do not treat `UNVERIFIED` as a permission hold.
