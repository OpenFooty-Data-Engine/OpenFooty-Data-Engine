-- OpenFooty migration 036: make Neon Worker staging retries idempotent.
--
-- An exact replay of a committed batch ID returns its original outcome.
-- Reusing a batch ID with a different JSONB payload is rejected.
-- The advisory transaction lock serializes concurrent submissions for one ID.
-- This migration does not change evidence classification or canonical promotion.

BEGIN;

DO $migration$
DECLARE
    v_definition TEXT;
    v_old_declare TEXT := $old$
DECLARE v_count integer; v_item jsonb; v_evidence jsonb; v_batch_hash text; v_item_id uuid;
 v_evidence_id uuid; v_payload jsonb; v_natural_key jsonb; v_perimeter text;
 v_source_id uuid; v_content text;$old$;
    v_new_declare TEXT := $new$
DECLARE v_count integer; v_item jsonb; v_evidence jsonb; v_batch_hash text; v_item_id uuid;
 v_evidence_id uuid; v_payload jsonb; v_natural_key jsonb; v_perimeter text;
 v_source_id uuid; v_content text; v_existing_hash text; v_existing_status text;
 v_existing_count integer;$new$;
    v_old_hash TEXT := $old$v_batch_hash := encode(digest(convert_to(p_items::text,'UTF8'),'sha256'),'hex');$old$;
    v_new_hash TEXT := $new$v_batch_hash := encode(digest(convert_to(p_items::text,'UTF8'),'sha256'),'hex');
 PERFORM pg_advisory_xact_lock(hashtextextended(p_batch_id::text,0));
 SELECT b.payload_sha256,b.status,b.item_count
   INTO v_existing_hash,v_existing_status,v_existing_count
   FROM openfooty.ingestion_batches b
  WHERE b.batch_id=p_batch_id
  FOR UPDATE;
 IF FOUND THEN
  IF v_existing_hash IS DISTINCT FROM v_batch_hash THEN
   RAISE EXCEPTION 'batch ID reused with different payload';
  END IF;
  RETURN QUERY SELECT p_batch_id,v_existing_count,v_existing_status;
  RETURN;
 END IF;$new$;
BEGIN
    IF to_regprocedure('openfooty.stage_ai_ingestion_batch(uuid,jsonb)') IS NULL THEN
        RAISE EXCEPTION 'Expected staging function is missing';
    END IF;

    SELECT pg_get_functiondef('openfooty.stage_ai_ingestion_batch(uuid,jsonb)'::regprocedure)
      INTO v_definition;

    IF position(v_old_declare IN v_definition) = 0 THEN
        RAISE EXCEPTION 'Migration 036 could not find the expected staging-function declaration';
    END IF;
    v_definition := replace(v_definition, v_old_declare, v_new_declare);

    IF position(v_old_hash IN v_definition) = 0 THEN
        RAISE EXCEPTION 'Migration 036 could not find the expected staging batch-hash statement';
    END IF;
    v_definition := replace(v_definition, v_old_hash, v_new_hash);

    -- Reject SQL NULL explicitly; jsonb_typeof(NULL) is SQL NULL, not a non-array value.
    v_definition := replace(
        v_definition,
        'IF p_batch_id IS NULL OR jsonb_typeof(p_items) <> ''array'' THEN',
        'IF p_batch_id IS NULL OR p_items IS NULL OR jsonb_typeof(p_items) IS DISTINCT FROM ''array'' THEN'
    );
    IF position($check$IF p_batch_id IS NULL OR p_items IS NULL OR jsonb_typeof(p_items) IS DISTINCT FROM 'array' THEN$check$ IN v_definition) = 0 THEN
        RAISE EXCEPTION 'Migration 036 could not install the null-array guard';
    END IF;

    EXECUTE v_definition;
END
$migration$;

INSERT INTO openfooty.schema_migrations(version, description)
VALUES ('036', 'Make Neon ingestion Worker staging retries idempotent')
ON CONFLICT (version) DO NOTHING;

COMMIT;
