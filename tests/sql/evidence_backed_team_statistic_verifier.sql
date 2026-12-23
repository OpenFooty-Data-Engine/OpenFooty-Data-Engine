-- Transactional tests for migration 037. All fixture data is rolled back.
BEGIN;

DO $test$
DECLARE
    v_source_a UUID;
    v_source_b UUID;
    v_source_c UUID;
    v_batch_a UUID := gen_random_uuid();
    v_batch_b UUID := gen_random_uuid();
    v_batch_conflict UUID := gen_random_uuid();
    v_batch_lineage_a UUID := gen_random_uuid();
    v_batch_lineage_c UUID := gen_random_uuid();
    v_items_a JSONB;
    v_items_b JSONB;
    v_items_conflict JSONB;
    v_items_lineage_a JSONB;
    v_items_lineage_c JSONB;
    v_obs_a UUID;
    v_obs_b UUID;
    v_obs_conflict UUID;
    v_obs_lineage_a UUID;
    v_obs_lineage_c UUID;
    v_group UUID;
    v_conflict_group UUID;
    v_lineage_group UUID;
    v_evidence_a UUID;
    v_blocked BOOLEAN := false;
    v_result RECORD;
    v_source_key TEXT := 'test:verifier:' || txid_current()::text;
    v_fixture_key TEXT := 'test:fixture:' || txid_current()::text;
    v_lineage_fixture_key TEXT := 'test:lineage-fixture:' || txid_current()::text;
    v_stats_before BIGINT;
    v_content_a TEXT := 'Independent source A confirms team statistic value 12.';
    v_content_b TEXT := 'Independent source B confirms team statistic value 12.';
    v_content_conflict TEXT := 'Independent source B reports a conflicting value of 13.';
    v_content_lineage_a TEXT := 'Upstream source A reports value 12 for another fixture.';
    v_content_lineage_c TEXT := 'Derived source C repeats upstream source A value 12.';
