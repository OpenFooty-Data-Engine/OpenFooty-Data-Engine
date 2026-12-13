# Layer 3 — canonical target competition registry and coverage report

## Purpose

`config/target_competitions.toml` is the canonical registry for the 20 competitions listed in `PROJECT_GUIDELINES.md`. Each target has a stable internal competition ID, a unique season ID, an explicit source-assessment decision, a short evidence-based assessment, and references to the supporting source review.

The registry is not a provider activation list. In particular:

- `CANDIDATE_*` entries remain candidates, not qualified feeds.
- OpenLigaDB remains quarantine-only.
- Stale OpenFootball candidates remain stale/unverified.
- Rights-held/manual-reference targets remain outside automated collection.
- FIFA World Cup 2026 is identified as a 2026 tournament, not silently treated as a 2026/27 domestic season.
- AFCON 2027 qualifier information is not treated as a published finals fixture list.
- No source IDs are fuzzy-matched. `coverage_ids` are explicit observed competition identifiers from existing source-specific datasets.

## Run the coverage report

From the repository root, run:

```bash
python -m openfooty.cli target-coverage-report \
  --data-dir data/processed \
  --output data/processed/target_competition_coverage.json \
  --season 2026-27
```

Or, after installing the package:

```bash
openfooty target-coverage-report --data-dir data/processed
```

The report always lists all 20 configured targets, even when the local CSV snapshot is empty. It reports separately:

- configured competition count and documented assessment count;
- competitions with any observed rows and those with no observed rows;
- observed dataset cells/rows;
- verified, held and stale dataset-cell counts;
- the exact source-native competition IDs that matched each target.

`NOT_OBSERVED` means no matching row exists in the supplied local snapshot; it does not mean no source exists. `OBSERVED_UNVERIFIED`, `HELD_OR_MIXED` and `STALE_OR_MIXED` never count as verified coverage. Even `VERIFIED_CELLS_PRESENT` only describes the explicit verification status of the observed dataset cells; it does not approve an entire competition or source for prediction.

## Current evidence boundary

The source assessment documents 15/20 target competitions with current-season source candidates in the reviewed matrices. This is discovery coverage only. Several candidates are stale, quarantined, contaminated, incomplete or rights-held. The five gap investigations found official current-season references for Segunda División, Serie B, Ligue 2, Saudi Pro League and AFCON 2027, but they did not approve automated reuse. No candidate has been promoted by this registry.

The report must be generated against the intended local CSV snapshot to obtain actual observed coverage. An empty snapshot correctly reports 20 configured targets and zero observed competitions.

## Acceptance

Layer 3 is complete when the 20 target competitions and season identities are unambiguous, every target has a documented source assessment, the report keeps configured coverage distinct from observed coverage, and the CLI plus automated tests pass. Source qualification, fixture verification and prediction readiness remain separate layer gates.
