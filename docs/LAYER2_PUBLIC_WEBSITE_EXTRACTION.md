# Layer 2 — Public website extraction

## Implementation

`src/openfooty/website_extraction.py` provides a shared extractor for allowlisted HTTPS sources. It enforces source-control operation gates, exact host allowlists, robots.txt permission, same-host/same-scheme redirects, request pacing, bounded retries for transient failures, timeouts and response-size limits. It extracts JSON documents, JSON-LD script blocks and HTML tables.

Every successful extraction writes the exact response bytes to a source-specific raw-evidence directory and a sidecar manifest containing the requested/final URL, retrieval time, HTTP status, content type, SHA-256, byte count, parser version and explicit non-promotion flags. Failures are written as timestamped failure reports by the CLI. The extractor never normalizes records or writes canonical CSVs.

## Run

The source registry is `config/website_extraction_sources.toml`; each source must also pass `config/source_controls.json`.

```bash
openfooty-extract-public-source openfootball https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/en.1.json
openfooty-extract-public-source statsbomb https://raw.githubusercontent.com/statsbomb/open-data/master/data/competitions.json
openfooty-extract-public-source openligadb https://api.openligadb.de/getmatchdata/pl/2026
```

Output defaults to `data/quarantine/raw_website_evidence/<source_id>/`. Use `--evidence-dir` to select a different evidence directory. A successful fetch is an unverified observation only; the CLI explicitly records that canonical ingestion, training and prediction are not authorized.

## Source and rights boundaries

- OpenFootball JSON is a CC0 source-family candidate. This extractor captures the public raw document only; freshness, independent corroboration and prediction suitability remain separate gates.
- StatsBomb Open Data is independently published and permitted for non-commercial research within its attribution/logo and no-raw-redistribution terms. The live smoke target is only its competition catalogue; the catalogue is metadata, not a 2026/27 match feed. Do not import historical match/event data under the project current-season-only rule.
- OpenLigaDB is permitted for bounded quarantine collection under the existing source controls and its API access rules. It is a community-entered dataset; completeness, accuracy, upstream independence and downstream model use remain unresolved. Its observations stay quarantined and it is not counted as the second independent source.
- OpenFootball JSON and Football.TXT are one source family and do not count as independent sources.
- No SportsAPI Pro requests are made. No access controls, login walls, paywalls, CAPTCHAs or anti-bot controls are bypassed.

## Verification status

Unit tests cover JSON parsing, JSON-LD and table extraction, exact-byte preservation and hashing, HTTPS/host restrictions, robots denial, redirect restrictions, response limits, and transient retry behavior.

Layer 2 is not marked COMPLETE until two independent permitted source families have been extracted end-to-end and the remaining source-specific acceptance evidence is recorded. OpenLigaDB is not counted as independent while its upstream lineage question remains unresolved.
