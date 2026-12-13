# API Ninjas multi-date future-fixture trial — 27 November 2026

**Result: completed successfully; provider remains unqualified.**

[GitHub Actions run #21](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46052427098) queried 21 competition codes on each of three consecutive dates (28–30 November 2026). All 63 requests completed without errors or rate limiting.

## Results

| Provider-local query date | Scheduled fixtures | Competitions returning fixtures |
|---|---:|---:|
| 28 Nov 2026 | 67 | 15 / 21 |
| 29 Nov 2026 | 43 | 13 / 21 |
| 30 Nov 2026 | 9 | 6 / 21 |
| **Total observations** | **119** | — |

All 119 observations had a provider fixture ID and both provider team IDs. The trial found 119 unique fixture IDs, no duplicate IDs across date queries, no missing/non-UTC kickoff timestamps, and no query-date/provider-date mismatches. Every returned fixture was marked `scheduled`.

The 90-fixture daily target was **not** met on any sampled date. Three dates are a bounded sample, not evidence of sustained daily coverage.

### Competition totals

| Competition code | Fixtures |
|---|---:|
| Bundesliga | 8 |
| Bundesliga 2 | 7 |
| Championship | 11 |
| EPL | 9 |
| Eredivisie | 8 |
| La Liga | 9 |
| La Liga 2 | 10 |
| Ligue 1 | 8 |
| MLS | 6 |
| Primeira Liga | 8 |
| Saudi Pro League | 3 |
| Scottish Premiership | 6 |
| Serie A | 9 |
| Serie B | 10 |
| Süper Lig | 7 |
| AFCON, Ligue 2, UCL, UECL, UEL, World Cup | 0 |

## Interpretation

**Positive:** The source returned 119 scheduled observations over three dates, with stable provider IDs in the sample, both team IDs, and timezone-aware UTC kickoff values. No request failed or hit a rate limit.

**Limitations:** The trial does not establish canonical team identity matching, independent corroboration, fixture rescheduling/cancellation behavior over time, or reliable 90+ daily coverage. An empty competition/date response is not proof that the competition is unsupported.

## Decision

API Ninjas remains a **promising, unqualified future-fixture candidate**. No canonical ingestion, production source-priority change, or prediction use is enabled.

Next: reconcile all 119 fixtures to canonical OpenFooty teams; independently corroborate a sample; collect repeated snapshots to test lifecycle changes; then expand the date sample to measure daily coverage.

## Run evidence

- Workflow: [run #21](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46052427098)
- Artifact: `api-ninjas-multidate-trial-46052427098` (retained until 27 December 2026)
- Artifact SHA-256: `0f9d4e71291df3b7b82f0ff37e187ea55d6f66b4dc30a2ce945c0cf0d4ffe3f6`
- Full raw qualification output remains in the workflow artifact; the machine-readable summary is stored alongside this report.
