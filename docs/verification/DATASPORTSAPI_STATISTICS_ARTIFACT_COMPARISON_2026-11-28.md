# Layer 7 — adjacent retained statistics artifact structure comparison

**Status: evidence-only; Layer 7 remains INCOMPLETE.**

## Source integrity

| Sample | Workflow run | Artifact | Fixtures | Raw payload hashes | Observations | Metric keys |
|---|---:|---:|---:|---:|---:|---:|
| Earlier | [45956895120](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45956895120) | 15178948035 | 11 | 11/11 | 1,433 | 50 |
| Later | [46112318603](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46112318603) | 15250780488 | 12 | 12/12 | 1,565 | 51 |

Archive SHA-256:
- Earlier: `ab82c084cabbb1930b29e19f0c7481c6223fe60c7b3c0f2ab885357d0b3b7eba`
- Later: `0fa7c493e854216ab593587a67de3116f8f00a3e3ff6ecaab06bddf10c8f9dcf`

All 23 raw response hashes matched their archived manifest values. The two samples contain distinct fixture IDs; this is a comparison of independent retained samples, not repeated measurements of the same fixtures.

## Structural findings

- 50 metric keys were shared.
- One key, `injuries`, was observed in the later sample but not the earlier sample.
- The later sample contains 1,565 observations, 132 more than the earlier sample.
- No previously observed key changed its provider-native `kind` in the later sample.

The `injuries` key appeared in 4/12 fixtures, only in group `matchOverview` and period `all`, as a provider-native `value` field. This is only a field-presence observation.

**It is not approved for player-availability mapping.** The label does not establish what the provider counts, its source of truth, unit, or relationship to pre-match player fitness. A missing key or zero value is not a fitness clearance.

## Decision and next work

- Retain `injuries` as an unqualified provider-native statistics key.
- Locate a metric-specific provider definition and compare it against an authoritative match-level source before assigning semantics.
- Keep player-availability evidence in Layer 8 separate from match-statistics fields.
- Preserve all existing official comparison conflicts and exclusions, including xG methodology exclusions.
- No provider calls, canonical writes, source promotion, feature activation, training, prediction or model-weight changes.

## Reproduction

```bash
python scripts/compare_datasportsapi_statistics_artifacts.py \
  earlier.zip later.zip \
  --output diagnostics/datasportsapi_statistics_artifact_comparison.json
```

The script verifies each raw manifest hash, compares metric-key presence/kinds/groups/periods and emits aggregate fixture/hash evidence. It never rewrites either archive.
