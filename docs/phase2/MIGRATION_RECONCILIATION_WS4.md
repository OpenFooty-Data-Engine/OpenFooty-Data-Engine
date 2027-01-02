# Migration reconciliation — 053 / 054 / 055 / 059 and the live ledger

Phase 2 / WS4-A. Grounded by a fresh **read-only** query of the Layerbase
canonical database (2026-12-31) and the committed files in `origin/main`.

## 1. Live ground truth (read-only)

Ledger (`openfooty.schema_migrations`, ordered):

```
002..020, 021, 022, ..., 033, 047, 050, 051, 052, 056, 057, 058, 059
```

**Update 2027-01-01:** `055` is now recorded as well (applied_at
2027-01-01 19:49:20Z), so the ledger holds 42 rows and the only remaining gaps in
the 001-060 range are the ones never ledgered (`035-046`, `048`, `049`, `053`,
`054`). See `MIGRATION_055_DEPLOYMENT_PLAN.md` §9.

Files present in `origin/main/migrations/`:

```
001..020, 031, 032, 033, 035..054 (with two 052 files), 055
```

Files absent from `origin/main/migrations/`: `021..030`, `034`, `056..059`.
Two files share version `052`: `052_idempotent_evidence_staging.sql` and
`052_worker_result_basis_verification.sql` (both applied; both functions exist
live; the ledger's single `052` row describes `052_idempotent_evidence_staging`
— the Phase 1 finding, unchanged).

## 2. Classification — are missing numbers "skipped" or deployment gaps?

| Version | Ledger | File in repo | Live effect | Verdict |
| --- | --- | --- | --- | --- |
| 001 | not recorded | present | created base schema incl. `schema_migrations` (bootstrap, self-referential) | Bootstrap never recorded; harmless. |
| 021-030 | recorded | **absent** | applied+recorded | **Backport gap**: files existed on the build branch but were never committed to origin/main. |
| 031-033 | recorded | present | applied | Normal. |
| 034 | not recorded | **absent** | none | **Intentional numbering gap** — no file ever existed; nothing to apply. |
| 035-046, 048, 049 | **not recorded** | present | objects exist live | **Apply-then-record gap**: applied during the build but never ledgered. |
| 047, 050-052 | recorded | present | applied | Normal. |
| 053 | **not recorded** | present | valid_at backfill applied (structural effect present; file self-records with an embedded ledger INSERT, which the build path did not honour) | **Apply-then-record gap** with a file-level drafting oddity (see §3). |
| 054 | **not recorded** | present | `get_worker_discovery_team_ids` exists live | **Apply-then-record gap**. |
| 055 | not recorded *(2026-12-31)* → **recorded 2027-01-01** | present | **index ABSENT** at the time of this audit → **index live and valid** after the operator-approved apply | Deployed by the operator 2027-01-01; verification in `MIGRATION_055_DEPLOYMENT_PLAN.md` §9. |
| 056-059 | recorded | **absent** | applied+recorded | **Backport gap** (same as 021-030). |

### Conclusion

The missing numbers are **not intentional skips** (except 034):
- `021-030` and `056-059`: applied + recorded on the live database, but their
  `.sql` files were never backported to `origin/main` — an **incomplete
  backport of deployment history**, not a live error.
- `035-046`, `048`, `049`, `053`, `054`: applied live (objects/effects exist)
  but the **ledger rows are missing** — an apply-then-record gap.
- `055`: the only version that was genuinely **pending** (0 duplicate accepted
  rows; index absent). Applied 2027-01-01 in the operator-approved window; the
  ledger and the schema now agree on it.

Because several `.sql` files are absent and a handful (e.g. 013) carry a
drafting defect (missing `;` after dollar-quoted `$function$` bodies), the repo
cannot self-assemble the schema from `psql -f` alone; **the live Layerbase
database is the authority**, and origin/main migrations are a partial
reproduction. This is why WS1's permission CI builds a faithful fixture rather
than replaying the migrations.

## 3. Recommended operator normalisation (no SQL re-run)

1. **Backfill ledger rows** for the apply-then-record gap
   (`035-046`, `048`, `049`, `053`, `054`) as operator metadata only — insert
   `openfooty.schema_migrations(version, description)` rows matching each file's
   header comment. This makes history complete without re-running any DDL.
2. **Backport the missing files** `021-030` and `056-059` from the build branch
   (or record their authoritative SQL in the ledger comments) so future
   recreations become possible.
3. Leave `034` empty (documented numbering gap).
4. ~~Keep `055` unapplied until the operator approves the window (055 plan).~~ Approved and applied 2027-01-01; see the 055 plan §9 for the deployment record.
5. `052` normalisation (rename second file to `052b` + ledger row) remains a
   Phase 1 owner-approved item; unchanged by WS4.

## 4. MVP

No code change is required for reconciliation itself (it is historical
bookkeeping + this report). The accompanying `scripts/deploy/` package adds a
read-only readiness checker for 055 and the deployment plan.