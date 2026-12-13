# UEFA first-party fixture collection

## Scope and safety

This capability is a manually invoked, read-only diagnostic collector for UEFA's public match API. It is not a production fixture provider and does not approve competition, season, team or fixture identities.

The collector is deliberately quarantine-only. It records source payload/page SHA-256 hashes, bounded pagination, stable event and participant identifiers, competition/season scope, timezone-aware kickoffs, duplicate diagnostics and reconciliation evidence. Every occurrence of a duplicated event ID or natural fixture key is excluded from the eligible event list and retained in the duplicate quarantine output.

## Operation

- Trigger: GitHub Actions `workflow_dispatch` only
- Source: UEFA first-party match API
- Season: 2026/27 (season year 2027)
- Maximum: 10 records per page, at most 16 pages per competition, 48 requests per invocation
- Output: downloadable workflow artifact under `reports/uefa/`
- Permissions: repository contents read-only; no pushes or database credentials

## Source-control gate

The collector calls the existing source-control permission gate before any network request. The UEFA source switch remains disabled and its status remains `ASSESSMENT_REQUIRED` in the canonical source-controls file. Therefore a manual invocation fails closed until the project owner separately authorizes that source switch. This PR does not modify source controls or activate collection.

## Explicit exclusions

No scheduled or recurring collection, canonical fixture ingestion, identity approvals, production database writes, predictions, training, model-weight changes or ledger writes are performed. A successful technical collection, if later authorized, remains diagnostic evidence only.
