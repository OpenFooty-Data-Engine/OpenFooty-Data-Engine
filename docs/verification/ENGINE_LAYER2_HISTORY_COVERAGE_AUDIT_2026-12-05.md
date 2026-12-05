# Engine Layer 2 History Coverage Audit (2026-12-05)

**Scope Confirmation:** The engine operates strictly within the current and immediately preceding season, as defined in `config/project_scope.json` (Binding season scope: 25 November 2026). The model form window is strictly 10 matches (latest 5 @ 60%, preceding 5 @ 40%), as per `config/project_scope.json`.

**Audit Findings (Based on Retained Evidence):**

1. **Ten-Match Per-Team History:** The scope allows for this, but evidence of *complete* 10-match history for all teams in the active scope is not quantified in the provided artifacts. The `docs/PROGRESS_TRACKER.md` mentions 760 history inputs in one build, but this is not a per-team count.
2. **Match-Stat Coverage:** `config/project_scope.json` requires `available_match_statistics` for the current season and `match_statistics_where_available` for the previous. The provided evidence does not quantify the *coverage* (i.e., which specific stats are present vs. missing) across the 2,916 reviewed fixtures.
3. **Opponent-Strength Evidence:** This relies on historical performance data from the previous season. Evidence confirms previous season data is in scope, but no specific metric or calculation for 'opponent strength' is demonstrated or quantified in the provided files.
4. **Strict Pre-Kickoff Cutoff:** The review packet in `docs/PROGRESS_TRACKER.md` shows 329 exact-kickoff candidates out of 380 reviewed rows, and 51 blocked kickoff conflicts. This indicates a mechanism for cutoff/validation exists, but a strict, automated *enforcement* report is not present.
5. **Latest-5/Previous-5 60/40 Support:** Confirmed by `config/project_scope.json` (`latest_five_weight: 0.6`, `preceding_five_weight: 0.4`).
6. **Provenance and Conflicts:** Provenance is maintained (e.g., source URLs, artifact SHAs in `docs/PROGRESS_TRACKER.md`). Conflicts (e.g., 51 kickoff conflicts, 12 mismatch outcomes) are recorded.

**Summary of Evidence Status:**
*   **Implemented Behavior:** Scope adherence (2 seasons, 10-match form), provenance tracking, conflict logging (kickoff/mismatch). (Cited: `config/project_scope.json`, `docs/PROGRESS_TRACKER.md`).
*   **Missing Evidence:** Quantified per-team 10-match history, detailed match-stat coverage matrix, explicit opponent-strength calculation evidence. (Cited: `docs/PROGRESS_TRACKER.md` lacks this detail).
*   **Proposed Work:** Develop a deterministic report (per E1/E4 in `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md`) to quantify match-stat coverage and per-team history against the retained evidence set.

**Test Status:**
*   Checks Run: Engine tests/lint and offline qualification passed in workflow runs [#46812745460] and [#46812745514] (Cited: `docs/PROGRESS_TRACKER.md`).
*   Checks Not Run: Full match-stat coverage validation, opponent-strength calculation verification, and automated 10-match history completeness check against the retained artifact.
