-- Transactional SQL test for migration 036.
-- All test data is rolled back. Run against a development database only.
BEGIN;

DO $test$
DECLARE
    v_source_id UUID;
    v_batch_id UUID := gen_random_uuid();
    v_items JSONB;
    v_replay_items JSONB;
    v_first RECORD;
    v_second RECORD;
    v_batch_rows INTEGER;
    v_item_rows INTEGER;
    v_observation_rows INTEGER;
    v_evidence_rows INTEGER;
    v_conflict_seen BOOLEAN := false;
BEGIN
    INSERT INTO openfooty.sources(source_key,display_name,source_type,source_family,base_url,active)
    VALUES ('test:staging-idempotency:' || txid_current()::text,
            'Staging idempotency SQL test','other','test',
            'https://example.invalid',true)
    RETURNING source_id INTO v_source_id;

    v_items := jsonb_build_array(jsonb_build_object(
        'item_key','idempotency-test-item',
        'perimeter','fixture_schedule',
        'natural_key',jsonb_build_object('fixture_key','test:idempotency-fixture'),
        'candidate_payload',jsonb_build_object('schedule_status','scheduled'),
        'evidence',jsonb_build_object(
            'source_id',v_source_id,
            'source_url','https://example.invalid/fixture',
            'content','Test evidence content longer than twenty characters.',
            'method_version','idempotency-test-v1',
            'structured_claim',jsonb_build_object('fixture_key','test:idempotency-fixture')
        )
    ));

    SELECT * INTO v_first
      FROM openfooty.stage_ai_ingestion_batch(v_batch_id,v_items);

    SELECT * INTO v_second
      FROM openfooty.stage_ai_ingestion_batch(v_batch_id,v_items);

    IF v_first.batch_id <> v_batch_id OR v_second.batch_id <> v_batch_id
       OR v_first.staged_items <> 1 OR v_second.staged_items <> 1
       OR v_first.batch_status <> 'partial' OR v_second.batch_status <> 'partial' THEN
        RAISE EXCEPTION 'Exact batch replay did not return the original result';
    END IF;

    SELECT count(*) INTO v_batch_rows
      FROM openfooty.ingestion_batches WHERE batch_id=v_batch_id;
    SELECT count(*) INTO v_item_rows
      FROM openfooty.ingestion_batch_items WHERE batch_id=v_batch_id;
    SELECT count(*) INTO v_observation_rows
      FROM openfooty.ingestion_batch_items i
      JOIN openfooty.ingestion_item_observations o USING(batch_item_id)
     WHERE i.batch_id=v_batch_id;
    SELECT count(*) INTO v_evidence_rows
      FROM openfooty.ingestion_batch_items i
      JOIN openfooty.ingestion_item_observations o USING(batch_item_id)
      JOIN openfooty.evidence_records e USING(evidence_id)
     WHERE i.batch_id=v_batch_id;

    IF v_batch_rows <> 1 OR v_item_rows <> 1
       OR v_observation_rows <> 1 OR v_evidence_rows <> 1 THEN
        RAISE EXCEPTION 'Exact replay created duplicate batch, item, observation or evidence rows';
    END IF;

    v_replay_items := jsonb_set(v_items,'{0,candidate_payload,schedule_status}','"postponed"'::jsonb);

    BEGIN
        PERFORM * FROM openfooty.stage_ai_ingestion_batch(v_batch_id,v_replay_items);
        RAISE EXCEPTION 'Expected batch-ID payload conflict was not raised';
    EXCEPTION WHEN raise_exception THEN
        IF SQLERRM = 'batch ID reused with different payload' THEN
            v_conflict_seen := true;
        ELSIF SQLERRM = 'Expected batch-ID payload conflict was not raised' THEN
            RAISE;
        ELSE
            RAISE;
        END IF;
    END;

    IF NOT v_conflict_seen THEN
        RAISE EXCEPTION 'Different payload reuse was not rejected';
    END IF;
    IF (SELECT count(*) FROM openfooty.ingestion_batches WHERE batch_id=v_batch_id) <> 1
       OR (SELECT count(*) FROM openfooty.ingestion_batch_items WHERE batch_id=v_batch_id) <> 1
       OR (SELECT count(*) FROM openfooty.ingestion_batch_items i JOIN openfooty.ingestion_item_observations o USING(batch_item_id) WHERE i.batch_id=v_batch_id) <> 1 THEN
        RAISE EXCEPTION 'Payload-conflict attempt changed the original batch';
    END IF;

    BEGIN
        PERFORM * FROM openfooty.stage_ai_ingestion_batch(v_batch_id,NULL::jsonb);
        RAISE EXCEPTION 'Expected SQL NULL packet rejection was not raised';
    EXCEPTION WHEN raise_exception THEN
        IF SQLERRM <> 'batch id and JSON array required' THEN
            RAISE;
        END IF;
    END;
END
$test$;

ROLLBACK;
