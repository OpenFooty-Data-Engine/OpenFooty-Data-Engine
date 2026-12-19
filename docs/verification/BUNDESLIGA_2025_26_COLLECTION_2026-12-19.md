# Bundesliga 2025/26 collection and promotion

## Outcome

The 2025/26 Bundesliga season is now present in the canonical working dataset
with complete fixture and result counts.

| Measure | Result |
|---|---:|
| Source | `openfootball_football_json` |
| Source URL | `https://github.com/openfootball/football.json/blob/master/2025-26/de.1.json` |
| Raw payload SHA-256 | `17d0999db6281e6365823acdbce41a4f01dd469eac63e1f897e4e47c02906672` |
| Fixtures | 306 |
| Results | 306 |
| Completed fixtures | 306 |
| Teams | 18 |
| Half-time scores | 294 (12 source rows carry full-time only) |

The source is CC0 and is already approved for canonical ingestion. No
cross-provider identity mapping was approved or written.

## Why the first pass was short by 12 results

The 2025/26 file uses two score shapes:

- `"score": {"ft": [2, 1], "ht": [1, 0]}` for most matches;
- `"score": [0, 0]` for 12 matches.

The parser only accepted the object form. All 12 bare-list matches were
therefore treated as missing results. They were also all 0-0, which made the
defect look like a provider gap rather than a parser gap.

The parser now accepts a bare two-integer list as full time and leaves
half-time scores empty. The fix is covered by
`tests/test_openfootball_adapter.py::test_legacy_bare_score_list_is_a_completed_result`.

The corrected collection was written to a new quarantine directory and promoted
only after the raw payload SHA-256 matched. Existing canonical rows were kept
when their result content was identical; the 12 new results were added and the
fixture status was reconciled from `unknown` to `completed`.

## Promotion details

Commands used:

```bash
PYTHONPATH=src python -m openfooty.cli collect-openfootball \
  --config config/openfootball_bundesliga_2025_26.toml \
  --data-dir data/quarantine/openfootball_2025_26_v2 \
  --progress-file data/processed/openfootball_bundesliga_2025_26_progress_v2.json

PYTHONPATH=src python -m openfooty.cli promote-staged-openfootball \
  --staging-dir data/quarantine/openfootball_2025_26_v2 \
  --data-dir data/processed \
  --datasets results \
  --reuse-existing-entities

PYTHONPATH=src python -m openfooty.cli reconcile-fixture-status \
  --data-dir data/processed --output data/processed
```

The promotion filter is explicit. `--datasets results` prevents the historical
batch from rewriting competition metadata, and `--reuse-existing-entities`
keeps an existing canonical row only when its result content matches exactly.
A different score fails closed.

## Backtest position

`backtest-universe` now sees the 2025/26 season:

- 306 canonical fixtures;
- 306 provenanced results;
- 216 fixtures whose two teams each have at least ten prior results;
- 0 approved 2025/26 identity links;
- verdict: `blocked_identity`.

The remaining blocker is identity approval, not missing data. Fifteen of the
18 clubs already have approved 2026/27 OpenFootball links. Three clubs
(`1. FC Heidenheim 1846`, `VfL Wolfsburg`, `FC St. Pauli 1910`) have no
canonical team record in the current registry.

A proposal is recorded at
`diagnostics/BT_02_2025_26_IDENTITY_APPROVAL_PROPOSAL_2026-12-19.json`.
It contains 18 proposed decisions and does not modify the registry:

- 15 `LINK_EXISTING_CANONICAL_TEAM`;
- 3 `CREATE_CANONICAL_TEAM_AND_LINK`;
- decision `HOLD_FOR_OWNER_APPROVAL`.

No identity link is approved, no canonical UUID is allocated, and no backtest
corpus is built by this work.

## Completeness snapshot

The 2025/26 completeness report was written to
`diagnostics/BUNDESLIGA_2025_26_COMPLETENESS_2026-12-19.json`.

| Field | Present |
|---|---:|
| Fixtures | 306 |
| Kickoff date | 306 |
| Local kickoff time | 306 |
| Kickoff timezone | 306 |
| Completed status | 306 |
| Full-time scores | 306 |
| Half-time scores | 294 |
| Venue | 0 |
| Match-statistics fixtures | 0 |
| Approved identity links | 0 |

The broader snapshot report is
`data/processed/field_completeness_44518fc05c8ad95c.json`. It measures the
snapshot, not official verification or prediction readiness. The statistics
scope remains `SCOPE_EMPTY`, so no statistics coverage is claimed.

## What is not claimed

- No 2025/26 identity link is approved.
- No 2025/26 backtest or model-skill result is claimed.
- No half-time score is invented for the 12 source rows that provide only full
  time.
- No venue is invented.
- No provider conflict was silently overwritten.
