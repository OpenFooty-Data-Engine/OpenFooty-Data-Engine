-- OpenFooty migration 033: staging-only ingestion function for the Cloudflare Worker.
-- workers/neon-ingest calls openfooty.stage_ai_ingestion_batch(uuid, jsonb), but no
-- migration ever defined it, so every Worker submission failed with 42883 and the
-- staging smoke test could never pass. This migration defines that function.
--
-- Staging only: evidence is classified provisional, observations stay provisional,
-- nothing is promoted and no canonical domain table is written. Promotion remains
-- the separate, reviewed openfooty.promote_ingestion_batch path.
BEGIN;

CREATE OR REPLACE FUNCTION openfooty.stage_ai_ingestion_batch(p_batch_id UUID, p_items JSONB)
RETURNS TABLE(batch_id UUID, staged_items INTEGER, batch_status TEXT)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, openfooty
AS $$
DECLARE
    c_contract_version CONSTANT TEXT := 'neon-ai-ingestion-worker-v1';
    c_submitted_by CONSTANT TEXT := 'cloudflare-neon-ingest-worker';
    c_perimeters CONSTANT TEXT[] := ARRAY[
        'fixture', 'fixture_schedule', 'result', 'team_statistic', 'player_statistic',
        'tactical_assessment', 'tactical_profile', 'availability', 'standing_snapshot'
    ];
    v_item JSONB;
    v_evidence JSONB;
    v_count INTEGER;
    v_payload_sha256 TEXT;
    v_existing_hash TEXT;
    v_existing_status TEXT;
    v_existing_items INTEGER;
    v_perimeter TEXT;
    v_item_key TEXT;
    v_natural_key JSONB;
    v_payload JSONB;
    v_source_id UUID;
    v_source_key TEXT;
    v_source_url TEXT;
    v_host TEXT;
    v_content TEXT;
    v_confidence NUMERIC;
    v_published_at TIMESTAMPTZ;
    v_observed_at TIMESTAMPTZ;
    v_claim JSONB;
    v_evidence_id UUID;
    v_batch_item_id UUID;
    v_item_sha256 TEXT;
    v_staged INTEGER := 0;
