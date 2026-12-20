-- OpenFooty migration 006: automatic canonical promotion for the core identity/fixture path.
-- Runs with definer privileges; ingestion callers receive EXECUTE only.
-- No source approval gate is applied. Structurally valid, uniquely resolvable records
-- are promoted; changed duplicate identities are retained as conflicts, never overwritten.
BEGIN;

CREATE TABLE IF NOT EXISTS openfooty.canonical_entity_keys (
    entity_type TEXT NOT NULL,
    entity_key TEXT NOT NULL,
    entity_id UUID NOT NULL,
    payload_sha256 CHAR(64) NOT NULL CHECK (payload_sha256 ~ '^[0-9a-f]{64}$'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (entity_type, entity_key)
);

CREATE INDEX IF NOT EXISTS canonical_entity_keys_entity_id_idx
    ON openfooty.canonical_entity_keys(entity_type, entity_id);

CREATE OR REPLACE FUNCTION openfooty.promote_ingestion_batch(p_batch_id UUID)
RETURNS TABLE(item_key TEXT, perimeter TEXT, promotion_status TEXT, outcome_code TEXT, outcome_detail TEXT)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, openfooty
AS $$
DECLARE
    v_item RECORD;
    v_key TEXT;
    v_id UUID;
    v_existing UUID;
    v_existing_hash TEXT;
    v_source_id UUID;
    v_season_id UUID;
    v_home_id UUID;
    v_away_id UUID;
    v_fixture_id UUID;
    v_local TIMESTAMP;
    v_kickoff TIMESTAMPTZ;
    v_status TEXT;
    v_detail TEXT;
    v_promoted INTEGER := 0;
    v_blocked INTEGER := 0;
BEGIN
    PERFORM pg_advisory_xact_lock(hashtextextended(p_batch_id::text, 0));
    IF NOT EXISTS (SELECT 1 FROM openfooty.ingestion_batches b WHERE b.batch_id = p_batch_id) THEN
        RAISE EXCEPTION 'ingestion batch not found';
    END IF;

    FOR v_item IN
        SELECT i.batch_item_id, i.item_key, i.perimeter, i.natural_key,
               o.observation_id, o.evidence_id, o.candidate_payload, o.payload_sha256,
               e.source_id
          FROM openfooty.ingestion_batch_items i
          JOIN openfooty.ingestion_item_observations o ON o.batch_item_id = i.batch_item_id
          JOIN openfooty.evidence_records e ON e.evidence_id = o.evidence_id
         WHERE i.batch_id = p_batch_id
           AND o.promotion_status = 'provisional'
         ORDER BY CASE i.perimeter
             WHEN 'competition' THEN 1 WHEN 'season' THEN 2 WHEN 'team' THEN 3
             WHEN 'venue' THEN 4 WHEN 'player' THEN 5 WHEN 'fixture' THEN 6
             WHEN 'fixture_schedule' THEN 7 WHEN 'result' THEN 8 ELSE 99 END,
             i.created_at, i.item_key
    LOOP
        v_status := 'promoted';
        v_detail := NULL;
        v_id := NULL;
        v_key := NULL;

        BEGIN
            CASE v_item.perimeter
            WHEN 'competition' THEN
                v_key := v_item.natural_key->>'competition_key';
                SELECT entity_id, payload_sha256 INTO v_existing, v_existing_hash
                  FROM openfooty.canonical_entity_keys
                 WHERE entity_type='competition' AND entity_key=v_key;
                IF v_existing IS NOT NULL THEN
                    IF v_existing_hash = v_item.payload_sha256 THEN
                        v_status := 'unchanged'; v_id := v_existing;
                    ELSE
                        v_status := 'conflicted'; v_detail := 'COMPETITION_KEY_PAYLOAD_CONFLICT';
                    END IF;
                ELSE
                    INSERT INTO openfooty.competitions
                        (slug, name, country_code, region, competition_type, gender, age_group)
                    VALUES
                        (v_key, v_item.candidate_payload->>'name',
                         NULLIF(v_item.candidate_payload->>'country_code',''),
                         v_item.candidate_payload->>'region',
                         COALESCE(v_item.candidate_payload->>'competition_type','league'),
                         v_item.candidate_payload->>'gender', v_item.candidate_payload->>'age_group')
                    RETURNING competition_id INTO v_id;
                    INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
                    VALUES ('competition',v_key,v_id,v_item.payload_sha256);
                END IF;

            WHEN 'season' THEN
                v_key := v_item.natural_key->>'season_key';
                SELECT entity_id, payload_sha256 INTO v_existing, v_existing_hash
                  FROM openfooty.canonical_entity_keys
                 WHERE entity_type='season' AND entity_key=v_key;
                IF v_existing IS NOT NULL THEN
                    IF v_existing_hash = v_item.payload_sha256 THEN
                        v_status := 'unchanged'; v_id := v_existing;
                    ELSE
                        v_status := 'conflicted'; v_detail := 'SEASON_KEY_PAYLOAD_CONFLICT';
                    END IF;
                ELSE
                    SELECT entity_id INTO v_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='competition' AND entity_key=v_item.natural_key->>'competition_key';
                    IF v_id IS NULL THEN
                        v_status := 'provisional'; v_detail := 'DEPENDENCY_COMPETITION_NOT_FOUND';
                    ELSE
                        INSERT INTO openfooty.competition_seasons
                            (competition_id,season_key,display_name,start_date,end_date,timezone_name,status)
                        VALUES (v_id,v_key,v_item.candidate_payload->>'display_name',
                            NULLIF(v_item.candidate_payload->>'start_date','')::date,
                            NULLIF(v_item.candidate_payload->>'end_date','')::date,
                            v_item.candidate_payload->>'timezone_name',
                            COALESCE(v_item.candidate_payload->>'status','planned'))
                        RETURNING season_id INTO v_id;
                        INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
                        VALUES ('season',v_key,v_id,v_item.payload_sha256);
                    END IF;
                END IF;

            WHEN 'team' THEN
                v_key := v_item.natural_key->>'team_key';
                SELECT entity_id, payload_sha256 INTO v_existing, v_existing_hash
                  FROM openfooty.canonical_entity_keys
                 WHERE entity_type='team' AND entity_key=v_key;
                IF v_existing IS NOT NULL THEN
                    IF v_existing_hash = v_item.payload_sha256 THEN
                        v_status := 'unchanged'; v_id := v_existing;
                    ELSE
                        v_status := 'conflicted'; v_detail := 'TEAM_KEY_PAYLOAD_CONFLICT';
                    END IF;
                ELSE
                    INSERT INTO openfooty.teams(canonical_name,short_name,country_code,founded_year)
                    VALUES (v_item.candidate_payload->>'canonical_name',
                        v_item.candidate_payload->>'short_name',
                        NULLIF(v_item.candidate_payload->>'country_code',''),
                        NULLIF(v_item.candidate_payload->>'founded_year','')::smallint)
                    RETURNING team_id INTO v_id;
                    INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
                    VALUES ('team',v_key,v_id,v_item.payload_sha256);
                END IF;

            WHEN 'venue' THEN
                v_key := v_item.natural_key->>'venue_key';
                SELECT entity_id, payload_sha256 INTO v_existing, v_existing_hash
                  FROM openfooty.canonical_entity_keys
                 WHERE entity_type='venue' AND entity_key=v_key;
                IF v_existing IS NOT NULL THEN
                    IF v_existing_hash = v_item.payload_sha256 THEN
                        v_status := 'unchanged'; v_id := v_existing;
                    ELSE
                        v_status := 'conflicted'; v_detail := 'VENUE_KEY_PAYLOAD_CONFLICT';
                    END IF;
                ELSE
                    INSERT INTO openfooty.venues(name,city,country_code,timezone_name,capacity)
                    VALUES (v_item.candidate_payload->>'name',v_item.candidate_payload->>'city',
                        NULLIF(v_item.candidate_payload->>'country_code',''),
                        v_item.candidate_payload->>'timezone_name',
                        NULLIF(v_item.candidate_payload->>'capacity','')::integer)
                    RETURNING venue_id INTO v_id;
                    INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
                    VALUES ('venue',v_key,v_id,v_item.payload_sha256);
                END IF;

            WHEN 'player' THEN
                v_key := v_item.natural_key->>'player_key';
                SELECT entity_id, payload_sha256 INTO v_existing, v_existing_hash
                  FROM openfooty.canonical_entity_keys
                 WHERE entity_type='player' AND entity_key=v_key;
                IF v_existing IS NOT NULL THEN
                    IF v_existing_hash = v_item.payload_sha256 THEN
                        v_status := 'unchanged'; v_id := v_existing;
                    ELSE
                        v_status := 'conflicted'; v_detail := 'PLAYER_KEY_PAYLOAD_CONFLICT';
                    END IF;
                ELSE
                    INSERT INTO openfooty.players(canonical_name,date_of_birth,nationality_code)
                    VALUES (v_item.candidate_payload->>'canonical_name',
                        NULLIF(v_item.candidate_payload->>'date_of_birth','')::date,
                        NULLIF(v_item.candidate_payload->>'nationality_code',''))
                    RETURNING player_id INTO v_id;
                    INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
                    VALUES ('player',v_key,v_id,v_item.payload_sha256);
                END IF;

            WHEN 'fixture' THEN
                v_key := v_item.natural_key->>'fixture_key';
                SELECT entity_id, payload_sha256 INTO v_existing, v_existing_hash
                  FROM openfooty.canonical_entity_keys
                 WHERE entity_type='fixture' AND entity_key=v_key;
                IF v_existing IS NOT NULL THEN
                    IF v_existing_hash = v_item.payload_sha256 THEN
                        v_status := 'unchanged'; v_id := v_existing;
                    ELSE
                        v_status := 'conflicted'; v_detail := 'FIXTURE_KEY_PAYLOAD_CONFLICT';
                    END IF;
                ELSE
                    SELECT entity_id INTO v_season_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='season' AND entity_key=v_item.natural_key->>'season_key';
                    SELECT entity_id INTO v_home_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='team' AND entity_key=v_item.natural_key->>'home_team_key';
                    SELECT entity_id INTO v_away_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='team' AND entity_key=v_item.natural_key->>'away_team_key';
                    IF v_season_id IS NULL OR v_home_id IS NULL OR v_away_id IS NULL THEN
                        v_status := 'provisional'; v_detail := 'DEPENDENCY_SEASON_OR_TEAM_NOT_FOUND';
                    ELSE
                        INSERT INTO openfooty.fixtures
                            (season_id,home_team_id,away_team_id,neutral_venue,round_label,lifecycle_status)
                        VALUES (v_season_id,v_home_id,v_away_id,
                            COALESCE((v_item.candidate_payload->>'neutral_venue')::boolean,false),
                            v_item.natural_key->>'round_label',
                            COALESCE(v_item.candidate_payload->>'lifecycle_status','unknown'))
                        RETURNING fixture_id INTO v_id;
                        INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
                        VALUES ('fixture',v_key,v_id,v_item.payload_sha256);
                        IF NULLIF(v_item.natural_key->>'source_native_id','') IS NOT NULL THEN
                            INSERT INTO openfooty.fixture_external_ids(fixture_id,source_id,source_native_id)
                            VALUES (v_id,v_item.source_id,v_item.natural_key->>'source_native_id')
                            ON CONFLICT (source_id,source_native_id) DO NOTHING;
                        END IF;
                    END IF;
                END IF;

            WHEN 'fixture_schedule' THEN
                v_key := v_item.natural_key->>'fixture_key';
                SELECT entity_id INTO v_fixture_id FROM openfooty.canonical_entity_keys
                 WHERE entity_type='fixture' AND entity_key=v_key;
                IF v_fixture_id IS NULL THEN
                    v_status := 'provisional'; v_detail := 'DEPENDENCY_FIXTURE_NOT_FOUND';
                ELSE
                    v_local := NULLIF(v_item.candidate_payload->>'local_kickoff','')::timestamp;
                    v_kickoff := NULLIF(v_item.candidate_payload->>'kickoff_utc','')::timestamptz;
                    UPDATE openfooty.fixture_schedule_observations
                       SET is_current=FALSE, valid_to=COALESCE(valid_to,now())
                     WHERE fixture_id=v_fixture_id AND is_current=TRUE;
                    INSERT INTO openfooty.fixture_schedule_observations
                        (fixture_id,evidence_id,local_kickoff,timezone_name,kickoff_utc,
                         schedule_status,observed_at,valid_from,is_current)
                    VALUES (v_fixture_id,v_item.evidence_id,v_local,
                        v_item.candidate_payload->>'timezone_name',v_kickoff,
                        v_item.candidate_payload->>'schedule_status',
                        (SELECT observed_at FROM openfooty.evidence_records WHERE evidence_id=v_item.evidence_id),
                        NULLIF(v_item.candidate_payload->>'valid_from','')::timestamptz,TRUE)
                    RETURNING schedule_observation_id INTO v_id;
                END IF;

            WHEN 'result' THEN
                v_key := v_item.natural_key->>'fixture_key';
                SELECT entity_id INTO v_fixture_id FROM openfooty.canonical_entity_keys
                 WHERE entity_type='fixture' AND entity_key=v_key;
                IF v_fixture_id IS NULL THEN
                    v_status := 'provisional'; v_detail := 'DEPENDENCY_FIXTURE_NOT_FOUND';
                ELSE
                    INSERT INTO openfooty.fixture_results
                        (fixture_id,evidence_id,home_score,away_score,result_basis,status,valid_at)
                    VALUES (v_fixture_id,v_item.evidence_id,
                        (v_item.candidate_payload->>'home_score')::smallint,
                        (v_item.candidate_payload->>'away_score')::smallint,
                        v_item.natural_key->>'result_basis','accepted',
                        NULLIF(v_item.candidate_payload->>'valid_at','')::timestamptz)
                    RETURNING result_id INTO v_id;
                END IF;

            ELSE
                v_status := 'provisional';
                v_detail := 'AUTO_PROMOTION_NOT_YET_IMPLEMENTED_FOR_PERIMETER';
            END CASE;

        EXCEPTION WHEN unique_violation OR foreign_key_violation OR check_violation OR invalid_text_representation OR datetime_field_overflow THEN
            v_status := 'conflicted';
            v_detail := 'CANONICAL_CONSTRAINT_REJECTED_CANDIDATE';
        END;

        IF v_status = 'promoted' OR v_status = 'unchanged' THEN
            v_promoted := v_promoted + 1;
            UPDATE openfooty.ingestion_item_observations
               SET promotion_status='promoted', reviewed_at=now(),
                   reviewed_by='automatic-validator', review_note=COALESCE(v_detail,'Automatic structural and identity validation passed')
             WHERE observation_id=v_item.observation_id;
            UPDATE openfooty.ingestion_batch_items
               SET status=CASE WHEN v_status='unchanged' THEN 'unchanged' ELSE 'accepted' END,
                   outcome_code=CASE WHEN v_status='unchanged' THEN 'UNCHANGED' ELSE 'AUTO_PROMOTED' END,
                   outcome_detail=COALESCE(v_detail,'Canonical record created or already present')
             WHERE batch_item_id=v_item.batch_item_id;
            IF v_status='promoted' THEN
                INSERT INTO openfooty.canonical_change_log
                    (batch_item_id,perimeter,entity_key,action,new_sha256,actor,reason)
                VALUES (v_item.batch_item_id,v_item.perimeter,v_item.natural_key,
                    'insert',v_item.payload_sha256,'ai-auto-promoter','Automatic structural and identity validation');
            END IF;
        ELSIF v_status = 'conflicted' THEN
            v_blocked := v_blocked + 1;
            UPDATE openfooty.ingestion_item_observations
               SET promotion_status='conflicted', reviewed_at=now(),
                   reviewed_by='automatic-validator', review_note=v_detail
             WHERE observation_id=v_item.observation_id;
            UPDATE openfooty.ingestion_batch_items
               SET status='conflicted', outcome_code='CANONICAL_CONFLICT',
                   outcome_detail=v_detail WHERE batch_item_id=v_item.batch_item_id;
            INSERT INTO openfooty.ingestion_conflicts
                (batch_item_id,perimeter,natural_key,candidate_value,reason_code)
            VALUES (v_item.batch_item_id,v_item.perimeter,v_item.natural_key,
                    v_item.candidate_payload,COALESCE(v_detail,'CANONICAL_CONFLICT'));
        ELSE
            v_blocked := v_blocked + 1;
            UPDATE openfooty.ingestion_batch_items
               SET status='provisional', outcome_code='DEPENDENCY_OR_PERIMETER_PENDING',
                   outcome_detail=v_detail WHERE batch_item_id=v_item.batch_item_id;
        END IF;

        item_key := v_item.item_key;
        perimeter := v_item.perimeter;
        promotion_status := v_status;
        outcome_code := CASE WHEN v_status='promoted' THEN 'AUTO_PROMOTED'
                              WHEN v_status='unchanged' THEN 'UNCHANGED'
                              WHEN v_status='conflicted' THEN 'CANONICAL_CONFLICT'
                              ELSE 'DEPENDENCY_OR_PERIMETER_PENDING' END;
        outcome_detail := v_detail;
        RETURN NEXT;
    END LOOP;

    UPDATE openfooty.ingestion_batches
       SET status=CASE
           WHEN NOT EXISTS (
               SELECT 1 FROM openfooty.ingestion_batch_items i
               WHERE i.batch_id=p_batch_id AND i.status IN ('provisional','conflicted','rejected','failed')
           ) THEN 'accepted'
           WHEN EXISTS (
               SELECT 1 FROM openfooty.ingestion_batch_items i
               WHERE i.batch_id=p_batch_id AND i.status IN ('accepted','unchanged')
           ) THEN 'partial'
           ELSE 'partial'
       END
     WHERE batch_id=p_batch_id;
END;
$$;

REVOKE ALL ON FUNCTION openfooty.promote_ingestion_batch(UUID) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION openfooty.promote_ingestion_batch(UUID) TO openfooty_ingest;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES ('006','Automatic core identity, fixture, schedule and result promotion')
ON CONFLICT (version) DO NOTHING;

COMMIT;
