# Layer 9 official season evidence audit — 22 November 2026 (17 records)

## Result

**Replicated audit:** [GitHub Actions run #45027442772](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45027442772)  
**Private artifact:** [#14756026976](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45027442772/artifacts/14756026976)  
**Artifact size:** 2,012,796 bytes  
**Status:** Success

The audit accepted all seventeen manually reviewed official competition-season records. It reused the previously qualified private qualification, probe and exact-sample artifacts. Probe-state and frozen-frame lineage validation passed. The workflow made zero provider requests.

## Identity-resolution change

Compared with the preceding successful replicated audit #45026963556:

| Measure | Previous | Current | Change |
|---|---:|---:|---:|
| Unresolved queue | 5,330 | 5,326 | -4 |
| Competition queue | 623 | 621 | -2 |
| Competition-season queue | 715 | 713 | -2 |
| Missing season metadata | 684 | 684 | 0 |
| Unverified identity items | 4,557 | 4,555 | -2 |
| Observed-but-unmapped season metadata | 31 | 29 | -2 |
| Identity-register entries | 177 | 181 | +4 |
| Held conflicts | 12 | 12 | 0 |
| Held uncertain | 45 | 45 | 0 |

The two newly audited records are:

- Tournament `38566`, competition `1900`: Indian Super League, 2026/27. Competition and season identities are evidence-supported.
- Tournament `17034`, competition `11613`: Liga Hondubet Apertura, Apertura 2026. The competition identity is alias-resolved to Liga Hondubet; the phase-specific season identity is evidence-supported.

Each record resolved one competition and one competition-season queue item. Both were previously observed-but-unmapped season records, so the missing-season metadata count did not change.

Current register status counts: 81 alias-resolved and 100 evidence-supported. Current entity counts: 48 competitions, 17 competition-seasons, 21 countries, 23 fixtures and 72 teams.

## Full evidence inventory

All 17 records are in `data/public_evidence/external_competition_season_evidence.json` and passed exact matching against the frozen 1,001-event sample's tournament ID, competition ID, native names and country:

1. TFF U17 Gelişim Ligi, 2. Grup — 2026/27
2. Isthmian South East — 2026/27
3. Bayernliga Nord — 2026/27
4. FKF Kenyan Premier League / SportPesa League — 2026/27
5. Swiss Super League / Brack Super League — 2026/27
6. Scottish Premiership / William Hill Premiership — 2026/27
7. Eliteserien — 2026
8. Allsvenskan — 2026
9. SuperLiga României — 2026/27
10. Taça de Portugal — 2026/27
11. Mozzart Bet Superliga — 2026/27
12. NIFL Premiership / BOYLE Sports Premiership — 2026/27
13. Ghana Premier League — 2026/27
14. Meridianbet 2. CFL — 2026/27
15. Erovnuli Liga 2 — 2026
16. Indian Super League — 2026/27
17. Liga Hondubet, Apertura — Apertura 2026

The official sources establish competition-season identity only. Every record retains `independence_status=unknown`.

## Unchanged qualification blockers

- Source lineage validation: 52 source families, 55 source IDs, 309 observations, 15 multi-source cases, one probable shared-upstream family and one attribution lead.
- Verified independent source families: **0**.
- Observed-but-unmapped season metadata: **29**.
- Missing season metadata: **684**.
- Unverified identity items: **4,555**.
- Held conflicts: 12; held uncertain: 45.
- Event-context evidence: 309 observations — 85 same-event, 7 rescheduled-same-event, 18 different-event, 24 insufficient-context and 175 not assessed. Ninety-two observations are identity-eligible.
- Field verification: 42/1,001 fixtures have all six fields checked; 959 have no checked fields. There are 252 populated and 5,754 pending field outcomes. Field estimates remain not estimable.
- `prediction_ready=false`.

## Safety boundary

- `provider_requests_attempted=0`
- `canonical_ingestion=false`
- `model_use_authorized=false`

No source family was promoted to verified independent. No ingestion, prediction or model training was enabled.

## Provenance

- Main commit audited: `c0e0224355baab99d79a141906455bbad458521f`
- Frozen sample size: 1,001
- Frozen frame SHA-256: `d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec`
- External season evidence packet SHA-256: `c849c0eaf47733568e051cb074572d4ebc6c2d4d62d342a76db537c03b075e27`
- Probe-state SHA-256: `d6a9fec71179b888dcfcb8be6a7090a3ff53b5e149b8208d39d953702809794d`
- Qualification source run: `44799888244`
- Sample seed: `20261121`
