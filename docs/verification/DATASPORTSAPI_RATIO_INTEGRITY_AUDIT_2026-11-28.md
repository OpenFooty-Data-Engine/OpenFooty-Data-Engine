# DataSportsAPI ratio-statistics integrity audit — 28 November 2026

## Decision

**Retained ratio arithmetic and period reconciliation pass for this 12-fixture sample. Layer 7 metric qualification remains incomplete.** This audit validates internal consistency only; it does not establish the real-world meaning of each denominator, official metric equivalence, provider independence or prediction readiness.

## Retained artifact and integrity

- Workflow run: [#46112318603](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46112318603)
- Artifact ID: \`15250780488\`
- Archive SHA-256: \`0fa7c493e854216ab593587a67de3116f8f00a3e3ff6ecaab06bddf10c8f9dcf\`
- Raw response files: 12; manifest hashes independently recomputed: **12/12**
- Fixtures with ratio observations: 12
- Ratio observations: 228 across seven provider-native keys
- Home/away side values: 456

The archive was downloaded and replayed offline. No new provider requests were made and no retained bytes were changed.

## Arithmetic checks

The provider's public contract describes a \`ratio\` as successes in \`value\` over attempts in \`total\`; the data-model reference also distinguishes these from \`…Percentage\` fields whose values are already on a 0–100 scale. The references do not specify the precise event population counted in \`total\` for every football metric.

For all 456 side values in this sample:

- \`value\` and \`total\` are finite numeric values.
- No negative numerator or denominator was observed.
- No numerator exceeded its denominator.
- Every displayed percentage was parseable; maximum absolute difference from \`100 × value / total\` was 0.5 percentage points, consistent with whole-percentage display rounding.
- One \`accurateCrosses\` home observation was \`0/0 (0%)\`. It is retained as a zero-denominator observation, not treated as a measured 0% success rate.

## Period reconciliation

For six keys, each of the 12 fixtures contained \`all\`, \`period1\` and \`period2\` observations. Both numerator and denominator were checked separately for home and away:

| Metric key | Fixtures checked | Side-level checks | Result |
|---|---:|---:|---|
| \`accurateCrosses\` | 12 | 24 | Exact additivity |
| \`accurateLongBalls\` | 12 | 24 | Exact additivity |
| \`aerialDuelsWon\` | 12 | 24 | Exact additivity |
| \`groundDuelsWon\` | 12 | 24 | Exact additivity |
| \`successfulDribbles\` | 12 | 24 | Exact additivity |
| \`tacklesWon\` | 12 | 24 | Exact additivity |
| \`finalThirdPhaseStatistic\` | 0 | 0 | Not testable: only \`all\` was present |

Across the six period-split keys, **144/144** side-level numerator-and-denominator checks reconciled exactly. This does not prove the provider's half-period boundary convention or stoppage-time handling; it establishes only that the retained \`all\` totals equal the sum of the two retained half-period totals.

## Provider-native inventory

| Key | Provider label | Group | Observations | Periods |
|---|---|---|---:|---|
| \`accurateCrosses\` | Crosses | \`passes\` | 36 | all, period1, period2 |
| \`accurateLongBalls\` | Long balls | \`passes\` | 36 | all, period1, period2 |
| \`aerialDuelsWon\` | Aerial duels | \`duels\` | 36 | all, period1, period2 |
| \`finalThirdPhaseStatistic\` | Final third phase | \`passes\` | 12 | all only |
| \`groundDuelsWon\` | Ground duels | \`duels\` | 36 | all, period1, period2 |
| \`successfulDribbles\` | Dribbles | \`duels\` | 36 | all, period1, period2 |
| \`tacklesWon\` | Tackles won | \`defending\` | 36 | all, period1, period2 |

The machine-readable output preserves each raw hash check, fixture ID, per-key observation counts, period-additivity results, and invariant failures: \`data/verification/datasportsapi_ratio_integrity_2026-11-28.json\`.

## Reproduction

\`\`\`bash
python scripts/audit_datasportsapi_ratio_integrity.py \\
  datasportsapi-fixture-statistics-46112318603.zip \\
  --output diagnostics/datasportsapi_ratio_integrity_2026-11-28.json
\`\`\`

The offline script checks archive-manifest hashes, finite/non-negative numerator and denominator values, \`value <= total\`, percentage-display arithmetic, zero-denominator handling, and exact numerator/denominator additivity across \`all\` versus \`period1 + period2\`. Synthetic regression tests cover both a passing sample and deliberately invalid data.

## Limitations and controls

- The metric-specific attempt population remains unverified for all seven keys.
- \`finalThirdPhaseStatistic\` lacks half-period observations in this sample.
- The \`0/0 (0%)\` display is not evidence of a 0% success rate; it has no attempts.
- Exact period arithmetic does not establish the period boundary or source event-coding rules.
- No official equivalence, source independence, completeness or feature readiness is inferred.
- No canonical ingestion, source promotion, model feature activation, training, prediction or weight change occurred.

**Layer 7 remains INCOMPLETE.** The next gate is metric-specific denominator definition and independent official comparison, not another generic arithmetic check.
