# OpenFooty Data Engine — agent notes

## Commands

- Run tests: `python -m pytest -q`
- Compile changed modules: `python -m py_compile <files>`
- CLI help: `PYTHONPATH=src python -m openfooty.cli --help`
- Completeness: `PYTHONPATH=src python -m openfooty.completeness --data-dir data/processed --output diagnostics`
- Backtest universe: `PYTHONPATH=src python -m openfooty.backtest_universe --data-dir data/processed --output diagnostics`
- ESPN statistics ingest: `PYTHONPATH=src python -m openfooty.espn_statistics_ingestion --artifact <export> --data-dir data/processed --output data/processed`

## Data safety rules

- The ESPN canonical statistics scope is empty by design. Do not approve pairs
  to make a pipeline look complete.
- `config/espn_statistics_canonical_scope.proposed.v1.json` is a proposal, not
  an approval. `load_scope` rejects it.
- Never write canonical rows from a zero-row or blocked collection report.
- A zero-evaluable backtest universe is `BLOCKED_*`, not success.
- DataSportsAPI is retired and `ENTITLEMENT_BLOCKED`. Cornerflick is held for
  written permission. LiveScoreFootball is an ESPN mirror hold.
- Preserve zero values. `str(value or "")` turns `0` into an empty string.

## Verification entry points

- `tests/test_espn_statistics_ingestion.py`
- `tests/test_espn_match_statistics.py`
- `tests/test_espn_match_summaries.py`
- `tests/test_completeness.py`
- `tests/test_backtest_universe.py`
- `tests/test_quarantine_promotion.py`

## Historical season collection

- The 2025/26 Bundesliga source file uses a bare `score: [home, away]` list for
  12 matches. `OpenFootballAdapter` accepts both that legacy form and the
  `score: {ft, ht}` object form. Do not treat bare-list zero scores as missing.
- Historical collection catalogue:
  `config/openfootball_bundesliga_2025_26.toml`.
- `promote-staged-openfootball --datasets results --reuse-existing-entities`
  keeps an existing result only when its content matches and fails closed on a
  different score. It never rewrites competition metadata.
- The 2025/26 identity proposal was approved on 2026-12-19:
  `diagnostics/BT_02_2025_26_IDENTITY_APPROVAL_DECISION_2026-12-19.json`.
  The approved snapshot is
  `data/identity/openfootball_2025_26_owner_approved_2026-12-19/identity_registry.v1.snapshot.json`.
  The base 2026/27 seed snapshot is unchanged.
- `backtest-universe` defaults to the approved 2025/26 snapshot. A 2026/27
  target may use 2025/26 history; a 2025/26 target uses in-season history only.
