-- Regression test for migration 013. Run against a disposable/test database.
-- Proves a changed lifecycle/schedule payload does not re-key an existing fixture.
BEGIN;
DO $$
DECLARE
    v_fixture_id uuid;
    v_fixture_key text;
    v_season_key text;
    v_home_key text;
    v_away_key text;
    v_round text;
    v_evidence_id uuid;
    v_batch_id uuid := gen_random_uuid();
    v_item_id uuid := gen_random_uuid();
    v_observation_id uuid := gen_random_uuid();
    v_status text;
BEGIN
    SELECT f.fixture_id, fk.entity_key, sk.entity_key, hk.entity_key, ak.entity_key,
           f.round_label, ev.evidence_id
      INTO v_fixture_id, v_fixture_key, v_season_key, v_home_key, v_away_key, v_round, v_evidence_id
      FROM openfooty.fixtures f
      JOIN openfooty.canonical_entity_keys fk ON fk.entity_type='fixture' AND fk.entity_id=f.fixture_id
      JOIN openfooty.canonical_entity_keys sk ON sk.entity_type='season' AND sk.entity_id=f.season_id
      JOIN openfooty.canonical_entity_keys hk ON hk.entity_type='team' AND hk.entity_id=f.home_team_id
      JOIN openfooty.canonical_entity_keys ak ON ak.entity_type='team' AND ak.entity_id=f.away_team_id
      JOIN LATERAL (SELECT evidence_id FROM openfooty.fixture_results r
                    WHERE r.fixture_id=f.fixture_id LIMIT 1) ev ON true
     LIMIT 1;

    IF v_fixture_id IS NULL THEN
        RAISE EXCEPTION 'No fixture with complete canonical keys and evidence is available for migration 013 test';
    END IF;

    INSERT INTO openfooty.ingestion_batches
        (batch_id, contract_version, payload_sha256, submitted_by, status, item_count, metadata)
    VALUES (v_batch_id, 'neon-ai-ingestion-v1', repeat('a',64),
            'migration-013-regression-test', 'received', 1, '{"test":true}'::jsonb);

    INSERT INTO openfooty.ingestion_batch_items
        (batch_item_id, batch_id, item_key, perimeter, natural_key, item_sha256, status)
    VALUES (v_item_id, v_batch_id, 'mutable-lifecycle-test', 'fixture',
            jsonb_build_object('fixture_key',v_fixture_key,'season_key',v_season_key,
                               'home_team_key',v_home_key,'away_team_key',v_away_key,
                               'round_label',v_round),
            repeat('b',64), 'provisional');

    INSERT INTO openfooty.ingestion_item_observations
        (observation_id, batch_item_id, evidence_id, perimeter, natural_key,
         candidate_payload, payload_sha256, promotion_status)
    VALUES (v_observation_id, v_item_id, v_evidence_id, 'fixture',
            jsonb_build_object('fixture_key',v_fixture_key,'season_key',v_season_key,
                               'home_team_key',v_home_key,'away_team_key',v_away_key,
                               'round_label',v_round),
            '{"lifecycle_status":"postponed","kickoff_utc":"2099-01-01T12:00:00Z","venue_key":"changed"}'::jsonb,
            repeat('c',64), 'provisional');

    SELECT promotion_status INTO v_status
      FROM openfooty.promote_ingestion_batch(v_batch_id);

    IF v_status IS DISTINCT FROM 'unchanged' THEN
        RAISE EXCEPTION 'Expected unchanged for mutable fixture fields, received %', v_status;
    END IF;
END $$;
ROLLBACK;
