# BT-05 forward corpus — 2026-12-16

## Result

The seven-day forward corpus is frozen for the run date `2026-12-16`.

| Measure | Result |
|---|---:|
| Fixtures in horizon | 97 |
| Ready packages | 0 |
| Blocked fixtures | 97 |
| Provider requests | 0 |
| Canonical writes | 0 |
| Model predictions | 0 |

- Manifest: `diagnostics/forward_corpus_2026-12-16_d3f3ca23bc06d753.json`
- Manifest SHA-256: `d3f3ca23bc06d7531704f7c63a7cf589b587d1b0bbf1ee85f12f23745dec6890`
- Window: `2026-12-16T08:00:00Z` to `2026-12-23T08:00:00Z`
- Per-fixture frozen records: `diagnostics/forward_corpus/2026-12-16/`

No fixture was marked ready merely because a fixture row exists.

## Block reasons

| Reason | Count |
|---|---:|
| `FIXTURE_IDENTITY_UNRESOLVED` | 97 |
| `SCHEDULE_UNCONFIRMED` | 97 |
| `INSUFFICIENT_HISTORY` | 89 |
| `LIFECYCLE_NOT_ELIGIBLE:completed` | 18 |
| `LIFECYCLE_NOT_ELIGIBLE:unknown` | 2 |
| `TEAM_NAME_NOT_UNIQUE` | 16 |

The two decisive gaps are:

1. No approved canonical fixture-identity registry exists at the supplied path.
2. No approved schedule-evidence registry exists at the supplied path.

Both are recorded explicitly. They are not inferred from the source status
field.

## What was not done

- No provider request was made.
- No canonical fixture or result was written.
- No prediction was generated.
- No package was overwritten. Each per-fixture record is content-addressed and
  frozen under the run date.

## Reproduction

```bash
openfooty build-forward-corpus \
  --now 2026-12-16T08:00:00Z \
  --team-registry data/identity/openfootball_2025_26_owner_approved_2026-12-19/identity_registry.v1.snapshot.json \
  --fixture-registry data/identity/no_such_fixture_registry.json \
  --schedule-evidence data/identity/no_such_schedule_evidence.json
```

The two missing registry paths are deliberate: they name the evidence that is
still required before a forward package can be called ready.
