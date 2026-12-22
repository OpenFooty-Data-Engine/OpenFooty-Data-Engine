-- Read-only smoke test for the canonical Neon schema on an isolated branch.
DO $$
DECLARE
    canonical_table_count INTEGER;
    foreign_key_count INTEGER;
BEGIN
    IF to_regclass('openfooty.schema_migrations') IS NULL THEN
        RAISE EXCEPTION 'Missing openfooty.schema_migrations';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM openfooty.schema_migrations WHERE version = '002') THEN
        RAISE EXCEPTION 'Migration 002 is not recorded';
    END IF;

    SELECT count(*) INTO canonical_table_count
    FROM information_schema.tables
    WHERE table_schema = 'openfooty' AND table_type = 'BASE TABLE';
    IF canonical_table_count < 30 THEN
        RAISE EXCEPTION 'Expected at least 30 canonical tables, found %', canonical_table_count;
    END IF;

    SELECT count(*) INTO foreign_key_count
    FROM information_schema.table_constraints
    WHERE constraint_schema = 'openfooty' AND constraint_type = 'FOREIGN KEY';
    IF foreign_key_count < 50 THEN
        RAISE EXCEPTION 'Expected at least 50 foreign keys, found %', foreign_key_count;
    END IF;

    IF to_regclass('openfooty.source_model_eligibility') IS NOT NULL
       OR to_regclass('public.collection_runs') IS NOT NULL
       OR to_regclass('public.diagnostic_reports') IS NOT NULL
       OR to_regclass('public.backup_archives') IS NOT NULL THEN
        RAISE EXCEPTION 'Retired eligibility or operational metadata objects must not exist';
    END IF;

    IF EXISTS (SELECT 1 FROM openfooty.sources)
       OR EXISTS (SELECT 1 FROM openfooty.evidence_records)
       OR EXISTS (SELECT 1 FROM openfooty.ingestion_batches)
       OR EXISTS (SELECT 1 FROM openfooty.competitions)
       OR EXISTS (SELECT 1 FROM openfooty.teams)
       OR EXISTS (SELECT 1 FROM openfooty.fixtures)
       OR EXISTS (SELECT 1 FROM openfooty.players) THEN
        RAISE EXCEPTION 'Clean-slate canonical domain tables must remain unseeded in this schema smoke test';
    END IF;
END
$$;
