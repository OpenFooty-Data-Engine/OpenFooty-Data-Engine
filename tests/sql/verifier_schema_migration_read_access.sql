-- Regression test for migration 041.
-- Run after migrations 040 and 041 on an isolated or development database.

DO $test$
BEGIN
    IF NOT has_table_privilege(
        'openfooty_evidence_verifier',
        'openfooty.schema_migrations',
        'SELECT'
    ) THEN
        RAISE EXCEPTION 'VERIFIER_SCHEMA_MIGRATION_LEDGER_READ_DENIED';
    END IF;

    IF has_function_privilege(
        'openfooty_evidence_verifier',
        'openfooty.promote_verified_ingestion_batch(uuid)',
        'EXECUTE'
    ) THEN
        RAISE EXCEPTION 'VERIFIER_GENERIC_PROMOTION_MUST_REMAIN_REVOKED';
    END IF;

    IF NOT has_function_privilege(
        'openfooty_evidence_verifier',
        'openfooty.promote_verified_team_statistic_candidate_group(uuid)',
        'EXECUTE'
    ) THEN
        RAISE EXCEPTION 'VERIFIER_DEDICATED_TEAM_STATISTIC_PROMOTION_MISSING';
    END IF;
END
$test$;
