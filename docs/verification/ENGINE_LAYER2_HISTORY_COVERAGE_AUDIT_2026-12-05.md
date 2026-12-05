# Engine Layer 2 History Coverage Audit (2026-12-05)

## Scope & Constraints Adherence
- **Binding Season Scope (Current/Previous):** Confirmed via `config/project_scope.json` (2 seasons). Active collection scope is limited to current and immediately preceding season.
- **Model Form Window:** Confirmed via `config/project_scope.json` (Latest 5 @ 60%, Previous 5 @ 40%). Policy mandates preserving shortfall if < 10 matches.
- **Provenance:** Preserved via artifact tracking (e.g., run #46219666784, artifact #15293800014 in `docs/PROGRESS_TRACKER.md`).
- **Strict Pre-Kickoff Cutoff:** Evidence suggests fixtures are often `UNREVIEWED` or pending human review (`selection_ready=false` in `docs/PROGRESS_TRACKER.md`), indicating a lack of automated, strict pre-kickoff cutoff enforcement in the current state.

## Evidence Quantification (Reproducible Repository Evidence)
- **Ten-Match Per-Team History:** Not explicitly quantified. `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` references existing retained 10-fixture comparison (E1), but current coverage reports do not confirm 10-match availability for all teams in scope.
- **Match-Stat Coverage:** Partially covered. `config/project_scope.json` includes `available_match_statistics` for current season, but specific coverage counts are not present in audit reports.
- **Opponent-Strength Evidence:** Not explicitly quantified. E1 in `docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md` requires building metrics from retained payloads, but no resulting quantified evidence is present in the audit scope.
- **Test Results:** Engine tests/lint and offline qualification passed in runs [#46812745460, #46812745514] (`docs/PROGRESS_TRACKER.md`). No specific test commands/results for 10-match history or opponent strength were found in the provided evidence.

## Implementation Status Summary
- **Implemented Behavior:** Scope adherence (2 seasons, 60/40 form), Provenance tracking, Offline test execution (PR #1120, #1118). (Cited: `config/project_scope.json`, `docs/PROGRESS_TRACKER.md`).
- **Missing Evidence:** Quantified 10-match history per team, explicit opponent-strength evidence, strict pre-kickoff cutoff enforcement confirmation. (Cited: `docs/PROGRESS_TRACKER.md` - 51 kickoff conflicts remain blocked, but not resolved against a strict cutoff).
- **Proposed Work:** Formalize and report on 10-match coverage gaps (as per `config/project_scope.json` missing data policy) and implement automated pre-kickoff validation gates.

## Fixture/Data State Notes
- 2,916 unique fixtures reviewed in packet, 30 audited, 2,886 unaudited (`docs/PROGRESS_TRACKER.md`).
- 11footy source links remain candidates, zero approved (`docs/PROGRESS_TRACKER.md`).
- No new collection, prediction, or training occurred.
