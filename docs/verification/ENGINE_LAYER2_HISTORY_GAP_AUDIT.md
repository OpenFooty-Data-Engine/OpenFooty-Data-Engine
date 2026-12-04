# Layer 2 Historical Match Statistics and Form Feature Audit

**Scope:** Read-only audit of retained Engine evidence for Layer 2 historical match statistics and form features, constrained by the binding scope (current and immediately preceding season only, per `config/project_scope.json`).

**Required Fields Presence & Provenance:**
- Match statistics fields (e.g., goals, assists, etc.) are targeted under 'Match statistics where publicly accessible' (`config/project_scope.json`, L17). Evidence for specific field presence is not detailed in provided logs, only high-level artifact status.
- Source provenance and retrieval timestamps are required and tracked (e.g., in fixture review packets, `docs/PROGRESS_TRACKER.md`, L1). Provenance is maintained via artifact SHAs (e.g., `15293800014`).
- Freshness is tracked via collection timestamps, but specific freshness metrics for historical Layer 2 data are not quantified in the provided evidence.

**Coverage:**
- **Competitions:** Evidence shows retained fixtures across 8 competitions (Bundesliga, Championship, Premier League, La Liga, Ligue 1, Serie A, Eredivisie, Primeira Liga) (`docs/PROGRESS_TRACKER.md`, L3). Target coverage is 20 competitions (`PROJECT_GUIDELINES.md`, L4). Coverage is **not** confirmed for the full 20 targets.
- **Seasons/Teams:** Scope is limited to current and previous season (`config/project_scope.json`, L5-L7). Specific team/season coverage counts are **unknown** from the provided evidence.

**Missingness and Blockers:**
- **Identity Blockers:** Canonical team/fixture IDs are largely missing; 20 11footy source links remain candidates, zero are approved (`docs/PROGRESS_TRACKER.md`, L15-L16). Identity review requires two distinct reviewer IDs for 11footy sources (`docs/PROGRESS_TRACKER.md`, L11). 
- **Schedule/Time:** All 2,916 reviewed fixtures have blank source timezone fields (`docs/PROGRESS_TRACKER.md`, L4). Kickoff conflicts exist (51 blocked) (`docs/PROGRESS_TRACKER.md`, L12).
- **Data State:** No source-to-canonical mapping has been approved; prediction readiness remains BLOCKED (`docs/PROGRESS_TRACKER.md`, L17).

**Form Calculation Reproducibility (10-match 60/40):**
- The policy is explicitly defined: latest five (60%), preceding five (40%) (`config/project_scope.json`, L14-L15). 
- The policy mandates preserving shortfall if fewer than ten eligible matches exist; **no imputation** is allowed (`config/project_scope.json`, L16).
- **Reproducibility:** Cannot be confirmed without access to the actual retained match statistics payloads for specific teams/seasons. The evidence confirms the *policy* is enforced, but not the *outcome* for any specific team lacking 10 matches.

**Conclusion:** Required fields presence is partially supported by policy, but concrete evidence of Layer 2 statistics completeness is lacking. Coverage counts are **unknown**. The 60/40 form calculation policy is strictly enforced without imputation, but its successful reproduction for all relevant entities cannot be verified from the audit evidence alone. PR remains open pending evidence of retained Layer 2 statistics and coverage counts.