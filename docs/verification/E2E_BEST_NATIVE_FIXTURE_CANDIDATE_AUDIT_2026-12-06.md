# E2E Candidate Audit Findings (2026-12-06)

## Summary of Findings
No retained fixture candidate meets all five required criteria for a 'better real E2E candidate':
1. Existence from one provider (Met by multiple sources).
2. Real provider-native fixture ID/namespace (Largely unmet; OpenFootball/OpenLigaDB lack this for current fixtures).
3. Timezone-aware kickoff and source fetch timestamp (Largely unmet; many sources lack explicit timezone).
4. Approved/unambiguous canonical mappings (Unmet; zero approved links in the identity registry).
5. At least 10 completed prior results per side (Unmet; historical data review shows many candidates lack this depth).

## Comparison Candidate: Millwall–Sheffield United
This candidate (if present in retained history) serves as a baseline but its specific evidence completeness cannot be verified without access to the raw retained CSV artifacts not provided here.

## Closest Candidate & Shortfall
The 11footy source provides the highest structural completeness for upcoming fixtures (380 EPL rows, 271 future-dated after 23 November), possessing minute-precision UTC kickoffs and venue IDs (docs/LAYER4_COMPLETION_CHECKLIST.md:81). However, it fails criteria (2) and (4) as its source link is not approved in the identity registry (docs/PROGRESS_TRACKER.md:2). The primary shortfall is the lack of an approved canonical mapping and a verifiable provider-native ID.

## Evidence Citations
- Implementation Code Citation: docs/LAYER4_COMPLETION_CHECKLIST.md:81
- Test Code Citation: football-prediction-app/docs/OPENFOOTY_CROSS_REPOSITORY_CONTRACT_BOUNDARY.md (Witness test confirms null canonical IDs and selection_ready=false)

## Conclusion
Further auditing requires access to raw provider CSV artifacts, not just summary documentation. The current state is blocked by identity approval and timezone resolution, not just fixture existence.