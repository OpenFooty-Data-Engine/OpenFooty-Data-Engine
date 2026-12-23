-- Migration 035: remove unverified promotion entry points from ingestion logins.
--
-- IMPORTANT: This migration is intentionally proposed on the safety PR and has
-- NOT been applied to Neon. Apply only after confirming external consumers and
-- running the permission tests on an isolated development branch.
--
-- The Python CLI now stages provisional evidence only. The Cloudflare Worker
-- calls stage_ai_ingestion_batch only. Neither path is allowed to promote.
-- Canonical promotion remains owner-controlled until an independently verified
-- database-owned orchestrator is implemented and reviewed.

BEGIN;

DO $$
BEGIN
    IF to_regprocedure('openfooty.promote_ingestion_batch(uuid)') IS NULL THEN
        RAISE EXCEPTION 'Expected canonical promoter is missing';
    END IF;
    IF to_regprocedure('openfooty.promote_verified_ingestion_batch(uuid)') IS NULL THEN
        RAISE EXCEPTION 'Expected verified-promotion wrapper is missing';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='openfooty_ingest')
       OR NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='openfooty_ingestion_worker')
       OR NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='openfooty_cloudflare_worker') THEN
        RAISE EXCEPTION 'Expected ingestion roles are missing; inspect branch role inventory';
    END IF;
END
$$;

-- Remove inherited direct-promotion access from the group role and any
-- historical/direct grants. Keep function ownership with openfooty_owner.
REVOKE ALL ON FUNCTION openfooty.promote_ingestion_batch(uuid)
    FROM PUBLIC, openfooty_ingest, openfooty_ingestion_worker, openfooty_cloudflare_worker;

-- The wrapper only trusts the evidence classification label and is not an
-- independent verification boundary. Remove it from all non-owner logins.
REVOKE ALL ON FUNCTION openfooty.promote_verified_ingestion_batch(uuid)
    FROM PUBLIC, openfooty_ingest, openfooty_ingestion_worker, openfooty_cloudflare_worker;

DO $$
BEGIN
    IF has_function_privilege('openfooty_ingest',
        'openfooty.promote_ingestion_batch(uuid)', 'EXECUTE')
       OR has_function_privilege('openfooty_ingest',
        'openfooty.promote_verified_ingestion_batch(uuid)', 'EXECUTE') THEN
        RAISE EXCEPTION 'Ingestion group still has a promotion capability';
    END IF;
    IF has_function_privilege('openfooty_ingestion_worker',
        'openfooty.promote_ingestion_batch(uuid)', 'EXECUTE')
       OR has_function_privilege('openfooty_ingestion_worker',
        'openfooty.promote_verified_ingestion_batch(uuid)', 'EXECUTE') THEN
        RAISE EXCEPTION 'Legacy ingestion login still has a promotion capability';
    END IF;
    IF has_function_privilege('openfooty_cloudflare_worker',
        'openfooty.promote_ingestion_batch(uuid)', 'EXECUTE')
       OR has_function_privilege('openfooty_cloudflare_worker',
        'openfooty.promote_verified_ingestion_batch(uuid)', 'EXECUTE') THEN
        RAISE EXCEPTION 'Cloudflare Worker login still has a promotion capability';
    END IF;
    IF NOT has_function_privilege('openfooty_owner',
        'openfooty.promote_ingestion_batch(uuid)', 'EXECUTE')
       OR NOT has_function_privilege('openfooty_owner',
        'openfooty.promote_verified_ingestion_batch(uuid)', 'EXECUTE') THEN
        RAISE EXCEPTION 'Owner promotion capability was unexpectedly removed';
    END IF;
END
$$;

INSERT INTO openfooty.schema_migrations(version, description)
VALUES ('035', 'Revoke unverified promotion execution from ingestion roles')
ON CONFLICT (version) DO NOTHING;

COMMIT;