BEGIN
    IF p_batch_id IS NULL THEN
        RAISE EXCEPTION 'batch_id is required';
    END IF;
    IF p_items IS NULL OR jsonb_typeof(p_items) <> 'array' THEN
        RAISE EXCEPTION 'items must be a JSON array';
    END IF;
    v_count := jsonb_array_length(p_items);
    IF v_count < 1 OR v_count > 10 THEN
        RAISE EXCEPTION 'a staging batch must contain between 1 and 10 items';
    END IF;

    PERFORM pg_advisory_xact_lock(hashtextextended(p_batch_id::text, 0));
    v_payload_sha256 := encode(sha256(convert_to(p_items::text, 'UTF8')), 'hex');

    SELECT b.payload_sha256, b.status, b.item_count
      INTO v_existing_hash, v_existing_status, v_existing_items
      FROM openfooty.ingestion_batches b
     WHERE b.batch_id = p_batch_id
       FOR UPDATE;
    IF v_existing_hash IS NOT NULL THEN
        IF v_existing_hash <> v_payload_sha256 THEN
            RAISE EXCEPTION 'batch % already exists with a different payload', p_batch_id;
        END IF;
        RETURN QUERY SELECT p_batch_id, v_existing_items, v_existing_status;
        RETURN;
    END IF;

    INSERT INTO openfooty.ingestion_batches
        (batch_id, contract_version, payload_sha256, submitted_by, status, atomic_mode, item_count, metadata)
    VALUES
        (p_batch_id, c_contract_version, v_payload_sha256, c_submitted_by, 'received', TRUE, v_count,
         jsonb_build_object('promotion_policy', 'none', 'surface', c_submitted_by));

    FOR v_item IN SELECT value FROM jsonb_array_elements(p_items) LOOP
        v_perimeter := v_item->>'perimeter';
        v_item_key := v_item->>'item_key';
        v_natural_key := v_item->'natural_key';
        v_payload := v_item->'candidate_payload';
        v_evidence := v_item->'evidence';

        IF v_perimeter IS NULL OR NOT (v_perimeter = ANY (c_perimeters)) THEN
            RAISE EXCEPTION 'item perimeter % is unsupported for staging', coalesce(v_perimeter, '(missing)');
        END IF;
        IF v_item_key IS NULL OR length(trim(v_item_key)) = 0 THEN
            RAISE EXCEPTION 'item_key is required';
        END IF;
        IF v_natural_key IS NULL OR jsonb_typeof(v_natural_key) <> 'object' OR v_natural_key = '{}'::jsonb THEN
            RAISE EXCEPTION 'item % natural_key must be a non-empty object', v_item_key;
        END IF;
        IF v_payload IS NULL OR jsonb_typeof(v_payload) <> 'object' THEN
            RAISE EXCEPTION 'item % candidate_payload must be an object', v_item_key;
        END IF;
        IF v_evidence IS NULL OR jsonb_typeof(v_evidence) <> 'object' THEN
            RAISE EXCEPTION 'item % evidence must be an object', v_item_key;
        END IF;

        v_source_url := v_evidence->>'source_url';
        IF v_source_url IS NULL OR v_source_url !~* '^https://' THEN
            RAISE EXCEPTION 'item % evidence.source_url must be HTTPS', v_item_key;
        END IF;
        v_content := coalesce(v_evidence->>'content', '');
        v_host := lower(split_part(split_part(split_part(v_source_url, '://', 2), '/', 1), ':', 1));
        v_source_key := coalesce(nullif(trim(v_evidence->>'source_key'), ''), v_host);

        -- Prefer a registered source the caller named, otherwise attribute the source
        -- from the evidence host exactly as the canonical ingestion service does.
        v_source_id := NULL;
        IF (v_evidence->>'source_id') ~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' THEN
            SELECT s.source_id INTO v_source_id
              FROM openfooty.sources s
             WHERE s.source_id = (v_evidence->>'source_id')::uuid
               AND s.active;
        END IF;
        IF v_source_id IS NULL THEN
            INSERT INTO openfooty.sources
                (source_key, display_name, publisher, source_type, source_family, base_url, active)
            VALUES
                (v_source_key, v_host, v_host, 'other', 'ai_research',
                 split_part(v_source_url, '/', 1) || '//' || v_host, TRUE)
            ON CONFLICT (source_key) DO NOTHING;
            SELECT s.source_id INTO v_source_id
              FROM openfooty.sources s
             WHERE s.source_key = v_source_key;
        END IF;
        IF v_source_id IS NULL THEN
            RAISE EXCEPTION 'item % evidence source could not be resolved', v_item_key;
        END IF;

        -- Timestamps and confidence are caller-supplied; a malformed value must not
        -- abort an otherwise valid batch, so each cast is contained.
        BEGIN
            v_published_at := (v_evidence->>'published_at')::timestamptz;
        EXCEPTION WHEN others THEN
            v_published_at := NULL;
        END;
        BEGIN
            v_observed_at := (v_evidence->>'observed_at')::timestamptz;
        EXCEPTION WHEN others THEN
            v_observed_at := NULL;
        END;
        BEGIN
            v_confidence := (v_evidence->>'confidence')::numeric;
        EXCEPTION WHEN others THEN
            v_confidence := NULL;
        END;
        IF v_confidence IS NOT NULL AND (v_confidence < 0 OR v_confidence > 1) THEN
            v_confidence := NULL;
        END IF;

        v_claim := CASE
            WHEN jsonb_typeof(v_evidence->'structured_claim') = 'object' THEN v_evidence->'structured_claim'
            ELSE '{}'::jsonb
        END;

        INSERT INTO openfooty.evidence_records
            (source_id, source_url, source_native_id, published_at, observed_at, retrieved_at,
             excerpt, structured_claim, content_sha256, method_version, classification, confidence)
        VALUES
            (v_source_id, v_source_url, nullif(v_evidence->>'source_native_id', ''), v_published_at, v_observed_at, now(),
             v_content, v_claim,
             encode(sha256(convert_to(v_content, 'UTF8')), 'hex'),
             coalesce(nullif(trim(v_evidence->>'method_version'), ''), 'unspecified'),
             'provisional', round(v_confidence, 4))
        ON CONFLICT (source_id, source_url, content_sha256)
        DO UPDATE SET content_sha256 = EXCLUDED.content_sha256
        RETURNING evidence_id INTO v_evidence_id;

        v_item_sha256 := encode(sha256(convert_to(jsonb_build_object(
            'perimeter', v_perimeter,
            'natural_key', v_natural_key,
            'payload', v_payload,
            'evidence_id', v_evidence_id
        )::text, 'UTF8')), 'hex');

        INSERT INTO openfooty.ingestion_batch_items
            (batch_id, item_key, perimeter, natural_key, item_sha256, status, outcome_code, outcome_detail)
        VALUES
            (p_batch_id, v_item_key, v_perimeter, v_natural_key, v_item_sha256, 'provisional',
             'STAGED_FOR_REVIEW', 'Evidence-bound observation staged by the Cloudflare Worker; not promoted')
        RETURNING batch_item_id INTO v_batch_item_id;

        INSERT INTO openfooty.ingestion_item_observations
            (batch_item_id, evidence_id, perimeter, natural_key, candidate_payload, payload_sha256, promotion_status)
        VALUES
            (v_batch_item_id, v_evidence_id, v_perimeter, v_natural_key, v_payload,
             encode(sha256(convert_to(v_payload::text, 'UTF8')), 'hex'), 'provisional');

        v_staged := v_staged + 1;
    END LOOP;

    -- Nothing is promoted here, so the batch is partial by construction.
    UPDATE openfooty.ingestion_batches b
       SET status = 'partial'
     WHERE b.batch_id = p_batch_id;

    RETURN QUERY SELECT p_batch_id, v_staged, 'partial'::TEXT;
END;
$$;

-- The Worker role executes this function and nothing else in the schema.
REVOKE ALL ON FUNCTION openfooty.stage_ai_ingestion_batch(UUID, JSONB) FROM PUBLIC;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'openfooty_cloudflare_worker') THEN
        CREATE ROLE openfooty_cloudflare_worker NOLOGIN;
    END IF;
END
$$;

GRANT USAGE ON SCHEMA openfooty TO openfooty_cloudflare_worker;
GRANT EXECUTE ON FUNCTION openfooty.stage_ai_ingestion_batch(UUID, JSONB) TO openfooty_cloudflare_worker;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'openfooty_ingest') THEN
        GRANT EXECUTE ON FUNCTION openfooty.stage_ai_ingestion_batch(UUID, JSONB) TO openfooty_ingest;
    END IF;
END
$$;

INSERT INTO openfooty.schema_migrations(version, description)
VALUES ('033', 'Staging-only ingestion function for the Cloudflare Worker')
ON CONFLICT (version) DO NOTHING;

COMMIT;
