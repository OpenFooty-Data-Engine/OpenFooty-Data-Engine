-- Assertions for migration 033: the staging function the Cloudflare Worker calls.
-- Run against an isolated Neon branch. The functional part runs in a transaction
-- that is rolled back, so the branch keeps no staged rows.
\set ON_ERROR_STOP on

-- Definition and privilege assertions.
DO $$
DECLARE
    v_definition RECORD;
BEGIN
    SELECT p.prosecdef, p.prosrc, r.rolname AS owner
      INTO v_definition
      FROM pg_proc p
      JOIN pg_roles r ON r.oid = p.proowner
     WHERE p.oid = to_regprocedure('openfooty.stage_ai_ingestion_batch(uuid,jsonb)');
    IF v_definition IS NULL THEN
        RAISE EXCEPTION 'Missing openfooty.stage_ai_ingestion_batch(uuid,jsonb)';
    END IF;
    IF NOT v_definition.prosecdef THEN
        RAISE EXCEPTION 'The staging function must be SECURITY DEFINER';
    END IF;
    IF v_definition.prosrc ~* 'promote_ingestion_batch|INSERT INTO openfooty\.(competitions|teams|fixtures|results)' THEN
        RAISE EXCEPTION 'The staging function must never promote or write canonical domain tables';
    END IF;

    IF has_function_privilege('public', 'openfooty.stage_ai_ingestion_batch(uuid,jsonb)', 'EXECUTE') THEN
        RAISE EXCEPTION 'PUBLIC must not execute the staging function';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'openfooty_cloudflare_worker') THEN
        RAISE EXCEPTION 'Missing openfooty_cloudflare_worker role';
    END IF;
    IF (SELECT rolcanlogin FROM pg_roles WHERE rolname = 'openfooty_cloudflare_worker') THEN
        RAISE EXCEPTION 'openfooty_cloudflare_worker must remain NOLOGIN';
    END IF;
    IF NOT has_schema_privilege('openfooty_cloudflare_worker', 'openfooty', 'USAGE') THEN
        RAISE EXCEPTION 'The Worker role lacks schema USAGE';
    END IF;
    IF NOT has_function_privilege('openfooty_cloudflare_worker', 'openfooty.stage_ai_ingestion_batch(uuid,jsonb)', 'EXECUTE') THEN
        RAISE EXCEPTION 'The Worker role cannot execute the staging function';
    END IF;
    IF has_table_privilege('openfooty_cloudflare_worker', 'openfooty.ingestion_batches', 'INSERT')
       OR has_table_privilege('openfooty_cloudflare_worker', 'openfooty.fixtures', 'INSERT') THEN
        RAISE EXCEPTION 'The Worker role must not hold direct table write privileges';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM openfooty.schema_migrations WHERE version = '033') THEN
        RAISE EXCEPTION 'Migration 033 is not recorded';
    END IF;
END
$$;

-- Functional contract. Rolled back, so the branch keeps no staged evidence.
BEGIN;

CREATE TEMP TABLE staging_packet AS
SELECT jsonb_build_object(
    'batch_id', '3f1b6f36-2a4e-4f1f-9a5e-8f0f0b5c1d21',
    'items', jsonb_build_array(jsonb_build_object(
        'item_key', 'efl-championship-wolves-table-2026-12-19',
        'perimeter', 'standing_snapshot',
        'natural_key', jsonb_build_object(
            'competition', 'Championship', 'season', '2026/27',
            'team_id', '31a026a4-2736-4e95-948d-7960b5df3ee7', 'as_of_date', '2026-12-19'),
        'candidate_payload', jsonb_build_object(
            'competition', 'Championship', 'season', '2026/27',
            'team_id', '31a026a4-2736-4e95-948d-7960b5df3ee7',
            'team_name', 'Wolverhampton Wanderers', 'as_of_date', '2026-12-19',
            'played', 22, 'wins', 12, 'draws', 6, 'losses', 4,
            'goals_for', 38, 'goals_against', 24, 'goal_difference', 14, 'points', 42),
        'evidence', jsonb_build_object(
            'source_id', 'd1d43507-2c95-4901-902a-daa5867d6615',
            'source_url', 'https://www.efl.com/news/2026/december/19/sky-bet-championship-results--table---stats/',
            'source_native_id', 'efl-championship-table-2026-12-19',
            'published_at', '2026-12-19T20:31:29Z',
            'observed_at', '2026-12-23T04:46:44Z',
            'content', 'EFL official Championship table published 19 December 2026: Wolverhampton Wanderers — played 22, won 12, drawn 6, lost 4, goals for 38, goals against 24, goal difference +14, points 42.',
            'structured_claim', jsonb_build_object('team', 'Wolverhampton Wanderers', 'played', 22, 'points', 42),
            'method_version', 'neon-ai-ingestion-smoke-v1',
            'confidence', '1.0'
        )
    ))
) AS packet;

