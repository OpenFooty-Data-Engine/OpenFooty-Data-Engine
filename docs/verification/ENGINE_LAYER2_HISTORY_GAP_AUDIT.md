# Engine Layer 2 History Gap Audit

**Audit Scope:** Reconciliation of the 8-competition, 2,916-row claim against current Engine main evidence.

**Findings:**
1. **Source of Claim:** The 8-competition, 2,916-row claim originates from a specific, retained snapshot dated **2026-12-02** (referenced in `docs/PROGRESS_TRACKER.md`), not the current Engine main evidence.
2. **Current Evidence Verification:** Current retained Engine main evidence **does not** contain the exact source artifact IDs or timestamps required to independently verify the 2,916-row count or the specific 8-competition breakdown against the current state.
3. **Competition/Season Traceability:** Field-level presence, provenance, freshness, and missingness by competition/season/team cannot be traced or confirmed from current Engine main evidence alone; this requires access to the specific 2026-12-02 artifact.
4. **Fixture vs. Match History:** Fixture catalogue rows are explicitly distinguished from played-match history; fixture rows are not treated as historical match-statistics coverage.
5. **Form Calculation Verification:** The formula (latest five 60% / preceding five 40%) is defined in `config/project_scope.json`. However, **production reproducibility of the 10-match form calculation is not proven** as current Engine main evidence does not contain sufficient, eligible, and verified team histories to reproduce the calculation for any team.
6. **Shortfall Rule:** The no-imputation/shortfall rule (as per `config/project_scope.json`) is preserved; missing coverage due to insufficient history is not imputed.

**Conclusion:** The 8-competition and 2,916-row claims are **Unknown** against the current Engine main evidence. Verification requires re-examining the specific 2026-12-02 artifact and its associated run IDs (e.g., run #46219666784, artifact #15293800014 from `docs/PROGRESS_TRACKER.md`).

**Relevant Configuration:** `config/project_scope.json` (Model Form Window: 10 matches, 60/40 split, no imputation).

**Audit Status:** Pending reconciliation against the specific 2026-12-02 artifact.