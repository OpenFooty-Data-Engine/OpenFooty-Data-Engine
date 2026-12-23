-- OpenFooty migration 041: let the evidence verifier read migration readiness.
--
-- The scheduled verifier checks schema_migrations before touching its queue.
-- Its least-privilege role was not granted SELECT on that ledger, causing
-- PostgreSQL 42501 and preventing every scheduled run after migration 040.
-- This grants read-only access to the migration ledger only. It does not
-- grant generic promotion or any canonical-table write permission.

BEGIN;

DO $preflight$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM openfooty.schema_migrations WHERE version='040') THEN
        RAISE EXCEPTION 'Migration 041 requires migration 040 to be applied first';
    END IF;
    IF EXISTS (SELECT 1 FROM openfooty.schema_migrations WHERE version='041') THEN
        RAISE EXCEPTION 'Migration 041 is already recorded';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='openfooty_evidence_verifier') THEN
        RAISE EXCEPTION 'Expected least-privilege evidence verifier role is missing';
    END IF;
END
$preflight$;

GRANT SELECT ON openfooty.schema_migrations TO openfooty_evidence_verifier;

DO $postflight$
BEGIN
    IF NOT has_table_privilege(
        'openfooty_evidence_verifier',
        'openfooty.schema_migrations',
        'SELECT'
    ) THEN
        RAISE EXCEPTION 'Evidence verifier still cannot read migration readiness';
    END IF;
    IF has_function_privilege(
        'openfooty_evidence_verifier',
        'openfooty.promote_verified_ingestion_batch(uuid)',
        'EXECUTE'
    ) THEN
        RAISE EXCEPTION 'Generic ingestion promoter must remain unavailable to evidence verifier';
    END IF;
END
$postflight$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('041','Grant evidence verifier read-only access to migration readiness ledger');

COMMIT;
