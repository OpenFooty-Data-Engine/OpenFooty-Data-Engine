-- Transactional tests for migration 037. All fixture data is rolled back.
BEGIN;

DO $test$
DECLARE
    v_source_a UUID;
    v_source_b UUID;
    v_batch_a UUID := gen_random_uuid();
    v_batch_b UUID := gen_random_uuid();
    v_items_a JSONB;
    v_items_b JSONB;
    v_obs_a UUID;
    v_obs_b UUID;
    v_group UUID;
    v_result RECORD;
    v_source_key TEXT := 'test:verifier:' || txid_current()::text;
    v_stats_before BIGINT;
    v_content_a TEXT := 'Independent source A confirms team statistic value 12.';
    v_content_b TEXT := 'Independent source B confirms team statistic value 12.';
BEGIN
    SELECT count(*) INTO v_stats_before FROM openfooty.fixture_team_statistics;
    INSERT INTO openfooty.sources(source_key,display_name,source_type,source_family,base_url,active)
    VALUES(v_source_key || ':a','Verifier test source A','other','test','https://example.invalid/a',true)
    RETURNING source_id INTO v_source_a;
    INSERT INTO openfooty.sources(source_key,display_name,source_type,source_family,base_url,active)
    VALUES(v_source_key || ':b','Verifier test source B','other','test','https://example.invalid/b',true)
    RETURNING source_id INTO v_source_b;

    INSERT INTO openfooty.source_authority_scopes(
        source_id,perimeter,competition_key,season_key,metric_key,authority_role,
        approval_status,approved_by,approved_at
    )
    VALUES
      (v_source_a,'team_statistic','test:competition','test:season','shots','independent_secondary','approved','migration-037-test',now()),
      (v_source_b,'team_statistic','test:competition','test:season','shots','independent_secondary','approved','migration-037-test',now());

    v_items_a := jsonb_build_array(jsonb_build_object(
        'item_key','verifier-a','perimeter','team_statistic',
        'natural_key',jsonb_build_object('fixture_key','test:fixture','team_key','test:team','metric_key','shots','competition_key','test:competition','season_key','test:season'),
        'candidate_payload',jsonb_build_object('numeric_value',12),
        'evidence',jsonb_build_object('source_id',v_source_a,'source_url','https://example.invalid/a/fixture',
          'content',v_content_a,'method_version','verifier-test-v1',
          'structured_claim',jsonb_build_object('numeric_value',12))
    ));
    v_items_b := jsonb_build_array(jsonb_build_object(
        'item_key','verifier-b','perimeter','team_statistic',
        'natural_key',jsonb_build_object('fixture_key','test:fixture','team_key','test:team','metric_key','shots','competition_key','test:competition','season_key','test:season'),
        'candidate_payload',jsonb_build_object('numeric_value',12),
        'evidence',jsonb_build_object('source_id',v_source_b,'source_url','https://example.invalid/b/fixture',
          'content',v_content_b,'method_version','verifier-test-v1',
          'structured_claim',jsonb_build_object('numeric_value',12))
    ));

    PERFORM * FROM openfooty.stage_ai_ingestion_batch(v_batch_a,v_items_a);
    PERFORM * FROM openfooty.stage_ai_ingestion_batch(v_batch_b,v_items_b);

    SELECT o.observation_id INTO v_obs_a
      FROM openfooty.ingestion_batch_items i
      JOIN openfooty.ingestion_item_observations o USING(batch_item_id)
     WHERE i.batch_id=v_batch_a;
    SELECT o.observation_id INTO v_obs_b
      FROM openfooty.ingestion_batch_items i
      JOIN openfooty.ingestion_item_observations o USING(batch_item_id)
     WHERE i.batch_id=v_batch_b;

    v_group := openfooty.register_team_statistic_candidate(v_obs_a);
    IF openfooty.register_team_statistic_candidate(v_obs_b) <> v_group THEN
        RAISE EXCEPTION 'Independent matching observations did not join one candidate group';
    END IF;

    SELECT * INTO v_result
      FROM openfooty.verify_team_statistic_candidate_group(v_group);
    IF v_result.verification_status <> 'eligible'
       OR v_result.independent_source_count <> 2 THEN
        RAISE EXCEPTION 'Expected two independent authorized sources to qualify; got % / %',
            v_result.verification_status,v_result.verification_code;
    END IF;

    IF (SELECT count(*) FROM openfooty.evidence_content_captures
         WHERE evidence_id IN (
             SELECT o.evidence_id FROM openfooty.ingestion_item_observations o
             WHERE o.observation_id IN (v_obs_a,v_obs_b)
         )) <> 2 THEN
        RAISE EXCEPTION 'Full raw evidence content was not retained for both observations';
    END IF;

    IF (SELECT count(*) FROM openfooty.fixture_team_statistics) <> v_stats_before THEN
        RAISE EXCEPTION 'Verifier test must not write canonical statistics';
    END IF;
END
$test$;

ROLLBACK;