BEGIN
    SELECT count(*) INTO v_stats_before FROM openfooty.fixture_team_statistics;
    INSERT INTO openfooty.sources(source_key,display_name,source_type,source_family,base_url,active)
    VALUES(v_source_key || ':a','Verifier test source A','other','test','https://example.invalid/a',true)
    RETURNING source_id INTO v_source_a;
    INSERT INTO openfooty.sources(source_key,display_name,source_type,source_family,base_url,active)
    VALUES(v_source_key || ':b','Verifier test source B','other','test','https://example.invalid/b',true)
    RETURNING source_id INTO v_source_b;
    INSERT INTO openfooty.sources(source_key,display_name,source_type,source_family,base_url,active)
    VALUES(v_source_key || ':c','Verifier test derived source C','other','test','https://example.invalid/c',true)
    RETURNING source_id INTO v_source_c;

    INSERT INTO openfooty.source_lineage(source_id,upstream_source_id,relationship,notes)
    VALUES(v_source_c,v_source_a,'derived_from','Test: C republishes A and is not independent');

    INSERT INTO openfooty.source_authority_scopes(
        source_id,perimeter,competition_key,season_key,metric_key,authority_role,
        approval_status,approved_by,approved_at
    )
    VALUES
      (v_source_a,'team_statistic','test:competition','test:season','shots','independent_secondary','approved','migration-037-test',now()),
      (v_source_b,'team_statistic','test:competition','test:season','shots','independent_secondary','approved','migration-037-test',now()),
      (v_source_c,'team_statistic','test:competition','test:season','shots','independent_secondary','approved','migration-037-test',now());

    v_items_a := jsonb_build_array(jsonb_build_object(
        'item_key','verifier-a','perimeter','team_statistic',
        'natural_key',jsonb_build_object('fixture_key',v_fixture_key,'team_key','test:team','metric_key','shots','competition_key','test:competition','season_key','test:season'),
        'candidate_payload',jsonb_build_object('numeric_value',12),
        'evidence',jsonb_build_object('source_id',v_source_a,'source_url','https://example.invalid/a/fixture',
          'content',v_content_a,'method_version','verifier-test-v1',
          'structured_claim',jsonb_build_object('numeric_value',12,'quote',v_content_a))
    ));
    v_items_b := jsonb_build_array(jsonb_build_object(
        'item_key','verifier-b','perimeter','team_statistic',
        'natural_key',jsonb_build_object('fixture_key','test:fixture','team_key','test:team','metric_key','shots','competition_key','test:competition','season_key','test:season'),
        'candidate_payload',jsonb_build_object('numeric_value',12),
        'evidence',jsonb_build_object('source_id',v_source_b,'source_url','https://example.invalid/b/fixture',
          'content',v_content_b,'method_version','verifier-test-v1',
          'structured_claim',jsonb_build_object('numeric_value',12,'quote',v_content_b))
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

    PERFORM openfooty.attest_team_statistic_source_fetch(
        v_obs_a,'https://example.invalid/a/fixture',200::smallint,'text/plain',v_content_a,'verifier-test-v1'
    );
    PERFORM openfooty.attest_team_statistic_source_fetch(
        v_obs_b,'https://example.invalid/b/fixture',200::smallint,'text/plain',v_content_b,'verifier-test-v1'
    );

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

 
    -- A second value for the same business key must conflict, never qualify.
    v_items_conflict := jsonb_build_array(jsonb_build_object(
        'item_key','verifier-conflict','perimeter','team_statistic',
        'natural_key',jsonb_build_object('fixture_key','test:fixture','team_key','test:team','metric_key','shots','competition_key','test:competition','season_key','test:season'),
        'candidate_payload',jsonb_build_object('numeric_value',13),
        'evidence',jsonb_build_object('source_id',v_source_b,'source_url','https://example.invalid/b/conflict',
          'content',v_content_conflict,'method_version','verifier-test-v1',
          'structured_claim',jsonb_build_object('numeric_value',13))
    ));
    PERFORM * FROM openfooty.stage_ai_ingestion_batch(v_batch_conflict,v_items_conflict);
    SELECT o.observation_id INTO v_obs_conflict
      FROM openfooty.ingestion_batch_items i JOIN openfooty.ingestion_item_observations o USING(batch_item_id)
     WHERE i.batch_id=v_batch_conflict;
    v_conflict_group := openfooty.register_team_statistic_candidate(v_obs_conflict);
    SELECT * INTO v_result FROM openfooty.verify_team_statistic_candidate_group(v_conflict_group);
    IF v_result.verification_status <> 'conflicted'
       OR v_result.verification_code <> 'MULTIPLE_VALUES_FOR_NATURAL_KEY' THEN
        RAISE EXCEPTION 'Conflicting value was not quarantined as a conflict';
    END IF;
    IF (SELECT verification_status FROM openfooty.ingestion_candidate_groups WHERE candidate_group_id=v_group) <> 'conflicted' THEN
        RAISE EXCEPTION 'Original candidate group was not marked conflicted';
    END IF;

    -- Two URLs/sources with the same upstream lineage count as one source.
    v_items_lineage_a := jsonb_build_array(jsonb_build_object(
        'item_key','verifier-lineage-a','perimeter','team_statistic',
        'natural_key',jsonb_build_object('fixture_key',v_lineage_fixture_key,'team_key','test:team','metric_key','shots','competition_key','test:competition','season_key','test:season'),
        'candidate_payload',jsonb_build_object('numeric_value',12),
        'evidence',jsonb_build_object('source_id',v_source_a,'source_url','https://example.invalid/a/lineage',
          'content',v_content_lineage_a,'method_version','verifier-test-v1',
          'structured_claim',jsonb_build_object('numeric_value',12,'quote',v_content_lineage_a))
    ));
    v_items_lineage_c := jsonb_build_array(jsonb_build_object(
        'item_key','verifier-lineage-c','perimeter','team_statistic',
        'natural_key',jsonb_build_object('fixture_key','test:lineage-fixture','team_key','test:team','metric_key','shots','competition_key','test:competition','season_key','test:season'),
        'candidate_payload',jsonb_build_object('numeric_value',12),
        'evidence',jsonb_build_object('source_id',v_source_c,'source_url','https://example.invalid/c/lineage',
          'content',v_content_lineage_c,'method_version','verifier-test-v1',
          'structured_claim',jsonb_build_object('numeric_value',12,'quote',v_content_lineage_c))
    ));
    PERFORM * FROM openfooty.stage_ai_ingestion_batch(v_batch_lineage_a,v_items_lineage_a);
    PERFORM * FROM openfooty.stage_ai_ingestion_batch(v_batch_lineage_c,v_items_lineage_c);
    SELECT o.observation_id INTO v_obs_lineage_a
      FROM openfooty.ingestion_batch_items i JOIN openfooty.ingestion_item_observations o USING(batch_item_id)
     WHERE i.batch_id=v_batch_lineage_a;
    SELECT o.observation_id INTO v_obs_lineage_c
      FROM openfooty.ingestion_batch_items i JOIN openfooty.ingestion_item_observations o USING(batch_item_id)
     WHERE i.batch_id=v_batch_lineage_c;
    PERFORM openfooty.record_source_fetch_failure(v_obs_lineage_c,'source_http_not_200');
    IF NOT EXISTS (
        SELECT 1 FROM openfooty.evidence_fetch_retry_state
         WHERE evidence_id=(SELECT evidence_id FROM openfooty.ingestion_item_observations WHERE observation_id=v_obs_lineage_c)
           AND attempts=1 AND next_attempt_at>now()
    ) THEN
        RAISE EXCEPTION 'Source fetch failure was not recorded with a retry delay';
    END IF;
    PERFORM openfooty.attest_team_statistic_source_fetch(
        v_obs_lineage_a,'https://example.invalid/a/lineage',200::smallint,'text/plain',v_content_lineage_a,'verifier-test-v1'
    );
    PERFORM openfooty.attest_team_statistic_source_fetch(
        v_obs_lineage_c,'https://example.invalid/c/lineage',200::smallint,'text/html',
        '<html><body><p>' || v_content_lineage_c || '</p></body></html>','verifier-test-v1'
    );

    BEGIN
        PERFORM openfooty.attest_team_statistic_source_fetch(
            v_obs_lineage_c,'https://example.invalid/escaped/lineage',200::smallint,
            'text/plain',v_content_lineage_c,'verifier-test-v1'
        );
        RAISE EXCEPTION 'Expected registered source base-path guard did not fire';
    EXCEPTION WHEN raise_exception THEN
        IF SQLERRM <> 'final source URL is outside the registered base path' THEN RAISE; END IF;
    END;
    v_lineage_group := openfooty.register_team_statistic_candidate(v_obs_lineage_a);
    PERFORM openfooty.register_team_statistic_candidate(v_obs_lineage_c);
    SELECT * INTO v_result FROM openfooty.verify_team_statistic_candidate_group(v_lineage_group);
    IF v_result.verification_status <> 'quarantined'
       OR v_result.verification_code <> 'INSUFFICIENT_INDEPENDENT_SOURCE_LINEAGES'
       OR v_result.independent_source_count <> 1 THEN
        RAISE EXCEPTION 'Derived source was incorrectly counted as independent';
    END IF;

    -- Captured evidence claims cannot be edited after capture.
    SELECT evidence_id INTO v_evidence_a
      FROM openfooty.ingestion_item_observations WHERE observation_id=v_obs_a;
    BEGIN
        UPDATE openfooty.evidence_records
           SET structured_claim=jsonb_build_object('numeric_value',999)
         WHERE evidence_id=v_evidence_a;
        RAISE EXCEPTION 'Expected evidence claim immutability guard did not fire';
    EXCEPTION WHEN raise_exception THEN
        IF SQLERRM <> 'captured evidence claims are immutable; create a new evidence record' THEN
            RAISE;
        END IF;
        v_blocked := true;
    END;
    IF NOT v_blocked THEN RAISE EXCEPTION 'Evidence mutation was not blocked'; END IF;

    IF (SELECT count(*) FROM openfooty.fixture_team_statistics) <> v_stats_before THEN
        RAISE EXCEPTION 'Verifier test must not write canonical statistics';
    END IF;
END
$test$;


-- Paired team values must be attested independently even when both observations
-- point to the same evidence record and one HTTP response.
DO $paired_observation_test$
DECLARE
    v_source UUID;
    v_batch UUID := gen_random_uuid();
    v_items JSONB;
    v_home_obs UUID;
    v_away_obs UUID;
    v_home_evidence UUID;
    v_away_item UUID;
    v_quote TEXT := 'Home recorded 3 and away recorded 8 yellow cards in this match.';
    v_content TEXT := 'Home recorded 3 and away recorded 8 yellow cards in this match.';
    v_payload JSONB;
    v_natural_key JSONB;
BEGIN
    INSERT INTO openfooty.sources(source_key,display_name,source_type,source_family,base_url,active)
    VALUES('test:paired-attestation:' || txid_current()::text,'Paired attestation test source','other','test','https://example.invalid/paired',true)
    RETURNING source_id INTO v_source;

    v_items := jsonb_build_array(jsonb_build_object(
        'item_key','paired-home','perimeter','team_statistic',
        'natural_key',jsonb_build_object('fixture_key','test:paired-fixture','team_key','home','metric_key','yellow_cards'),
        'candidate_payload',jsonb_build_object('numeric_value',3),
        'evidence',jsonb_build_object('source_id',v_source,'source_url','https://example.invalid/paired/match',
          'content',v_content,'method_version','paired-attestation-test-v1',
          'structured_claim',jsonb_build_object('numeric_value',3,'home_value',3,'away_value',8,
            'home_team_key','home','away_team_key','away','quote',v_quote))
    ));
    PERFORM * FROM openfooty.stage_ai_ingestion_batch(v_batch,v_items);
    SELECT o.observation_id,o.evidence_id INTO v_home_obs,v_home_evidence
      FROM openfooty.ingestion_batch_items i JOIN openfooty.ingestion_item_observations o USING(batch_item_id)
     WHERE i.batch_id=v_batch AND i.item_key='paired-home';

    -- Create the paired away-side observation against the same immutable evidence record.
    v_natural_key := jsonb_build_object('fixture_key','test:paired-fixture','team_key','away','metric_key','yellow_cards');
    v_payload := jsonb_build_object('numeric_value',8);
    INSERT INTO openfooty.ingestion_batch_items(batch_id,item_key,perimeter,natural_key,item_sha256,status)
    VALUES(v_batch,'paired-away','team_statistic',v_natural_key,
           encode(public.digest(convert_to('paired-away','UTF8'),'sha256'),'hex'),'provisional')
    RETURNING batch_item_id INTO v_away_item;
    INSERT INTO openfooty.ingestion_item_observations(
        batch_item_id,evidence_id,perimeter,natural_key,candidate_payload,payload_sha256,promotion_status
    )
    VALUES(v_away_item,v_home_evidence,'team_statistic',v_natural_key,v_payload,
           encode(public.digest(convert_to(v_payload::text,'UTF8'),'sha256'),'hex'),'provisional')
    RETURNING observation_id INTO v_away_obs;

    PERFORM openfooty.attest_team_statistic_source_fetch(
        v_home_obs,'https://example.invalid/paired/match',200::smallint,'text/plain',v_content,'paired-test-v1'
    );
    PERFORM openfooty.attest_team_statistic_source_fetch(
        v_away_obs,'https://example.invalid/paired/match',200::smallint,'text/plain',v_content,'paired-test-v1'
    );

    IF (SELECT count(*) FROM openfooty.evidence_observation_fetch_attestations
         WHERE observation_id IN (v_home_obs,v_away_obs)) <> 2 THEN
        RAISE EXCEPTION 'Expected two observation-scoped attestations for one evidence page';
    END IF;
    IF (SELECT attested_numeric_value FROM openfooty.evidence_observation_fetch_attestations
         WHERE observation_id=v_home_obs) <> 3
       OR (SELECT attested_numeric_value FROM openfooty.evidence_observation_fetch_attestations
         WHERE observation_id=v_away_obs) <> 8 THEN
        RAISE EXCEPTION 'Paired home/away numeric values were not attested independently';
    END IF;
END
$paired_observation_test$;

ROLLBACK;
