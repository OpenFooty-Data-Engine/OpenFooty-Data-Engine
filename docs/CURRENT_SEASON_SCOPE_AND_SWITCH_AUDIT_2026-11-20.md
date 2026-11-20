# Current-season-only collection and source-switch coverage — 2026-11-20

## Binding season rule

The active collection season is **2026/27** (season start year 2026). The engine must not download, normalize, append, or promote match/statistical payloads from earlier seasons into active datasets. Historical catalogue metadata may be inspected only to establish whether a provider has a current-season offering; historical match, event, lineup, 360, result, and statistics payloads are out of scope.

If a provider has no 2026/27 dataset, record that gap. Do not substitute 2025/26 or an older season. Missing values stay missing. Stale, disputed, or rights-held current-season observations remain held.

The machine-readable policy is `config/season_scope.json`.

## Provider-by-provider scope

| Provider | Current-season target | Present evidence and decision |
|---|---|---|
| OpenFootball JSON | 2026-27 paths in `config/openfootball_competitions.toml` | Parser and collector exist. Freshness/completeness still need rechecking before downstream acceptance. |
| OpenFootball Football.TXT | 2026-27 paths in `config/openfootball_text_candidates.toml` | Separate quarantine dataset. Prior audit found some files stale against the 14-day gate; no automatic promotion. |
| OpenLigaDB | Provider season parameter 2026 | 2026 observations only; quarantine collection/reconciliation only. Existing La Liga contamination, stale statuses and UEFA result conflicts remain held. |
| OpenMatchday | `fixtures_2627.csv` Premier League sample | Current-season sample only. Aggregated upstream lineage and rights remain unresolved; qualification is not ingestion permission. |
| 11footy | Release label 2026/27 | EPL archive has been structurally audited, but upstream lineage, signer identity and intended-use rights remain unresolved. No ingestion/training/prediction. |
| StatsBomb Open Data | 2026/27 only | The pinned catalogue contains 80 competition-season rows and **zero 2026/27 rows**. No historical match/event/lineup/360 payloads will be downloaded. |
| OpenFootAPI | Current-season feed not approved | Public demo remains qualification-only; no production ingestion. Do not use Developer-tier paid features. |
| openplay | Current-season offering not established | Last bounded probe returned HTTP 404 for both documentation URLs. No import. |
| WorldCup26 | 2026 tournament | Latest fixtures and standings probes returned HTTP 500. No import until source recovers and lineage/rights are qualified. |
| Football-Data.co.uk | 2026/27 only if explicitly identified | Local CSV structural audit only; no automated download. Written permission remains required for automation/model training. |

The StatsBomb catalogue check was performed against pinned commit `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`; a direct filter for 2026/2027 season labels returned zero rows. The catalogue is not itself a reason to download historical payloads.

## Switch contract

The global master switch now governs the previously separate OpenFootball collector as well as the eight candidate sources. OpenFootball has its own independent source switch in `config/source_controls.json`:

- `collection` controls the current-season OpenFootball JSON collector.
- `quarantine_collection` controls the separate Football.TXT candidate collector.
- Turning OpenLigaDB OFF must not disable OpenFootball if OpenFootball is ON.
- Turning OpenFootball OFF must not disable OpenLigaDB if OpenLigaDB is ON.
- Global OFF blocks both, regardless of individual switches.
- The CLI checks the runtime switch before starting Git retrieval and emits a machine-readable skipped/blocked result with zero provider requests.
- The daily collection workflow checks the OpenFootball switch before its collection step and writes an explicit skip to the Actions summary.

The existing eight-candidate switch suite already covers global OFF/no transport, per-source OFF/no transport, ON/mock transport, operation allowlists and source isolation. This change adds OpenFootball runtime OFF/ON coverage and workflow gate checks. CI must pass before the switch expansion is considered verified.

## Acceptance boundary

This change enforces source gating for OpenFootball and records the season policy. It does **not** qualify held sources, refresh stale files, resolve identity conflicts, or make any provider prediction-ready. No live provider collection is part of this PR. The current-season data coverage report must count only 2026/27 observations and must separately report unavailable, stale, held, and verified coverage.
