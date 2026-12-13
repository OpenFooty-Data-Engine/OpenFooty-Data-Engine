# Layer 9 official season evidence audit — 22 November 2026 (19 records)

## Result

**Replicated audit:** [GitHub Actions run #45028990320](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45028990320)  
**Private artifact:** [#14757215955](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45028990320/artifacts/14757215955)  
**Artifact size:** 2,014,632 bytes  
**Artifact SHA-256:** `d9b4fde43135841f814c6e0e303c0f2c398588bac88aca8e78dadb59b91fc94f`  
**Status:** Success

The replicated audit accepted all nineteen manually reviewed official competition-season records. It reused the previously qualified private qualification, probe and exact-sample artifacts. Probe-state and frozen-frame lineage validation passed. The workflow made zero provider requests.

## Identity-resolution change

Compared with the preceding successful replicated audit #45027442772 (17 records):

| Measure | Previous | Current | Change |
|---|---:|---:|---:|
| Unresolved queue | 5,326 | 5,322 | -4 |
| Competition queue | 621 | 619 | -2 |
| Competition-season queue | 713 | 711 | -2 |
| Missing season metadata | 684 | 684 | 0 |
| Unverified identity items | 4,555 | 4,553 | -2 |
| Observed-but-unmapped season metadata | 29 | 27 | -2 |
| Identity-register entries | 181 | 185 | +4 |
| Held conflicts | 12 | 12 | 0 |
| Held uncertain | 45 | 45 | 0 |

The two newly audited records are:

- Tournament `4429`, competition `772`: Uzbekistan Super League, 2026. The official Uzbekistan Professional Football League (PFL.UZ) match report confirms the sampled Xorazm–Buxoro fixture; its official season announcement and 2026 regulations support the calendar-year season.
- Tournament `193725`, competition `36439`: Liga A2 Amateur, 2026/27. The official Amateur Football League fixture schedule confirms JDT Academy vs KGKU FC on 21 November 2026; the AFL's official season announcement identifies Liga A2 Amateur 2026/27 and the organizer.

Each record resolved one competition and one competition-season queue item. Both were previously observed-but-unmapped season records, so the missing-season metadata count did not change.

Current register status counts: **82 alias-resolved** and **103 evidence-supported**. Current entity counts: **50 competitions, 19 competition-seasons, 21 countries, 23 fixtures and 72 teams**.

## Full evidence inventory

All 19 records are in `data/public_evidence/external_competition_season_evidence.json` and passed exact matching against the frozen 1,001-event sample's tournament ID, competition ID, native names and country:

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
18. Uzbekistan Super League — 2026
19. Liga A2 Amateur — 2026/27

The official sources establish competition-season identity only. Every record retains `independence_status=unknown`.

## Unchanged qualification blockers

- Source lineage validation: 52 source families, 55 source IDs, 309 observations, 15 multi-source cases, one probable shared-upstream family and one attribution lead.
- Verified independent source families: **0**.
- Observed-but-unmapped season metadata: **27**.
- Missing season metadata: **684**.
- Unverified identity items: **4,553**.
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

- Main commit audited: `c1af8114811dd84770eac1b06b68fd2533898b23`
- Frozen sample size: 1,001
- Frozen frame SHA-256: `d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec`
- External season evidence packet SHA-256: `bf21c4a50aa3255a4f5e2437dc8f457c0a2bc93f39ce64c05eb8522c66419a68`
- Probe-state SHA-256: `d6a9fec71179b888dcfcb8be6a7090a3ff53b5e149b8208d39d953702809794d`
- Qualification source run: `44799888244`
- Sample seed: `20261121`
