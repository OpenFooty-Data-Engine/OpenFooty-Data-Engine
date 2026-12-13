# Layer 7 — DataSportsAPI provider metric semantics inventory

**Status: INCOMPLETE.** This is a structural audit of already-retained raw payloads, not official metric-equivalence qualification.

## Source integrity

- Workflow run: [#45956895120](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45956895120)
- Artifact ID: `15178948035`
- Artifact SHA-256: `ab82c084cabbb1930b29e19f0c7481c6223fe60c7b3c0f2ab885357d0b3b7eba`
- 11 raw response files; all 11 manifest SHA-256 values recomputed successfully.
- 11 fixtures across 11 competitions; 1,433 nested observations and 50 distinct provider-native metric keys.

The archived report's derived summary still says zero statistic entries. The raw payloads remain the evidence baseline; the archived ZIP and its report were not modified.

## Metric-shape findings

| Provider-native kind | Distinct keys | Interpretation |
|---|---:|---|
| `value` | 43 | Provider labels this a value; unit/definition still needs qualification |
| `ratio` | 7 | Provider supplies a numerator in `value` and denominator in `total`; the metric-specific denominator population remains unverified |

The seven `ratio` keys are: `accurateCrosses`, `accurateLongBalls`, `aerialDuelsWon`, `finalThirdPhaseStatistic`, `groundDuelsWon`, `successfulDribbles` and `tacklesWon`.

All seven ratio keys have home and away totals in the retained observations. The provider's published [match-statistics contract](https://datasportsapi.com/docs/fixtures/statistics/) demonstrates the ratio structure with `value` as the numerator and `total` as the denominator (for example, long balls completed out of attempted long balls). This clarifies the generic response shape; it does **not** establish the metric-specific population counted by `total` for each of the seven keys, nor prove equivalence with another provider's event definitions.

No metric key changes provider kind within this 11-fixture sample. The provider's `higherIs` metadata is retained as source metadata, not adopted as a model utility direction.

## Coverage and semantic cautions

- Period labels observed: `all`, `period1`, `period2`. Exact boundaries and stoppage-time treatment are not established by this inventory.
- Display strings show integers, percentages, decimal values, kilometre hints and fraction-plus-percentage forms. These are display-shape observations, not validated unit contracts.
- Some fields are sparse: for example, `errorsLeadingToGoal` occurs in only four fixtures and `accurateThroughBalls` in five. Missing metric observations are not zero.
- Several provider keys are exposed in more than one group (for example, `saves`, `tackles` and `totalShots`). Group placement is retained and must not be discarded when mapping fields.
- Expected-goals fields remain excluded from cross-source equivalence unless methodology and provider definition are documented and comparable.
- Existing official comparison conflicts (including the Napoli and St. Pauli split conflicts) remain unchanged.

## Reproduction

Run the offline inventory against the retained artifact:

```bash
python scripts/audit_datasportsapi_metric_semantics.py \
  datasportsapi-fixture-statistics-45956895120.zip \
  --output diagnostics/datasportsapi_metric_semantics_inventory.json
```

The script verifies each raw payload hash and emits the full per-key inventory: provider key/name/kind, groups, periods, fixture and observation counts, home/away value types, total-field coverage and display classes. It also records the provider documentation URL and the date on which its generic ratio structure was checked.

## Decision

- Layer 7 metric semantics remain **INCOMPLETE**.
- The generic ratio value/total structure is documented; metric-specific denominator populations and official equivalence remain unresolved.
- No official equivalence, accuracy, completeness or prediction readiness is claimed.
- No provider calls, canonical ingestion, feature activation, scoring, training, prediction or model-weight changes occurred.
