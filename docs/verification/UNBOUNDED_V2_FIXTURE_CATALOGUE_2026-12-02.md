# Unlimited fixture acceptance — v2 catalogue regression

**Date:** 2 December 2026  
**Scope:** offline synthetic fixture-catalogue test; no natural collection  
**Implementation:** `src/openfooty/prediction_fixture_catalogue_v2.py`  
**Regression test:** `tests/test_prediction_fixture_catalogue_v2.py`

## Result

The v2 builder was exercised with 301 matching fixture rows in a synthetic retained CSV snapshot. The test validates the generated response against `fixture-selection-catalogue.v2.schema.json` and asserts:

- 301 matched candidates;
- 301 returned candidates;
- all 301 rows remain present in the response;
- zero selection-ready rows and 301 blocked rows because the team identity, fixture identity and schedule evidence registries are deliberately absent;
- no fixture-count truncation is applied.

This demonstrates that fixture volume is not a readiness criterion. The builder can return every matching candidate while preserving the independent fail-closed identity and schedule gates.

## Boundaries

This is an offline synthetic regression, not evidence that 301 live fixtures exist or that any candidate is approved. It does not test every possible input volume, every source adapter, or production storage. The catalogue search still has its configured source-calendar date horizon and current-season scope; those are search-scope controls, not daily fixture-count caps.

No provider calls, natural collection, canonical writes, identity approvals, schedule approvals, predictions, training, ledger writes or model-weight changes occurred.
