# Verification Note: Unbounded V2 Fixture Catalogue

**Updated:** 2026-12-03  
**Status:** Awaiting current-main PR checks

## Regression covered

The test invokes the actual `build_fixture_selection_catalogue_v2` builder using a retained synthetic CSV expanded to 301 matching fixture rows. It asserts that:

- all 301 matching candidates are counted and returned;
- no fixture-count cap truncates the catalogue;
- when identity and schedule evidence registries are absent, all 301 candidates remain blocked;
- `selection_ready_count` remains zero and every row has `selection_ready=false`;
- the response still validates against the v2 JSON Schema.

The same test module uses a deterministic lowercase SHA-256 derived from the synthetic provider-native source-record payload for the canonical identity fixture. A deliberate mismatched hash remains a negative test and must continue to block identity selection.

## Safety boundary

This is an offline regression only. It does not call providers, perform natural collection, approve identities, promote canonical fixtures, write production databases or ledgers, activate model inputs, change model weights, train, or predict. No fixture-count cap is introduced.

## Validation

The original draft PR's tests passed on its earlier head, but that branch had fallen behind main. This replacement PR is based on current main and must pass the current required checks before this note is marked verified.
