-- Transactional tests for migration 038. All data changes are rolled back.
BEGIN;

DO $test$
DECLARE
    v_source_a UUID;
    v_source_b UUID;
    v_batch_missing_a UUID := gen_random_uuid();
    v_batch_missing_b UUID := gen_random_uuid();
    v_batch_success_a UUID := gen_random_uuid();
    v_batch_success_b UUID := gen_random_uuid();
    v_batch_legacy UUID := gen_random_uuid();
    v_items_a JSONB;
    v_items_b JSONB;
    v_items_legacy JSONB;
    v_obs_a UUID;
    v_obs_b UUID;
    v_success_obs_a UUID;
    v_success_obs_b UUID;
    v_group UUID;
    v_success_group UUID;
    v_result RECORD;
    v_fixture_key TEXT;
    v_team_key TEXT;
    v_metric_key TEXT := 'corners';
    v_fixture_id UUID;
    v_team_id UUID;
    v_statistic_id UUID;
    v_canonical_id UUID;
    v_evidence_id UUID;
    v_before BIGINT;
    v_after BIGINT;
    v_active_count INTEGER;
    v_source_key TEXT := 'test:promotion-038:' || txid_current()::text;
    v_content_a TEXT := 'Independent source A supports the test statistic value 7.';
    v_content_b TEXT := 'Independent source B supports the test statistic value 7.';
    v_content_legacy TEXT := 'Legacy promoter test evidence is intentionally provisional.';
    v_duplicate_content TEXT := 'Duplicate active slot test evidence content.';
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

    -- Missing fixture/team dependencies must leave a verified candidate provisional.
    v_items_a := jsonb_build_array(jsonb_build_object(
        'item_key','promotion-missing-a','perimeter','team_statistic',
        'natural_key',jsonb_build_object('fixture_key','test:missing-fixture','team_key','test:missing-team','metric_key','corners'),
        'candidate_payload',jsonb_build_object('numeric_value',7),
        'evidence',jsonb_build_object('source_id',v_source_a,'source_url','https://example.invalid/a/missing',
          'content',v_content_a,'method_version','promotion-test-v1',
          'structured_claim',jsonb_build_object('numeric_value',7,'quote',v_content_a))
    ));
    v_items_b := jsonb_build_array(jsonb_build_object(
        'item_key','promotion-missing-b','perimeter','team_statistic',
        'natural_key',jsonb_build_object('fixture_key','test:missing-fixture','team_key','test:missing-team','metric_key','corners'),
        'candidate_payload',jsonb_build_object('numeric_value',7),
        'evidence',jsonb_build_object('source_id',v_source_b,'source_url','https://example.invalid/b/missing',
          'content',v_content_b,'method_version','promotion-test-v1',
          'structured_claim',jsonb_build_object('numeric_value',7,'quote',v_content_b))
    ));
    PERFORM * FROM openfooty.stage_ai_ingestion_batch(v_batch_missing_a,v_items_a);
    PERFORM * FROM openfooty.stage_ai_ingestion_batch(v_batch_missing_b,v_items_b);
    SELECT o.observation_id INTO v_obs_a FROM openfooty.ingestion_batch_items i
      JOIN openfooty.ingestion_item_observations o USING(batch_item_id) WHERE i.batch_id=v_batch_missing_a;
    SELECT o.observation_id INTO v_obs_b FROM openfooty.ingestion_batch_items i
      JOIN openfooty.ingestion_item_observations o USING(batch_item_id) WHERE i.batch_id=v_batch_missing_b;
    PERFORM openfooty.attest_team_statistic_source_fetch(
        v_obs_a,'https://example.invalid/a/missing',200::smallint,'text/plain',v_content_a,'promotion-test-v1'
    );
    PERFORM openfooty.attest_team_statistic_source_fetch(
        v_obs_b,'https://example.invalid/b/missing',200::smallint,'text/plain',v_content_b,'promotion-test-v1'
    );
    v_group := openfooty.register_team_statistic_candidate(v_obs_a);
    PERFORM openfooty.register_team_statistic_candidate(v_obs_b);
    SELECT * INTO v_result FROM openfooty.promote_verified_team_statistic_candidate_group(v_group);
    IF v_result.promotion_status <> 'provisional'
       OR v_result.outcome_code <> 'DEPENDENCY_FIXTURE_OR_TEAM_NOT_FOUND'
       OR v_result.canonical_team_stat_id IS NOT NULL THEN
        RAISE EXCEPTION 'Missing canonical dependencies did not fail closed';
    END IF;

    -- Select a real fixture/team/metric slot with no active canonical row.
    SELECT fk.entity_key,tk.entity_key,f.fixture_id,f.home_team_id,sd.statistic_id
      INTO v_fixture_key,v_team_key,v_fixture_id,v_team_id,v_statistic_id
      FROM openfooty.fixtures f
      JOIN openfooty.canonical_entity_keys fk ON fk.entity_type='fixture' AND fk.entity_id=f.fixture_id
      JOIN openfooty.canonical_entity_keys tk ON tk.entity_type='team' AND tk.entity_id=f.home_team_id
      JOIN openfooty.statistic_definitions sd
        ON sd.metric_key=v_metric_key AND sd.version=1 AND sd.scope='team' AND sd.active
     WHERE tk.entity_key NOT LIKE 'fbref:%'
       AND NOT EXISTS (
           SELECT 1 FROM openfooty.fixture_team_statistics st
            WHERE st.fixture_id=f.fixture_id AND st.statistic_id=sd.statistic_id
              AND st.status IN ('accepted','provisional')
              AND (
                  st.team_id=f.home_team_id
                  OR EXISTS (
                      SELECT 1 FROM openfooty.team_identity_merges m
                       WHERE m.old_team_id=st.team_id
                         AND m.canonical_team_id=f.home_team_id
                         AND m.approval_status='approved'
                  )
              )
       )
       AND NOT EXISTS (
           SELECT 1 FROM openfooty.canonical_entity_keys k
            WHERE k.entity_type='team_statistic'
              AND k.entity_key=fk.entity_key || '|' || tk.entity_key || '|' || v_metric_key
       )
     ORDER BY length(tk.entity_key),f.fixture_id
     LIMIT 1;

    IF v_fixture_key IS NULL OR v_team_key IS NULL THEN
        RAISE EXCEPTION 'Test database has no unused canonical fixture/team/corners slot';
    END IF;
    SELECT COALESCE((
        SELECT m.canonical_team_id FROM openfooty.team_identity_merges m
         WHERE m.old_team_id=v_team_id AND m.approval_status='approved'
         LIMIT 1
    ),v_team_id) INTO v_team_id;

    v_items_a := jsonb_build_array(jsonb_build_object(
        'item_key','promotion-success-a','perimeter','team_statistic',
        'natural_key',jsonb_build_object('fixture_key',v_fixture_key,'team_key',v_team_key,'metric_key',v_metric_key),
        'candidate_payload',jsonb_build_object('numeric_value',7),
        'evidence',jsonb_build_object('source_id',v_source_a,'source_url','https://example.invalid/a/success',
          'content',v_content_a,'method_version','promotion-test-v1',
          'structured_claim',jsonb_build_object('numeric_value',7,'quote',v_content_a))
    ));
    v_items_b := jsonb_build_array(jsonb_build_object(
        'item_key','promotion-success-b','perimeter','team_statistic',
        'natural_key',jsonb_build_object('fixture_key',v_fixture_key,'team_key',v_team_key,'metric_key',v_metric_key),
        'candidate_payload',jsonb_build_object('numeric_value',7),
        'evidence',jsonb_build_object('source_id',v_source_b,'source_url','https://example.invalid/b/success',
          'content',v_content_b,'method_version','promotion-test-v1',
          'structured_claim',jsonb_build_object('numeric_value',7,'quote',v_content_b))
    ));
    PERFORM * FROM openfooty.stage_ai_ingestion_batch(v_batch_success_a,v_items_a);
    PERFORM * FROM openfooty.stage_ai_ingestion_batch(v_batch_success_b,v_items_b);
    SELECT o.observation_id INTO v_success_obs_a FROM openfooty.ingestion_batch_items i
      JOIN openfooty.ingestion_item_observations o USING(batch_item_id) WHERE i.batch_id=v_batch_success_a;
    SELECT o.observation_id INTO v_success_obs_b FROM openfooty.ingestion_batch_items i
      JOIN openfooty.ingestion_item_observations o USING(batch_item_id) WHERE i.batch_id=v_batch_success_b;
    PERFORM openfooty.attest_team_statistic_source_fetch(
        v_success_obs_a,'https://example.invalid/a/success',200::smallint,'text/plain',v_content_a,'promotion-test-v1'
    );
    PERFORM openfooty.attest_team_statistic_source_fetch(
        v_success_obs_b,'https://example.invalid/b/success',200::smallint,'text/plain',v_content_b,'promotion-test-v1'
    );
    v_success_group := openfooty.register_team_statistic_candidate(v_success_obs_a);
    PERFORM openfooty.register_team_statistic_candidate(v_success_obs_b);

    SELECT * INTO v_result FROM openfooty.promote_verified_team_statistic_candidate_group(v_success_group);
    IF v_result.promotion_status <> 'promoted'
       OR v_result.outcome_code <> 'AUTO_VERIFIED_PROMOTED'
       OR v_result.canonical_team_stat_id IS NULL THEN
        RAISE EXCEPTION 'Verified independent candidate did not promote: % / %',
            v_result.promotion_status,v_result.outcome_code;
    END IF;
    v_canonical_id := v_result.canonical_team_stat_id;

    SELECT count(*) INTO v_active_count
      FROM openfooty.fixture_team_statistics
     WHERE fixture_id=v_fixture_id AND team_id=v_team_id AND statistic_id=v_statistic_id
       AND status IN ('accepted','provisional');
    IF v_active_count <> 1 THEN
        RAISE EXCEPTION 'Promotion did not create exactly one active natural-key row';
    END IF;
    IF (SELECT count(*) FROM openfooty.evidence_records
         WHERE evidence_id IN (
             SELECT evidence_id FROM openfooty.ingestion_item_observations
              WHERE observation_id IN (v_success_obs_a,v_success_obs_b)
         ) AND classification='verified') <> 2 THEN
        RAISE EXCEPTION 'Both corroborating evidence records were not marked verified';
    END IF;

    SELECT * INTO v_result FROM openfooty.promote_verified_team_statistic_candidate_group(v_success_group);
    IF v_result.promotion_status <> 'unchanged'
       OR v_result.canonical_team_stat_id <> v_canonical_id THEN
        RAISE EXCEPTION 'Promotion retry was not idempotent';
    END IF;

    -- Legacy per-evidence promotion must remain disabled for team statistics.
    v_items_legacy := jsonb_build_array(jsonb_build_object(
        'item_key','legacy-promoter-block','perimeter','team_statistic',
        'natural_key',jsonb_build_object('fixture_key',v_fixture_key,'team_key',v_team_key,'metric_key',v_metric_key),
        'candidate_payload',jsonb_build_object('numeric_value',7),
        'evidence',jsonb_build_object('source_id',v_source_a,'source_url','https://example.invalid/a/legacy',
          'content',v_content_legacy,'method_version','promotion-test-v1',
          'structured_claim',jsonb_build_object('numeric_value',7))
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

    -- A direct second active insert must be blocked even with a new evidence UUID.
    INSERT INTO openfooty.evidence_records(
        source_id,source_url,excerpt,structured_claim,content_sha256,method_version,classification
    )
    VALUES(v_source_b,'https://example.invalid/b/duplicate-guard',v_duplicate_content,
           jsonb_build_object('numeric_value',7),
           encode(public.digest(convert_to(v_duplicate_content,'UTF8'),'sha256'),'hex'),
           'promotion-test-v1','provisional')
    RETURNING evidence_id INTO v_evidence_id;

    BEGIN
        INSERT INTO openfooty.fixture_team_statistics(
            fixture_id,team_id,statistic_id,evidence_id,numeric_value,status
        )
        VALUES(v_fixture_id,v_team_id,v_statistic_id,v_evidence_id,7,'provisional');
        RAISE EXCEPTION 'Expected duplicate active natural-key guard did not fire';
    EXCEPTION WHEN raise_exception THEN
        IF SQLERRM <> 'active team statistic natural key already exists' THEN RAISE; END IF;
    END;

    SELECT count(*) INTO v_after FROM openfooty.fixture_team_statistics;
    IF v_after <> v_before + 1 THEN
        RAISE EXCEPTION 'Expected exactly one new canonical statistic; before %, after %',v_before,v_after;
    END IF;
END
$test$;

ROLLBACK;
