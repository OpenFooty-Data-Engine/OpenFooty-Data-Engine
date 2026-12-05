# ESPN Natural Artifact Single Fixture Candidate Audit (2026-12-05)

**Artifact ID:** 15911066127
**Run ID:** 47468535017
**Source:** ESPN (https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard?dates=20261206)
**Retrieved:** 2026-12-05T02:36:38.623399Z

**Fixture Details:**
*   **Match:** Everton (ID: 368) vs Fulham (ID: 370)
*   **Competition:** Premier League (eng-pl)
*   **Season:** 2026-27
*   **Kickoff:** 2026-12-06T14:00:00Z (Time Valid: true)
*   **Venue:** Hill Dickinson Stadium
*   **Status:** SCHEDULED

**Canonical & Governance Status:**
*   **Everton Canonical ID:** `9a1b3a22-3f75-4e27-ab05-244db9bcf971`
*   **Fulham Canonical ID:** `afc8affa-f823-454d-baee-826ec761f2d0`
*   **Owner Reviewer:** `github:jacksonader003-ship-it`
*   **Provider API Links Approved:** 0 (ESPN IDs 368/370 lack approval)
*   **Canonical Fixture ID:** Not yet assigned.
*   **Crosswalk Approval:** Not yet approved.

**Decision:**
*   **Preferred Candidate:** Everton vs Fulham (Later fixture time preference applied).
*   **Alternative Candidate:** Chelsea vs Liverpool (Not duplicated in reports).

**Audit Gates & Evidence:**
*   **Artifact SHA:** [SHA of artifact 15911066127 must be inserted here]
*   **Evidence Citation:** OpenFooty-Data-Engine/docs/verification/ADAPTER_POLICY_DECISION_REGISTER.md:39-43
*   **Implementation Code Citation:** OpenFooty-Data-Engine/config/project_scope.json:11
*   **Test Citation:** football-prediction-app/docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md (Regression witness test)
*   **Status:** Quarantine-only. Raw payloads not retained. No prediction/training performed.

**Invariants Preserved:** All existing technical constraints (e.g., no imputation, no automatic mapping, read-only engine contract) remain enforced as per OpenFooty-Data-Engine/docs/EXECUTION_PRIORITIES_2026-11-29.md:202-204.