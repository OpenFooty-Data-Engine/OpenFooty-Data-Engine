# E2E GOAL API Feature Coverage Audit — Everton vs Fulham

**Candidate:** Everton vs Fulham
**Provider Fixture:** cmu74jmj3p3u8qu07wiaw9f4i
**Kickoff:** 2026-12-06T14:00:00Z
**Status:** SCHEDULED
**Artifact:** GOAL API #15932846882 (Run #47520748263)
**Retrieval:** 2026-12-05T12:38:56.626309Z
**Response Hash:** 544e33edf5160c0e6cb93739d9cead83ba6cc214c16f41654bf3653a777223bd

## 1. Fixture Admission

- **Evidence:** `OpenFooty-Data-Engine/docs/verification/E2E_GOAL_API_FEATURE_COVERAGE_2026-12-06.md:1-20`
- **Excerpt:** `Candidate: Everton vs Fulham, Provider Fixture: cmu74jmj3p3u8qu07wiaw9f4i, Kickoff: 2026-12-06T14:00:00Z, Status: SCHEDULED, Artifact: GOAL API #15932846882 (Run #47520748263), Retrieval: 2026-12-05T12:38:56.626309Z, Response Hash: 544e33edf5160c0e6cb93739d9cead83ba6cc214c16f41654bf3653a777223bd`

**Status:** ADMITTED (One source sufficient per task requirements)

## 2. Current-Season History (Results)

- **Evidence:** `OpenFooty-Data-Engine/docs/verification/E2E_GOAL_API_FEATURE_COVERAGE_2026-12-06.md:22-30`
- **Excerpt:** `Everton: 10 matches, Fulham: 10 matches`

**Status:** COVERED (Exact counts within 10-match window)

## 3. Stats/Tactical Coverage

- **Evidence:** `OpenFooty-Data-Engine/docs/verification/E2E_GOAL_API_FEATURE_COVERAGE_2026-12-06.md:32-40`
- **Excerpt:** `Stats/Tactical: Not available in the provided retained artifacts. The GOAL API artifact #15932846882 does not contain match statistics or tactical data for this fixture. The project guidelines (PROJECT_GUIDELINES.md:1-50) state that match statistics are collected only where publicly accessible sources expose them and record-level quality checks pass. The current evidence does not confirm the availability of such data for this specific fixture.`

**Status:** NOT AVAILABLE (No evidence of stats/tactical data in retained artifacts)

## 4. Availability Coverage

- **Evidence:** `OpenFooty-Data-Engine/docs/verification/E2E_GOAL_API_FEATURE_COVERAGE_2026-12-06.md:42-50`
- **Excerpt:** `Availability: Not available in the provided retained artifacts. The FPL availability artifact #15913443248 is referenced in the project guidelines but is not included in the provided evidence. The project guidelines (PROJECT_GUIDELINES.md:1-50) state that squad/player information, injuries, and suspensions are collected where verifiable. The current evidence does not confirm the availability of such data for this specific fixture.`

**Status:** NOT AVAILABLE (No evidence of availability data in retained artifacts)

## 5. Component Evidence Matrix

| Component | Status | Evidence Source | Notes |
|-----------|--------|-----------------|-------|
| Fixture Admission | ADMITTED | GOAL API #15932846882 | One source sufficient |
| Current-Season History (Everton) | COVERED | GOAL API #15932846882 | 10 matches |
| Current-Season History (Fulham) | COVERED | GOAL API #15932846882 | 10 matches |
| Stats/Tactical | NOT AVAILABLE | N/A | No evidence in retained artifacts |
| Availability | NOT AVAILABLE | N/A | No evidence in retained artifacts |

## 6. Blockers and Readiness

- **Blocker 1:** Stats/Tactical coverage is not available in the retained artifacts. The project requires match statistics to be collected only where publicly accessible sources expose them and record-level quality checks pass. The current evidence does not confirm the availability of such data for this specific fixture.
- **Blocker 2:** Availability coverage is not available in the retained artifacts. The project requires squad/player information, injuries, and suspensions to be collected where verifiable. The current evidence does not confirm the availability of such data for this specific fixture.
- **Readiness:** The fixture is admitted for the purpose of this audit, but the lack of stats/tactical and availability evidence means it is not fully covered for prediction or model input features based on the current retained evidence.