DO $$
DECLARE
    v_packet JSONB;
    v_result RECORD;
    v_replay RECORD;
    v_observation RECORD;
    v_batch RECORD;
    v_count INTEGER;
    v_rejected BOOLEAN;
BEGIN
    SELECT packet INTO v_packet FROM staging_packet;

    SELECT * INTO v_result
      FROM openfooty.stage_ai_ingestion_batch((v_packet->>'batch_id')::uuid, v_packet->'items');
    IF v_result.staged_items <> 1 OR v_result.batch_status <> 'partial' THEN
        RAISE EXCEPTION 'Unexpected staging result: % staged, batch status %',
            v_result.staged_items, v_result.batch_status;
    END IF;

    SELECT o.promotion_status, e.classification, e.confidence, e.content_sha256
      INTO v_observation
      FROM openfooty.ingestion_item_observations o
      JOIN openfooty.evidence_records e ON e.evidence_id = o.evidence_id
      JOIN openfooty.ingestion_batch_items i ON i.batch_item_id = o.batch_item_id
     WHERE i.batch_id = v_result.batch_id;
    IF v_observation.promotion_status <> 'provisional' OR v_observation.classification <> 'provisional' THEN
        RAISE EXCEPTION 'Staged evidence must stay provisional';
    END IF;
    IF v_observation.content_sha256 !~ '^[0-9a-f]{64}$' THEN
        RAISE EXCEPTION 'Evidence content hash was not computed';
    END IF;

    SELECT status, item_count INTO v_batch
      FROM openfooty.ingestion_batches WHERE batch_id = v_result.batch_id;
    IF v_batch.status <> 'partial' OR v_batch.item_count <> 1 THEN
        RAISE EXCEPTION 'Unexpected batch row: status %, items %', v_batch.status, v_batch.item_count;
    END IF;

    IF EXISTS (SELECT 1 FROM openfooty.competitions)
       OR EXISTS (SELECT 1 FROM openfooty.teams)
       OR EXISTS (SELECT 1 FROM openfooty.fixtures) THEN
        RAISE EXCEPTION 'Staging must not write canonical domain tables';
    END IF;

    SELECT * INTO v_replay
      FROM openfooty.stage_ai_ingestion_batch((v_packet->>'batch_id')::uuid, v_packet->'items');
    IF v_replay.staged_items <> 1 THEN
        RAISE EXCEPTION 'Replaying a batch must be idempotent';
    END IF;
    SELECT count(*) INTO v_count FROM openfooty.evidence_records;
    IF v_count <> 1 THEN
        RAISE EXCEPTION 'Replay created % evidence rows', v_count;
    END IF;

    v_rejected := FALSE;
    BEGIN
        PERFORM openfooty.stage_ai_ingestion_batch(
            (v_packet->>'batch_id')::uuid,
            jsonb_set(v_packet->'items', '{0,candidate_payload,points}', '43'::jsonb));
    EXCEPTION WHEN others THEN
        v_rejected := TRUE;
    END;
    IF NOT v_rejected THEN
        RAISE EXCEPTION 'A reused batch id with a different payload must be rejected';
    END IF;

    v_rejected := FALSE;
    BEGIN
        PERFORM openfooty.stage_ai_ingestion_batch(
            '8a2f9a12-3c5c-4b7e-8d1f-9b0c1d2e3f40'::uuid,
            (SELECT jsonb_agg(item)
               FROM jsonb_array_elements(v_packet->'items') AS item
               CROSS JOIN generate_series(1, 11)));
    EXCEPTION WHEN others THEN
        v_rejected := TRUE;
    END;
    IF NOT v_rejected THEN
        RAISE EXCEPTION 'A batch larger than ten items must be rejected';
    END IF;

    RAISE NOTICE 'Staging function contract verified';
END
$$;

ROLLBACK;
