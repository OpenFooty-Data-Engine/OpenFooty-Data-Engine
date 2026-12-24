-- 052: reuse immutable evidence records when the same source page is seen again.
BEGIN;

CREATE OR REPLACE FUNCTION openfooty.stage_ai_ingestion_batch(p_batch_id uuid, p_items jsonb)
RETURNS TABLE(batch_id uuid, staged_items integer, batch_status text)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty','public'
AS $function$
DECLARE
 v_count integer;
 v_item jsonb;
 v_evidence jsonb;
 v_batch_hash text;
 v_item_id uuid;
 v_evidence_id uuid;
 v_payload jsonb;
 v_natural_key jsonb;
 v_perimeter text;
 v_source_id uuid;
 v_source_url text;
 v_content text;
 v_content_hash text;
 v_existing_hash text;
 v_existing_status text;
 v_existing_count integer;
BEGIN
 IF p_batch_id IS NULL OR p_items IS NULL OR jsonb_typeof(p_items) IS DISTINCT FROM 'array' THEN
  RAISE EXCEPTION 'batch id and JSON array required';
 END IF;
 v_count := jsonb_array_length(p_items);
 IF v_count < 1 OR v_count > 10 THEN
  RAISE EXCEPTION 'batch must contain between 1 and 10 items';
 END IF;
 IF EXISTS (
  SELECT 1 FROM jsonb_array_elements(p_items) x
  WHERE jsonb_typeof(x) <> 'object'
   OR NOT (x ? 'item_key' AND x ? 'perimeter' AND x ? 'natural_key' AND x ? 'candidate_payload' AND x ? 'evidence')
 ) THEN
  RAISE EXCEPTION 'each item must contain item_key, perimeter, natural_key, candidate_payload and evidence';
 END IF;
 IF EXISTS (
  SELECT 1 FROM jsonb_array_elements(p_items) x
  WHERE x->>'perimeter' NOT IN
   ('fixture','fixture_key_link','team_key_link','fixture_schedule','result','team_statistic','player_statistic','tactical_assessment','tactical_profile','availability','standing_snapshot')
   OR jsonb_typeof(x->'natural_key') <> 'object' OR x->'natural_key' = '{}'::jsonb
   OR jsonb_typeof(x->'candidate_payload') <> 'object' OR jsonb_typeof(x->'evidence') <> 'object'
 ) THEN
  RAISE EXCEPTION 'unsupported perimeter or malformed item';
 END IF;

 v_batch_hash := encode(digest(convert_to(p_items::text,'UTF8'),'sha256'),'hex');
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
 END IF;

 INSERT INTO openfooty.ingestion_batches(batch_id,contract_version,payload_sha256,submitted_by,status,atomic_mode,item_count,metadata)
 VALUES(p_batch_id,'neon-ai-ingestion-v1',v_batch_hash,'cloudflare-worker','received',true,v_count,
  jsonb_build_object('batch_size_limit',10,'staging_only',true,'evidence_classification','provisional'));

 FOR v_item IN SELECT value FROM jsonb_array_elements(p_items) LOOP
  v_perimeter := v_item->>'perimeter';
  v_natural_key := v_item->'natural_key';
  v_payload := v_item->'candidate_payload';
  v_evidence := v_item->'evidence';
  v_source_id := NULLIF(v_evidence->>'source_id','')::uuid;
  v_source_url := v_evidence->>'source_url';
  v_content := v_evidence->>'content';

  IF v_source_id IS NULL OR v_content IS NULL OR length(v_content) < 20
   OR COALESCE(v_source_url,'') !~ '^https://'
   OR COALESCE(v_evidence->>'method_version','') = '' THEN
   RAISE EXCEPTION 'evidence requires source_id, HTTPS URL, content (20+ chars), and method_version';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM openfooty.sources s WHERE s.source_id=v_source_id AND s.active) THEN
   RAISE EXCEPTION 'unknown or inactive evidence source';
  END IF;

  v_content_hash := encode(digest(convert_to(v_content,'UTF8'),'sha256'),'hex');
  v_evidence_id := NULL;

  INSERT INTO openfooty.evidence_records(
   source_id,source_url,source_native_id,published_at,observed_at,excerpt,
   structured_claim,content_sha256,method_version,classification,confidence
  )
  VALUES(
   v_source_id,v_source_url,v_evidence->>'source_native_id',
   NULLIF(v_evidence->>'published_at','')::timestamptz,
   NULLIF(v_evidence->>'observed_at','')::timestamptz,
   left(v_content,4000),COALESCE(v_evidence->'structured_claim','{}'::jsonb),
   v_content_hash,v_evidence->>'method_version','provisional',
   NULLIF(v_evidence->>'confidence','')::numeric
  )
  ON CONFLICT ON CONSTRAINT evidence_records_source_id_source_url_content_sha256_key DO NOTHING
  RETURNING evidence_id INTO v_evidence_id;

  IF v_evidence_id IS NULL THEN
   SELECT e.evidence_id INTO v_evidence_id
    FROM openfooty.evidence_records e
    WHERE e.source_id=v_source_id
      AND e.source_url=v_source_url
      AND e.content_sha256=v_content_hash
    LIMIT 1;
  END IF;
  IF v_evidence_id IS NULL THEN
   RAISE EXCEPTION 'could not resolve inserted or previously stored evidence';
  END IF;

  INSERT INTO openfooty.evidence_content_captures(evidence_id,raw_content,content_sha256)
  VALUES(v_evidence_id,v_content,v_content_hash)
  ON CONFLICT (evidence_id) DO NOTHING;

  INSERT INTO openfooty.ingestion_batch_items(batch_id,item_key,perimeter,natural_key,item_sha256,status)
  VALUES(p_batch_id,v_item->>'item_key',v_perimeter,v_natural_key,
   encode(digest(convert_to(v_item::text,'UTF8'),'sha256'),'hex'),'provisional')
  RETURNING batch_item_id INTO v_item_id;

  INSERT INTO openfooty.ingestion_item_observations(
   batch_item_id,evidence_id,perimeter,natural_key,candidate_payload,payload_sha256,promotion_status
  )
  VALUES(v_item_id,v_evidence_id,v_perimeter,v_natural_key,v_payload,
   encode(digest(convert_to(v_payload::text,'UTF8'),'sha256'),'hex'),'provisional');
 END LOOP;

 UPDATE openfooty.ingestion_batches b SET status='partial' WHERE b.batch_id=p_batch_id;
 RETURN QUERY SELECT p_batch_id,v_count,'partial'::text;
END;
$function$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('052','Reuse existing evidence records for idempotent repeated ingestion')
ON CONFLICT(version) DO UPDATE SET description=EXCLUDED.description;

COMMIT;
