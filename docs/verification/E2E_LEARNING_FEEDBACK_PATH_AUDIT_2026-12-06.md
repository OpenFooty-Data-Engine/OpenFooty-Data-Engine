# E2E Learning Feedback Path Audit (2026-12-06)

## Source-to-Destination Map

1. **Source Data:** Raw provider observations (e.g., OpenFootball, OpenLigaDB) are ingested into versioned CSVs, preserving source-native identifiers and provenance (OpenFooty-Data-Engine/docs/SOURCE_REGISTER.md:140-144).
2. **Validation/Audit:** Data undergoes identity checks (E0), statistics validation (E1), and standings validation (E2) using only retained evidence (OpenFooty-Data-Engine/docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md).
3. **Candidate State:** Fixtures are held in a candidate review packet (`openfooty-fixture-candidate-review-packet-v1`), marked `selection_ready=false` and pending human review (football-prediction-app/docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md).
4. **Canonicalization Gate:** Canonical team/competition/season membership decisions require explicit, two-reviewer approval (OpenFooty-Data-Engine/docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md:E0, OpenFooty-Data-Engine/docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md:E4). No link is approved without this.
5. **Model Input:** Model features are generated from *validated* data, but the system explicitly prevents weight changes (OpenFooty-Data-Engine/src/openfooty/evaluation.py:526).
6. **Final State:** The system maintains a strict **contract boundary** where the engine provides *candidates* for human review, not *approved* data for model consumption (football-prediction-app/docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md).

## Blockers to Real Fixture Result Flowing into Learning

1. **Identity Approval:** No source-to-canonical mapping has been approved; 11footy links remain candidates, not approved (OpenFooty-Data-Engine/docs/PROGRESS_TRACKER.md:2). (OpenFooty-Data-Engine/docs/NON_COLLECTION_ENGINEERING_PRIORITIES_2026-11-29.md:E0).
2. **Schedule Confirmation:** Fixtures lack exact, source-reported timezone/kickoff evidence; many remain `UNREVIEWED` (OpenFooty-Data-Engine/docs/PROGRESS_TRACKER.md:2). (OpenFooty-Data-Engine/docs/REVISED_EXECUTION_PRIORITIES.md:88).
3. **Fail-Closed Gate:** The app's readiness adapter is fail-closed; a `DATA_AVAILABLE` candidate is not automatically prediction-ready (OpenFooty-Data-Engine/docs/EXECUTION_PRIORITIES_2026-11-28.md:44).
4. **Weight Preservation:** Model weights are explicitly preserved; no training or refitting occurs without evidence (OpenFooty-Data-Engine/src/openfooty/evaluation.py:526). 

**Conclusion:** Unvalidated data cannot change weights because the pipeline is gated by human review for canonical identity and schedule confirmation, not by data availability alone.