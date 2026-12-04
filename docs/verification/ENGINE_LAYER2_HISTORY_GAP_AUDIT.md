# Engine Layer 2 History Gap Audit

This audit reconciles the historical claim of 8 competitions and 2,916 rows (as documented in `docs/PROGRESS_TRACKER.md` from 2026-12-02) against the current retained Engine main evidence.

## 1. Row Count and Competition Coverage

- **Claimed Count:** 2,916 unique fixture rows across 8 competitions.
- **Source Evidence:** `docs/PROGRESS_TRACKER.md` (Run ID: 46219666784, Artifact ID: 15293800014) from 2026-12-02.
- **Current Evidence Support:** **Unknown**. No current retained historical match-statistics files or schemas directly support the 2,916-row count or the specific 8-competition breakdown in the active Engine main evidence.
- **Traceability:** Field-level presence/provenance/freshness/missingness by competition/season/team is **not directly supported** by current active evidence; the 2,916 count is tied to a specific, stale audit snapshot.
- **Distinction:** Fixture catalogue rows are distinct from played-match history; the 2,916 rows are identified as fixture candidates pending review.

## 2. Form Calculation Verification

- **Formula:** Latest-five (60%) / Preceding-five (40%) (Defined in `config/project_scope.json`).
- **Reproducibility:** **Not Proven**. Current evidence does not contain sufficient qualifying team histories within the active two-season scope to reproduce the 10-match form calculation for any team.
- **Policy Adherence:** The rule to preserve shortfall and not impute is maintained per `config/project_scope.json`.

## 3. Conclusion

The 2,916-row claim is tied to a specific, non-current audit artifact (2026-12-02). Current Engine main evidence does not validate this count or the associated competition breakdown. The 60/40 form calculation is defined but not proven reproducible against current active data due to insufficient historical coverage in scope.