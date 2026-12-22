-- RECONSTRUCTED CANDIDATE; NOT THE ORIGINAL MIGRATION SOURCE.
-- Reconstructed from the migration-012/020 Neon recovery snapshots and the
-- retained schema/function definitions. Validate on a clean replay branch.
CREATE OR REPLACE FUNCTION openfooty.promote_ingestion_batch(p_batch_id uuid)
 RETURNS TABLE(item_key text, perimeter text, promotion_status text, outcome_code text, outcome_detail text)
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog', 'openfooty'
AS $function$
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
    v_venue_id UUID;
    v_fixture_id UUID;
    v_local TIMESTAMP;
    v_kickoff TIMESTAMPTZ;
    v_status TEXT;
    v_detail TEXT;
    v_row JSONB;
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
                    IF v_existing_hash = v_item.payload_sha256
                       OR openfooty.normalize_team_name((SELECT t.canonical_name FROM openfooty.teams t WHERE t.team_id=v_existing))
                          = openfooty.normalize_team_name(v_item.candidate_payload->>'canonical_name')
                       OR openfooty.normalize_team_name((SELECT t.canonical_name FROM openfooty.teams t WHERE t.team_id=v_existing))
                          LIKE openfooty.normalize_team_name(v_item.candidate_payload->>'canonical_name') || '%'
                       OR openfooty.normalize_team_name(v_item.candidate_payload->>'canonical_name')
                          LIKE openfooty.normalize_team_name((SELECT t.canonical_name FROM openfooty.teams t WHERE t.team_id=v_existing)) || '%'
                    THEN
                        v_status := 'unchanged'; v_id := v_existing;
                    ELSE
                        v_status := 'conflicted'; v_detail := 'TEAM_IDENTITY_CONFLICT';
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
                SELECT entity_id INTO v_existing
                  FROM openfooty.canonical_entity_keys
                 WHERE entity_type='fixture' AND entity_key=v_key;
                IF v_existing IS NOT NULL THEN
                    -- Identity-only comparison: mutable schedule fields (kickoff, venue,
                    -- status) must not create a new fixture identity or a false conflict.
                    SELECT entity_id INTO v_season_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='season' AND entity_key=v_item.natural_key->>'season_key';
                    SELECT entity_id INTO v_home_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='team' AND entity_key=v_item.natural_key->>'home_team_key';
                    SELECT entity_id INTO v_away_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='team' AND entity_key=v_item.natural_key->>'away_team_key';
                    IF v_season_id IS NULL OR v_home_id IS NULL OR v_away_id IS NULL THEN
                        v_status := 'conflicted'; v_detail := 'FIXTURE_IDENTITY_UNRESOLVED';
                    ELSIF EXISTS (
                        SELECT 1
                          FROM openfooty.fixtures f
                          JOIN openfooty.competition_seasons cs ON cs.season_id = f.season_id
                          JOIN openfooty.competitions c ON c.competition_id = cs.competition_id
                         WHERE f.fixture_id = v_existing
                           AND f.season_id = v_season_id
                           AND f.home_team_id = v_home_id
                           AND f.away_team_id = v_away_id
                           -- League round labels are provider-specific labels, not fixture identity.
                           -- Cup/tie rounds remain part of identity when no canonical stage key exists.
                           AND (c.competition_type = 'league'
                                OR f.round_label IS NOT DISTINCT FROM (v_item.natural_key->>'round_label'))
                    ) THEN
                        v_status := 'unchanged'; v_id := v_existing;
                    ELSE
                        v_status := 'conflicted'; v_detail := 'FIXTURE_IDENTITY_CONFLICT';
                    END IF;
                ELSE
                    SELECT entity_id INTO v_season_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='season' AND entity_key=v_item.natural_key->>'season_key';
                    SELECT entity_id INTO v_home_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='team' AND entity_key=v_item.natural_key->>'home_team_key';
                    SELECT entity_id INTO v_away_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='team' AND entity_key=v_item.natural_key->>'away_team_key';
                    v_venue_id := NULL;
                    IF NULLIF(v_item.candidate_payload->>'venue_key','') IS NOT NULL THEN
                        SELECT entity_id INTO v_venue_id FROM openfooty.canonical_entity_keys
                         WHERE entity_type='venue' AND entity_key=v_item.candidate_payload->>'venue_key';
                    END IF;
                    IF v_season_id IS NULL OR v_home_id IS NULL OR v_away_id IS NULL
                       OR (NULLIF(v_item.candidate_payload->>'venue_key','') IS NOT NULL AND v_venue_id IS NULL) THEN
                        v_status := 'provisional'; v_detail := 'DEPENDENCY_SEASON_TEAM_OR_VENUE_NOT_FOUND';
                    ELSE
                        INSERT INTO openfooty.fixtures
                            (season_id,home_team_id,away_team_id,venue_id,neutral_venue,round_label,lifecycle_status)
                        VALUES (v_season_id,v_home_id,v_away_id,v_venue_id,
                            COALESCE((v_item.candidate_payload->>'neutral_venue')::boolean,false),
                            v_item.natural_key->>'round_label',
                            COALESCE(v_item.candidate_payload->>'lifecycle_status','unknown'))
                        RETURNING fixture_id INTO v_id;
                        INSERT INTO openfooty.team_season_memberships(team_id,season_id,membership_status)
                        VALUES (v_home_id,v_season_id,'participant'),(v_away_id,v_season_id,'participant')
                        ON CONFLICT (team_id,season_id) DO NOTHING;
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
                v_key := (v_item.natural_key->>'fixture_key') || '|' || v_item.evidence_id::text;
                SELECT entity_id,payload_sha256 INTO v_existing,v_existing_hash
                  FROM openfooty.canonical_entity_keys WHERE entity_type='fixture_schedule' AND entity_key=v_key;
                IF v_existing IS NOT NULL THEN
                    IF v_existing_hash=v_item.payload_sha256 THEN v_status:='unchanged'; v_id:=v_existing;
                    ELSE v_status:='conflicted'; v_detail:='FIXTURE_SCHEDULE_EVIDENCE_CONFLICT'; END IF;
                ELSE
                    SELECT entity_id INTO v_fixture_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='fixture' AND entity_key=v_item.natural_key->>'fixture_key';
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
                        INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
                        VALUES('fixture_schedule',v_key,v_id,v_item.payload_sha256);
                    END IF;
                END IF;

            WHEN 'result' THEN
                v_key := (v_item.natural_key->>'fixture_key') || '|' ||
                         (v_item.natural_key->>'result_basis') || '|' || v_item.evidence_id::text;
                SELECT entity_id,payload_sha256 INTO v_existing,v_existing_hash
                  FROM openfooty.canonical_entity_keys WHERE entity_type='result' AND entity_key=v_key;
                IF v_existing IS NOT NULL THEN
                    IF v_existing_hash=v_item.payload_sha256 THEN v_status:='unchanged'; v_id:=v_existing;
                    ELSE v_status:='conflicted'; v_detail:='RESULT_EVIDENCE_CONFLICT'; END IF;
                ELSE
                    SELECT entity_id INTO v_fixture_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='fixture' AND entity_key=v_item.natural_key->>'fixture_key';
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
                        INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
                        VALUES('result',v_key,v_id,v_item.payload_sha256);
                    END IF;
                END IF;

            WHEN 'team_alias' THEN
                v_key := (v_item.natural_key->>'team_key') || '|' || lower(v_item.natural_key->>'alias')
                         || '|' || COALESCE(v_item.candidate_payload->>'source_native_id','');
                SELECT entity_id,payload_sha256 INTO v_existing,v_existing_hash
                  FROM openfooty.canonical_entity_keys WHERE entity_type='team_alias' AND entity_key=v_key;
                IF v_existing IS NOT NULL THEN
                    IF v_existing_hash=v_item.payload_sha256 THEN v_status:='unchanged'; v_id:=v_existing;
                    ELSE v_status:='conflicted'; v_detail:='TEAM_ALIAS_PAYLOAD_CONFLICT'; END IF;
                ELSE
                    SELECT entity_id INTO v_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='team' AND entity_key=v_item.natural_key->>'team_key';
                    IF v_id IS NULL THEN v_status:='provisional'; v_detail:='DEPENDENCY_TEAM_NOT_FOUND';
                    ELSE
                        INSERT INTO openfooty.team_aliases(team_id,source_id,alias,source_native_id,
                            valid_from,valid_to)
                        VALUES(v_id,v_item.source_id,v_item.natural_key->>'alias',
                            NULLIF(v_item.candidate_payload->>'source_native_id',''),
                            NULLIF(v_item.candidate_payload->>'valid_from','')::date,
                            NULLIF(v_item.candidate_payload->>'valid_to','')::date)
                        RETURNING team_alias_id INTO v_id;
                        INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
                        VALUES('team_alias',v_key,v_id,v_item.payload_sha256);
                    END IF;
                END IF;

            WHEN 'player_team_spell' THEN
                v_key := (v_item.natural_key->>'player_key') || '|' || (v_item.natural_key->>'team_key')
                         || '|' || (v_item.candidate_payload->>'valid_from');
                SELECT entity_id,payload_sha256 INTO v_existing,v_existing_hash
                  FROM openfooty.canonical_entity_keys WHERE entity_type='player_team_spell' AND entity_key=v_key;
                IF v_existing IS NOT NULL THEN
                    IF v_existing_hash=v_item.payload_sha256 THEN v_status:='unchanged'; v_id:=v_existing;
                    ELSE v_status:='conflicted'; v_detail:='PLAYER_TEAM_SPELL_PAYLOAD_CONFLICT'; END IF;
                ELSE
                    SELECT entity_id INTO v_home_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='player' AND entity_key=v_item.natural_key->>'player_key';
                    SELECT entity_id INTO v_away_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='team' AND entity_key=v_item.natural_key->>'team_key';
                    IF v_home_id IS NULL OR v_away_id IS NULL THEN
                        v_status:='provisional'; v_detail:='DEPENDENCY_PLAYER_OR_TEAM_NOT_FOUND';
                    ELSE
                        INSERT INTO openfooty.player_team_spells(player_id,team_id,valid_from,valid_to,shirt_number,position_label)
                        VALUES(v_home_id,v_away_id,(v_item.candidate_payload->>'valid_from')::date,
                            NULLIF(v_item.candidate_payload->>'valid_to','')::date,
                            NULLIF(v_item.candidate_payload->>'shirt_number','')::smallint,
                            v_item.candidate_payload->>'position_label')
                        RETURNING spell_id INTO v_id;
                        INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
                        VALUES('player_team_spell',v_key,v_id,v_item.payload_sha256);
                    END IF;
                END IF;

            WHEN 'team_statistic' THEN
                v_key := (v_item.natural_key->>'fixture_key') || '|' || (v_item.natural_key->>'team_key')
                         || '|' || (v_item.natural_key->>'metric_key') || '|' || v_item.evidence_id::text;
                SELECT entity_id,payload_sha256 INTO v_existing,v_existing_hash
                  FROM openfooty.canonical_entity_keys WHERE entity_type='team_statistic' AND entity_key=v_key;
                IF v_existing IS NOT NULL THEN
                    IF v_existing_hash=v_item.payload_sha256 THEN v_status:='unchanged'; v_id:=v_existing;
                    ELSE v_status:='conflicted'; v_detail:='TEAM_STATISTIC_PAYLOAD_CONFLICT'; END IF;
                ELSE
                    SELECT entity_id INTO v_fixture_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='fixture' AND entity_key=v_item.natural_key->>'fixture_key';
                    SELECT entity_id INTO v_home_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='team' AND entity_key=v_item.natural_key->>'team_key';
                    IF v_fixture_id IS NULL OR v_home_id IS NULL THEN
                        v_status:='provisional'; v_detail:='DEPENDENCY_FIXTURE_OR_TEAM_NOT_FOUND';
                    ELSIF NOT EXISTS (SELECT 1 FROM openfooty.fixtures f WHERE f.fixture_id=v_fixture_id
                                      AND v_home_id IN (f.home_team_id,f.away_team_id)) THEN
                        v_status:='conflicted'; v_detail:='STATISTIC_TEAM_NOT_FIXTURE_PARTICIPANT';
                    ELSE
                        INSERT INTO openfooty.statistic_definitions(metric_key,version,display_name,scope,value_type,unit,semantics,provider_defined)
                        VALUES(v_item.natural_key->>'metric_key',
                            COALESCE(NULLIF(v_item.candidate_payload->>'version','')::integer,1),
                            v_item.candidate_payload->>'metric_name','team',
                            v_item.candidate_payload->>'value_type',v_item.candidate_payload->>'unit',
                            v_item.candidate_payload->>'semantics',
                            COALESCE((v_item.candidate_payload->>'provider_defined')::boolean,false))
                        ON CONFLICT(metric_key,version) DO NOTHING;
                        SELECT statistic_id INTO v_id FROM openfooty.statistic_definitions
                         WHERE metric_key=v_item.natural_key->>'metric_key'
                           AND version=COALESCE(NULLIF(v_item.candidate_payload->>'version','')::integer,1)
                           AND scope='team';
                        IF v_id IS NULL THEN
                            v_status:='conflicted'; v_detail:='STATISTIC_DEFINITION_MISSING';
                        ELSE
                            INSERT INTO openfooty.fixture_team_statistics(fixture_id,team_id,statistic_id,evidence_id,numeric_value,valid_at,status)
                            VALUES(v_fixture_id,v_home_id,v_id,v_item.evidence_id,
                                (v_item.candidate_payload->>'numeric_value')::numeric,
                                NULLIF(v_item.candidate_payload->>'valid_at','')::timestamptz,'accepted')
                            RETURNING team_stat_id INTO v_id;
                            INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
                            VALUES('team_statistic',v_key,v_id,v_item.payload_sha256);
                        END IF;
                    END IF;
                END IF;

            WHEN 'player_statistic' THEN
                v_key := (v_item.natural_key->>'fixture_key') || '|' || (v_item.natural_key->>'player_key')
                         || '|' || (v_item.natural_key->>'metric_key') || '|' || v_item.evidence_id::text;
                SELECT entity_id,payload_sha256 INTO v_existing,v_existing_hash
                  FROM openfooty.canonical_entity_keys WHERE entity_type='player_statistic' AND entity_key=v_key;
                IF v_existing IS NOT NULL THEN
                    IF v_existing_hash=v_item.payload_sha256 THEN v_status:='unchanged'; v_id:=v_existing;
                    ELSE v_status:='conflicted'; v_detail:='PLAYER_STATISTIC_PAYLOAD_CONFLICT'; END IF;
                ELSE
                    SELECT entity_id INTO v_fixture_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='fixture' AND entity_key=v_item.natural_key->>'fixture_key';
                    SELECT entity_id INTO v_home_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='player' AND entity_key=v_item.natural_key->>'player_key';
                    IF v_fixture_id IS NULL OR v_home_id IS NULL THEN
                        v_status:='provisional'; v_detail:='DEPENDENCY_FIXTURE_OR_PLAYER_NOT_FOUND';
                    ELSE
                        INSERT INTO openfooty.statistic_definitions(metric_key,version,display_name,scope,value_type,unit,semantics,provider_defined)
                        VALUES(v_item.natural_key->>'metric_key',
                            COALESCE(NULLIF(v_item.candidate_payload->>'version','')::integer,1),
                            v_item.candidate_payload->>'metric_name','player',
                            v_item.candidate_payload->>'value_type',v_item.candidate_payload->>'unit',
                            v_item.candidate_payload->>'semantics',
                            COALESCE((v_item.candidate_payload->>'provider_defined')::boolean,false))
                        ON CONFLICT(metric_key,version) DO NOTHING;
                        SELECT statistic_id INTO v_id FROM openfooty.statistic_definitions
                         WHERE metric_key=v_item.natural_key->>'metric_key'
                           AND version=COALESCE(NULLIF(v_item.candidate_payload->>'version','')::integer,1)
                           AND scope='player';
                        IF v_id IS NULL THEN
                            v_status:='conflicted'; v_detail:='STATISTIC_DEFINITION_MISSING';
                        ELSE
                            SELECT entity_id INTO v_away_id FROM openfooty.canonical_entity_keys
                             WHERE entity_type='team' AND entity_key=v_item.candidate_payload->>'team_key';
                            IF NULLIF(v_item.candidate_payload->>'team_key','') IS NOT NULL AND v_away_id IS NULL THEN
                                v_status:='provisional'; v_detail:='DEPENDENCY_PLAYER_TEAM_NOT_FOUND';
                            ELSIF v_away_id IS NOT NULL AND NOT EXISTS (
                                SELECT 1 FROM openfooty.fixtures f WHERE f.fixture_id=v_fixture_id
                                  AND v_away_id IN (f.home_team_id,f.away_team_id)
                            ) THEN
                                v_status:='conflicted'; v_detail:='PLAYER_STATISTIC_TEAM_NOT_FIXTURE_PARTICIPANT';
                            ELSE
                                INSERT INTO openfooty.fixture_player_statistics(fixture_id,player_id,team_id,statistic_id,evidence_id,numeric_value,status)
                                VALUES(v_fixture_id,v_home_id,v_away_id,v_id,v_item.evidence_id,
                                    (v_item.candidate_payload->>'numeric_value')::numeric,'accepted')
                                RETURNING player_stat_id INTO v_id;
                                INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
                                VALUES('player_statistic',v_key,v_id,v_item.payload_sha256);
                            END IF;
                        END IF;
                    END IF;
                END IF;

            WHEN 'standing_snapshot' THEN
                v_key := (v_item.natural_key->>'season_key') || '|' || (v_item.natural_key->>'as_of_at')
                         || '|' || (v_item.natural_key->>'snapshot_kind');
                SELECT entity_id,payload_sha256 INTO v_existing,v_existing_hash
                  FROM openfooty.canonical_entity_keys WHERE entity_type='standing_snapshot' AND entity_key=v_key;
                IF v_existing IS NOT NULL THEN
                    IF v_existing_hash=v_item.payload_sha256 THEN v_status:='unchanged'; v_id:=v_existing;
                    ELSE v_status:='conflicted'; v_detail:='STANDING_SNAPSHOT_PAYLOAD_CONFLICT'; END IF;
                ELSE
                    SELECT entity_id INTO v_season_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='season' AND entity_key=v_item.natural_key->>'season_key';
                    IF v_season_id IS NULL THEN
                        v_status:='provisional'; v_detail:='DEPENDENCY_SEASON_NOT_FOUND';
                    ELSIF jsonb_typeof(v_item.candidate_payload->'rows') <> 'array' OR
                          EXISTS (SELECT 1 FROM jsonb_array_elements(v_item.candidate_payload->'rows') AS x(row_data)
                                  WHERE NOT EXISTS (SELECT 1 FROM openfooty.canonical_entity_keys k
                                      WHERE k.entity_type='team' AND k.entity_key=x.row_data->>'team_key')) THEN
                        v_status:='provisional'; v_detail:='STANDING_ROWS_HAVE_UNRESOLVED_TEAM_KEYS';
                    ELSE
                        INSERT INTO openfooty.standings_snapshots(season_id,as_of_at,source_evidence_id,snapshot_kind,ruleset_version)
                        VALUES(v_season_id,(v_item.natural_key->>'as_of_at')::timestamptz,v_item.evidence_id,
                            v_item.natural_key->>'snapshot_kind',v_item.candidate_payload->>'ruleset_version')
                        RETURNING snapshot_id INTO v_id;
                        FOR v_row IN SELECT value FROM jsonb_array_elements(v_item.candidate_payload->'rows') LOOP
                            SELECT entity_id INTO v_home_id FROM openfooty.canonical_entity_keys
                             WHERE entity_type='team' AND entity_key=v_row->>'team_key';
                            INSERT INTO openfooty.standing_rows(snapshot_id,team_id,played,won,drawn,lost,goals_for,
                                goals_against,goal_difference,points,official_rank,reconstructed_rank)
                            VALUES(v_id,v_home_id,
                                NULLIF(v_row->>'played','')::smallint,NULLIF(v_row->>'won','')::smallint,
                                NULLIF(v_row->>'drawn','')::smallint,NULLIF(v_row->>'lost','')::smallint,
                                NULLIF(v_row->>'goals_for','')::smallint,NULLIF(v_row->>'goals_against','')::smallint,
                                NULLIF(v_row->>'goal_difference','')::integer,NULLIF(v_row->>'points','')::numeric,
                                NULLIF(v_row->>'official_rank','')::smallint,NULLIF(v_row->>'reconstructed_rank','')::smallint);
                        END LOOP;
                        INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
                        VALUES('standing_snapshot',v_key,v_id,v_item.payload_sha256);
                    END IF;
                END IF;

            WHEN 'tactical_assessment' THEN
                v_key := (v_item.natural_key->>'team_key') || '|' || (v_item.natural_key->>'dimension_key')
                         || '|' || COALESCE(v_item.natural_key->>'fixture_key','') || '|'
                         || COALESCE(v_item.candidate_payload->>'valid_from','') || '|' || v_item.evidence_id::text;
                SELECT entity_id,payload_sha256 INTO v_existing,v_existing_hash
                  FROM openfooty.canonical_entity_keys WHERE entity_type='tactical_assessment' AND entity_key=v_key;
                IF v_existing IS NOT NULL THEN
                    IF v_existing_hash=v_item.payload_sha256 THEN v_status:='unchanged'; v_id:=v_existing;
                    ELSE v_status:='conflicted'; v_detail:='TACTICAL_ASSESSMENT_PAYLOAD_CONFLICT'; END IF;
                ELSE
                    SELECT entity_id INTO v_home_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='team' AND entity_key=v_item.natural_key->>'team_key';
                    IF v_home_id IS NULL THEN
                        v_status:='provisional'; v_detail:='DEPENDENCY_TEAM_NOT_FOUND';
                    ELSE
                        INSERT INTO openfooty.tactical_dimensions(dimension_key,display_name,description)
                        VALUES(v_item.natural_key->>'dimension_key',
                            COALESCE(v_item.candidate_payload->>'dimension_name',v_item.natural_key->>'dimension_key'),
                            v_item.candidate_payload->>'dimension_description')
                        ON CONFLICT(dimension_key) DO NOTHING;
                        SELECT dimension_id INTO v_away_id FROM openfooty.tactical_dimensions
                         WHERE dimension_key=v_item.natural_key->>'dimension_key';
                        SELECT entity_id INTO v_fixture_id FROM openfooty.canonical_entity_keys
                         WHERE entity_type='fixture' AND entity_key=v_item.natural_key->>'fixture_key';
                        IF v_item.natural_key ? 'fixture_key' AND v_fixture_id IS NULL THEN
                            v_status:='provisional'; v_detail:='DEPENDENCY_FIXTURE_NOT_FOUND';
                        ELSE
                            INSERT INTO openfooty.tactical_assessments(team_id,fixture_id,dimension_id,evidence_id,
                                assessment_value,confidence,method_version,assessor,valid_from,valid_to,status)
                            VALUES(v_home_id,v_fixture_id,v_away_id,v_item.evidence_id,
                                v_item.candidate_payload->'assessment_value',
                                NULLIF(v_item.candidate_payload->>'confidence','')::numeric,
                                v_item.candidate_payload->>'method_version',v_item.candidate_payload->>'assessor',
                                NULLIF(v_item.candidate_payload->>'valid_from','')::timestamptz,
                                NULLIF(v_item.candidate_payload->>'valid_to','')::timestamptz,'accepted')
                            RETURNING assessment_id INTO v_id;
                            INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
                            VALUES('tactical_assessment',v_key,v_id,v_item.payload_sha256);
                        END IF;
                    END IF;
                END IF;

            WHEN 'tactical_profile' THEN
                v_key := (v_item.natural_key->>'team_key') || '|' || COALESCE(v_item.natural_key->>'season_key','')
                         || '|' || (v_item.natural_key->>'profile_version') || '|'
                         || COALESCE(v_item.candidate_payload->>'valid_from','') || '|' || v_item.evidence_id::text;
                SELECT entity_id,payload_sha256 INTO v_existing,v_existing_hash
                  FROM openfooty.canonical_entity_keys WHERE entity_type='tactical_profile' AND entity_key=v_key;
                IF v_existing IS NOT NULL THEN
                    IF v_existing_hash=v_item.payload_sha256 THEN v_status:='unchanged'; v_id:=v_existing;
                    ELSE v_status:='conflicted'; v_detail:='TACTICAL_PROFILE_PAYLOAD_CONFLICT'; END IF;
                ELSE
                    SELECT entity_id INTO v_home_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='team' AND entity_key=v_item.natural_key->>'team_key';
                    SELECT entity_id INTO v_season_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='season' AND entity_key=v_item.natural_key->>'season_key';
                    IF v_home_id IS NULL THEN
                        v_status:='provisional'; v_detail:='DEPENDENCY_TEAM_NOT_FOUND';
                    ELSIF v_item.natural_key ? 'season_key' AND v_season_id IS NULL THEN
                        v_status:='provisional'; v_detail:='DEPENDENCY_SEASON_NOT_FOUND';
                    ELSE
                        INSERT INTO openfooty.team_tactical_profiles(team_id,season_id,profile_version,profile,evidence_id,
                            confidence,valid_from,valid_to,status)
                        VALUES(v_home_id,v_season_id,v_item.natural_key->>'profile_version',
                            v_item.candidate_payload->'profile',v_item.evidence_id,
                            NULLIF(v_item.candidate_payload->>'confidence','')::numeric,
                            NULLIF(v_item.candidate_payload->>'valid_from','')::timestamptz,
                            NULLIF(v_item.candidate_payload->>'valid_to','')::timestamptz,'accepted')
                        RETURNING profile_id INTO v_id;
                        INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
                        VALUES('tactical_profile',v_key,v_id,v_item.payload_sha256);
                    END IF;
                END IF;

            WHEN 'availability' THEN
                v_key := (v_item.natural_key->>'player_key') || '|' || (v_item.natural_key->>'event_type')
                         || '|' || COALESCE(v_item.candidate_payload->>'valid_from','') || '|' || v_item.evidence_id::text;
                SELECT entity_id,payload_sha256 INTO v_existing,v_existing_hash
                  FROM openfooty.canonical_entity_keys WHERE entity_type='availability' AND entity_key=v_key;
                IF v_existing IS NOT NULL THEN
                    IF v_existing_hash=v_item.payload_sha256 THEN v_status:='unchanged'; v_id:=v_existing;
                    ELSE v_status:='conflicted'; v_detail:='AVAILABILITY_PAYLOAD_CONFLICT'; END IF;
                ELSE
                    SELECT entity_id INTO v_home_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='player' AND entity_key=v_item.natural_key->>'player_key';
                    SELECT entity_id INTO v_away_id FROM openfooty.canonical_entity_keys
                     WHERE entity_type='team' AND entity_key=v_item.candidate_payload->>'team_key';
                    IF v_home_id IS NULL THEN
                        v_status:='provisional'; v_detail:='DEPENDENCY_PLAYER_NOT_FOUND';
                    ELSE
                        INSERT INTO openfooty.availability_events(player_id,team_id,evidence_id,event_type,
                            availability_status,reason,expected_return_from,expected_return_to,valid_from,valid_to)
                        VALUES(v_home_id,v_away_id,v_item.evidence_id,v_item.natural_key->>'event_type',
                            v_item.candidate_payload->>'availability_status',v_item.candidate_payload->>'reason',
                            NULLIF(v_item.candidate_payload->>'expected_return_from','')::date,
                            NULLIF(v_item.candidate_payload->>'expected_return_to','')::date,
                            NULLIF(v_item.candidate_payload->>'valid_from','')::timestamptz,
                            NULLIF(v_item.candidate_payload->>'valid_to','')::timestamptz)
                        RETURNING availability_event_id INTO v_id;
                        INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
                        VALUES('availability',v_key,v_id,v_item.payload_sha256);
                    END IF;
                END IF;

            ELSE
                v_status := 'provisional';
                v_detail := 'AUTO_PROMOTION_NOT_YET_IMPLEMENTED_FOR_PERIMETER';
            END CASE;

        EXCEPTION WHEN data_exception OR integrity_constraint_violation THEN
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
$function$;
ALTER FUNCTION openfooty.promote_ingestion_batch(uuid) OWNER TO openfooty_owner;
INSERT INTO openfooty.schema_migrations(version,description)
VALUES ('018','Ignore provider-specific round labels when matching existing league fixture identity')
ON CONFLICT(version) DO NOTHING;
