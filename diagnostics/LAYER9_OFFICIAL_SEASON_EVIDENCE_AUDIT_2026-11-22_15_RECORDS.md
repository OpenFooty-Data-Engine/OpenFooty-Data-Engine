# Layer 9 official season evidence audit — 22 November 2026 (15 records)

## Result

**Replicated audit:** [GitHub Actions run #45026963556](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45026963556)  
**Private artifact:** [#14755714940](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45026963556/artifacts/14755714940)  
**Artifact size:** 2,011,037 bytes  
**Status:** Success

The audit accepted all fifteen manually reviewed official competition-season records. It reused the previously qualified private qualification, probe and exact-sample artifacts. Probe-state and frozen-frame lineage validation passed. The workflow made zero provider requests.

## Identity-resolution change

Compared with the preceding successful replicated audit #45026524679:

| Measure | Previous | Current | Change |
|---|---:|---:|---:|
| Unresolved queue | 5,334 | 5,330 | -4 |
| Competition queue | 625 | 623 | -2 |
| Competition-season queue | 717 | 715 | -2 |
| Missing season metadata | 684 | 684 | 0 |
| Unverified identity items | 4,559 | 4,557 | -2 |
| Observed-but-unmapped season metadata | 33 | 31 | -2 |
| Identity-register entries | 173 | 177 | +4 |
| Held conflicts | 12 | 12 | 0 |
| Held uncertain | 45 | 45 | 0 |

The two newly audited records are:

- Tournament `11259`, competition `717`: Meridianbet 2. CFL, 2026/27 (Montenegro). Competition and season identities are evidence-supported.
- Tournament `46601`, competition `726`: Erovnuli Liga 2, 2026 (Georgia). Competition and season identities are evidence-supported.

Each record resolved one competition and one competition-season queue item. Both were previously observed-but-unmapped season records, so the missing-season metadata count did not change.

Current register status counts: 80 alias-resolved and 97 evidence-supported. Current entity counts: 46 competitions, 15 competition-seasons, 21 countries, 23 fixtures and 72 teams.

## Full evidence inventory

All 15 records are in `data/public_evidence/external_competition_season_evidence.json` and passed exact matching against the frozen 1,001-event sample's tournament ID, competition ID, native names and country:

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

The official sources establish competition-season identity only. Every record retains `independence_status=unknown`.

## Unchanged qualification blockers

- Source lineage validation: 52 source families, 55 source IDs, 309 observations, 15 multi-source cases, one probable shared-upstream family and one attribution lead.
- Verified independent source families: **0**.
- Observed-but-unmapped season metadata: **31**.
- Missing season metadata: **684**.
- Unverified identity items: **4,557**.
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

- Main commit audited: `9b52f663df1dea65916aa08081ec351ba04f489e`
- Frozen sample size: 1,001
- Frozen frame SHA-256: `d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec`
- External season evidence packet SHA-256: `372af5139c402ce32d43608311f4a1f9c760ea2aa1c5745223a0852f7af4c5be`
- Probe-state SHA-256: `d6a9fec71179b888dcfcb8be6a7090a3ff53b5e149b8208d39d953702809794d`
- Qualification source run: `44799888244`
- Sample seed: `20261121`
