-- Transactional tests for migration 038. All changes are rolled back.
BEGIN;

DO $test$
DECLARE
    v_source_a UUID;
    v_source_b UUID;
    v_batch_a UUID := gen_random_uuid();
    v_batch_b UUID := gen_random_uuid();
    v_batch_legacy UUID := gen_random_uuid();
    v_items_a JSONB;
    v_items_b JSONB;
    v_items_legacy JSONB;
    v_obs_a UUID;
    v_obs_b UUID;
    v_group UUID;
    v_result RECORD;
    v_fixture_key TEXT;
    v_team_key TEXT;
    v_metric_key TEXT;
    v_numeric_value NUMERIC;
    v_fixture_id UUID;
    v_team_id UUID;
    v_statistic_id UUID;
    v_evidence_id UUID;
    v_before BIGINT;
    v_after BIGINT;
    v_source_key TEXT := 'test:promotion-038:' || txid_current()::text;
    v_content_a TEXT := 'Independent source A supports the test statistic value 7.';
    v_content_b TEXT := 'Independent source B supports the test statistic value 7.';
    v_content_legacy TEXT := 'Legacy promoter test evidence is intentionally provisional.';
BEGIN
    SELECT count(*) INTO v_before FROM openfooty.fixture_team_statistics;

    INSERT INTO openfooty.sources(source_key,display_name,source_type,source_family,base_url,active)
    VALUES(v_source_key || ':a','Promotion test source A','other','test','https://example.invalid/a',true)
    RETURNING source_id INTO v_source_a;
    INSERT INTO openfooty.sources(source_key,display_name,source_type,source_family,base_url,active)
    VALUES(v_source_key || ':b','Promotion test source B','other','test','https://example.invalid/b',true)
    RETURNING source_id INTO v_source_b;

    INSERT INTO openfooty.source_authority_scopes(
        source_id,perimeter,competition_key,season_key,metric_key,authority_role,
        approval_status,approved_by,approved_at
    )
    VALUES
      (v_source_a,'team_statistic','*','*','corners','independent_secondary','approved','migration-038-test',now()),
      (v_source_b,'team_statistic','*','*','corners','independent_secondary','approved','migration-038-test',now());

    v_items_a := jsonb_build_array(jsonb_build_object(
        'item_key','promotion-a','perimeter','team_statistic',
        'natural_key',jsonb_build_object('fixture_key','test:missing-fixture','team_key','test:missing-team','metric_key','corners'),
        'candidate_payload',jsonb_build_object('numeric_value',7),
        'evidence',jsonb_build_object('source_id',v_source_a,'source_url','https://example.invalid/a/promotion',
          'content',v_content_a,'method_version','promotion-test-v1',
          'structured_claim',jsonb_build_object('numeric_value',7))
    ));
    v_items_b := jsonb_build_array(jsonb_build_object(
        'item_key','promotion-b','perimeter','team_statistic',
        'natural_key',jsonb_build_object('fixture_key','test:missing-fixture','team_key','test:missing-team','metric_key','corners'),
        'candidate_payload',jsonb_build_object('numeric_value',7),
        'evidence',jsonb_build_object('source_id',v_source_b,'source_url','https://example.invalid/b/promotion',
          'content',v_content_b,'method_version','promotion-test-v1',
          'structured_claim',jsonb_build_object('numeric_value',7))
    ));
    PERFORM * FROM openfooty.stage_ai_ingestion_batch(v_batch_a,v_items_a);
    PERFORM * FROM openfooty.stage_ai_ingestion_batch(v_batch_b,v_items_b);
    SELECT o.observation_id INTO v_obs_a FROM openfooty.ingestion_batch_items i
      JOIN openfooty.ingestion_item_observations o USING(batch_item_id) WHERE i.batch_id=v_batch_a;
    SELECT o.observation_id INTO v_obs_b FROM openfooty.ingestion_batch_items i
      JOIN openfooty.ingestion_item_observations o USING(batch_item_id) WHERE i.batch_id=v_batch_b;
    v_group := openfooty.register_team_statistic_candidate(v_obs_a);
    PERFORM openfooty.register_team_statistic_candidate(v_obs_b);

    SELECT * INTO v_result FROM openfooty.promote_verified_team_statistic_candidate_group(v_group);
    IF v_result.promotion_status <> 'provisional'
       OR v_result.outcome_code <> 'DEPENDENCY_FIXTURE_OR_TEAM_NOT_FOUND'
       OR v_result.canonical_team_stat_id IS NOT NULL THEN
        RAISE EXCEPTION 'Missing canonical dependencies did not fail closed';
    END IF;

    -- The legacy per-evidence promoter must never write team statistics again.
    SELECT fk.entity_key,tk.entity_key,sd.metric_key,st.fixture_id,st.team_id,st.statistic_id,st.numeric_value
      INTO v_fixture_key,v_team_key,v_metric_key,v_fixture_id,v_team_id,v_statistic_id,v_numeric_value
      FROM openfooty.fixture_team_statistics st
      JOIN openfooty.canonical_entity_keys fk ON fk.entity_type='fixture' AND fk.entity_id=st.fixture_id
      JOIN openfooty.canonical_entity_keys tk ON tk.entity_type='team' AND tk.entity_id=st.team_id
      JOIN openfooty.statistic_definitions sd ON sd.statistic_id=st.statistic_id
     WHERE st.status IN ('accepted','provisional')
     LIMIT 1;

    IF v_fixture_key IS NOT NULL AND v_team_key IS NOT NULL THEN
        v_items_legacy := jsonb_build_array(jsonb_build_object(
            'item_key','legacy-promoter-block','perimeter','team_statistic',
            'natural_key',jsonb_build_object('fixture_key',v_fixture_key,'team_key',v_team_key,'metric_key',v_metric_key),
            'candidate_payload',jsonb_build_object('numeric_value',v_numeric_value),
            'evidence',jsonb_build_object('source_id',v_source_a,'source_url','https://example.invalid/a/legacy',
              'content',v_content_legacy,'method_version','promotion-test-v1',
              'structured_claim',jsonb_build_object('numeric_value',v_numeric_value))
        ));
        PERFORM * FROM openfooty.stage_ai_ingestion_batch(v_batch_legacy,v_items_legacy);
        SELECT o.evidence_id INTO v_evidence_id
          FROM openfooty.ingestion_batch_items i
          JOIN openfooty.ingestion_item_observations o USING(batch_item_id)
         WHERE i.batch_id=v_batch_legacy;
        UPDATE openfooty.evidence_records SET classification='verified' WHERE evidence_id=v_evidence_id;

        SELECT * INTO v_result FROM openfooty.promote_ingestion_batch(v_batch_legacy);
        IF v_result.promotion_status <> 'provisional'
           OR v_result.outcome_detail <> 'TEAM_STATISTIC_REQUIRES_VERIFIED_CANDIDATE_GROUP' THEN
            RAISE EXCEPTION 'Legacy promoter did not fail closed for team statistics';
        END IF;
    END IF;

    -- The insert trigger rejects a second active row for an existing slot.
    SELECT st.fixture_id,st.team_id,st.statistic_id,st.numeric_value
      INTO v_fixture_id,v_team_id,v_statistic_id,v_numeric_value
      FROM openfooty.fixture_team_statistics st
     WHERE st.status IN ('accepted','provisional')
     LIMIT 1;
    IF v_fixture_id IS NOT NULL THEN
        INSERT INTO openfooty.evidence_records(
            source_id,source_url,excerpt,structured_claim,content_sha256,method_version,classification
        )
        VALUES(v_source_b,'https://example.invalid/b/duplicate-guard',
               'Test evidence for active slot duplicate guard',
               jsonb_build_object('numeric_value',v_numeric_value),
               encode(public.digest(convert_to('Test evidence for active slot duplicate guard','UTF8'),'sha256'),'hex'),
               'promotion-test-v1','provisional')
        RETURNING evidence_id INTO v_evidence_id;

        BEGIN
            INSERT INTO openfooty.fixture_team_statistics(
                fixture_id,team_id,statistic_id,evidence_id,numeric_value,status
            )
            VALUES(v_fixture_id,v_team_id,v_statistic_id,v_evidence_id,v_numeric_value,'provisional');
            RAISE EXCEPTION 'Expected duplicate active natural-key guard did not fire';
        EXCEPTION WHEN raise_exception THEN
            IF SQLERRM <> 'active team statistic natural key already exists' THEN RAISE; END IF;
        END;
    END IF;

    SELECT count(*) INTO v_after FROM openfooty.fixture_team_statistics;
    IF v_after <> v_before THEN
        RAISE EXCEPTION 'Promotion safety tests changed canonical statistics';
    END IF;
END
$test$;

ROLLBACK;
