# Everton and Fulham 10-Match History Coverage Audit (2026-12-06)

## Executive Summary
No single existing provider artifact or approved source set within OpenFooty-Data-Engine currently contains the required 10 most recent completed matches for both Everton and Fulham, complete with valid kickoff, source IDs, canonical team IDs, competition/season, and usable home/away/goals/opponent-strength fields.

## Evidence Summary
*   **Fixture/Result Completeness:** Audits (e.g., `docs/PROGRESS_TRACKER.md`) show large sets of unreviewed fixture candidates (2,916 rows) lacking canonical IDs or confirmed schedules. Bounded sample validations (e.g., `docs/PRIORITY_EXECUTION_CHECKPOINT_2026-11-26.md`) confirm exact score agreements only on small, selected samples (e.g., 35 matches), not full recent team histories.
*   **Canonical Identity:** Identity resolution remains incomplete; 149 team IDs are single-name candidates, and no global remap for specific clubs like Everton/Fulham is confirmed as approved (e.g., `docs/EXECUTION_PRIORITIES_2026-11-29.md`).
*   **Data Requirements:** The project scope mandates current/previous season coverage, but the evidence shows reliance on unapproved candidates or historical snapshots lacking the required field completeness for recent history.

## Tactical/Statistics/Availability Evidence
*   **Statistics:** Layer 7 statistics validation is based on bounded samples (e.g., `docs/REVISED_FIXTURE_COVERAGE_PRIORITIES_2026-11-27.md` PRs #822, #823), not comprehensive recent team statistics.
*   **Availability:** Availability evidence relies on timestamped snapshots (`docs/EXECUTION_PRIORITIES_2026-11-28.md`), but this is not yet validated for reliable feature generation (e.g., `docs/EXECUTION_PRIORITIES_2026-11-28.md` lines 50-54).

## Artifact/Audit Citations
*   **Artifact IDs/Runs:** Artifact #15293800014 (retained fixture review packet) and run #46813183292 (offline integration test) are cited in `docs/PROGRESS_TRACKER.md`.
*   **Source Capability:** `docs/source_capability_matrix.v1.json` indicates historical data usability but flags future fixture rows as requiring row-level refresh (lines 185-187).
*   **Implementation Citation:** The requirement to preserve missing coverage is enforced by `config/project_scope.json` (line 34): "Preserve missing coverage; do not impute or silently extend beyond the two-season scope."
*   **Test Citation:** Offline qualification passed in workflow run [#46813183230] as noted in `docs/PROGRESS_TRACKER.md`.

**Conclusion:** Data is not ready for 10-match history feature calculation for Everton/Fulham based on current retained evidence. No patch is generated as validation failed.