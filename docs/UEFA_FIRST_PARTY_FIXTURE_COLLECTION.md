# UEFA first-party fixture collection

## Scope

The collector retrieves the public UEFA match API for the 2026/27 UEFA Champions League, Europa League and Conference League. It uses bounded pagination (limit 10, at most 16 pages per competition; 48 requests maximum per run), preserves response hashes, requires timezone-aware kickoff timestamps, checks duplicate event IDs/natural keys and reconciles the 72-fixture Europa/Conference League official reference sample.

The Europa League competition ID 2 is included as a technical candidate because the earlier ID 3 query returned an empty array. The daily report must establish whether ID 2 returns a complete 2026/27 season. Empty or incomplete competition results remain visible and fail the technical pass.

## Operation

- Source: uefa
- Endpoint: https://match.uefa.com/v5/matches
- Season: 2027
- Schedule: daily at 04:40 UTC
- Output: normalized fixtures, page-level SHA-256 hashes, pagination counts and 72-fixture reference reconciliation
- Report destination: diagnostics-reports/uefa/YYYY/MM/DD/
- Use boundary: quarantine only; no canonical ingestion, prediction, training or ledger writes

The project owner authorizes public and commercial use of publicly accessible source data. The collector still respects the source switch, API limits and record-level technical gates.

## Production limitations

A successful API collection does not by itself approve canonical team identities, lifecycle states or provider independence. UEFA's relationship to third-party provider upstreams remains unverified. UCL/UEL/UECL competition IDs and full pagination must be confirmed by the collected report. Match statistics, lineups and events require separate qualification.
