-- CONSOLIDATED RECONSTRUCTED CANDIDATE FOR MIGRATIONS 021–030.
-- The prediction-qualified statistics view joins the exact source_model_eligibility
-- scope and requires verified evidence, source URL and content hash; it is fail-closed.
-- Original migration SQL files for 021–030 were not recovered.
-- This candidate was reconstructed from the 020 recovery snapshot and the final
-- 030 dev schema, then replayed on Neon test branch br-sweet-block-bikwj7xl.
-- It intentionally excludes dev-only objects:
--   openfooty.stg_phase1_domestic_history_20261221
--   openfooty.v_prediction_data_readiness_diagnostics
-- It also excludes the manual app_runtime grant on promote_ingestion_batch and
-- all data rows (identity approvals and source eligibility approvals).
-- Default privileges inherited from migration 012 grant worker access to new
-- objects. Existing app_readonly grants are preserved by CREATE OR REPLACE VIEW.
BEGIN;
ALTER TABLE openfooty.team_identity_merges
  ADD COLUMN evidence_id uuid NULL,
  ADD COLUMN approval_status text NOT NULL DEFAULT 'pending',
  ADD COLUMN reviewed_by text NULL,
  ADD COLUMN reviewed_at timestamptz NULL,
  ADD COLUMN review_notes text NULL;

ALTER TABLE openfooty.team_identity_merges ADD CONSTRAINT team_identity_merges_approval_status_check CHECK (approval_status IN ('pending','approved','rejected'));

ALTER TABLE openfooty.team_identity_merges ADD CONSTRAINT team_identity_merges_approval_evidence_check CHECK (approval_status <> 'approved' OR (evidence_id IS NOT NULL AND reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL));

ALTER TABLE openfooty.team_identity_merges ADD CONSTRAINT team_identity_merges_evidence_id_fkey FOREIGN KEY (evidence_id) REFERENCES openfooty.evidence_records(evidence_id);

CREATE OR REPLACE FUNCTION openfooty.normalize_team_name(p text)
 RETURNS text
 LANGUAGE sql
 IMMUTABLE
AS $function$
                     SELECT lower(regexp_replace(translate(coalesce(p,''),
                       'áàäâãåéèëêíìïîóòöôõúùüûñçß','aaaaaaeeeeiiiiooooouuuuncs'),
                       '[^a-zA-Z0-9]+','','g'))
                   $function$;;

ALTER FUNCTION openfooty.normalize_team_name(p text) OWNER TO openfooty_owner;

CREATE OR REPLACE FUNCTION openfooty.canonical_team_id(input_team_id uuid)
 RETURNS uuid
 LANGUAGE sql
 STABLE
AS $function$
  SELECT COALESCE(
    (SELECT canonical_team_id
       FROM openfooty.team_identity_merges
      WHERE old_team_id = input_team_id
        AND approval_status = 'approved'),
    input_team_id
  )
$function$;;

ALTER FUNCTION openfooty.canonical_team_id(input_team_id uuid) OWNER TO openfooty_owner;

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
                    ELSIF NOT EXISTS (
                        SELECT 1
                          FROM openfooty.fixtures f
                         WHERE f.fixture_id=v_fixture_id
                           AND (
                               v_home_id IN (f.home_team_id,f.away_team_id)
                               OR EXISTS (
                                   SELECT 1
                                     FROM openfooty.team_identity_merges m
                                    WHERE m.old_team_id IN (f.home_team_id,f.away_team_id)
                                      AND m.canonical_team_id=v_home_id
                                      AND m.approval_status='approved'
                               )
                           )
                    ) THEN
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
$function$;;

ALTER FUNCTION openfooty.promote_ingestion_batch(p_batch_id uuid) OWNER TO openfooty_owner;

CREATE OR REPLACE FUNCTION openfooty.quarantine_unscored_placeholder(p_result_id uuid, p_resolution_evidence_id uuid, p_reason text)
 RETURNS void
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog', 'openfooty'
AS $function$
DECLARE v_fixture_id UUID; v_home_score SMALLINT; v_away_score SMALLINT; v_status TEXT; v_source_url TEXT; v_claim JSONB;
BEGIN
 IF NULLIF(btrim(p_reason),'') IS NULL THEN RAISE EXCEPTION 'A non-empty quarantine reason is required'; END IF;
 SELECT r.fixture_id,r.home_score,r.away_score,r.status,e.source_url INTO v_fixture_id,v_home_score,v_away_score,v_status,v_source_url
 FROM openfooty.fixture_results r JOIN openfooty.evidence_records e ON e.evidence_id=r.evidence_id
 WHERE r.result_id=p_result_id FOR UPDATE OF r;
 IF NOT FOUND OR v_status<>'accepted' THEN RAISE EXCEPTION 'Target result % is missing or not accepted',p_result_id; END IF;
 IF v_home_score<>0 OR v_away_score<>0 OR v_source_url NOT LIKE '%/2025-26/it.2.json' THEN
  RAISE EXCEPTION 'Target is not a zero-score placeholder from the audited Serie B source';
 END IF;
 SELECT structured_claim INTO v_claim FROM openfooty.evidence_records
 WHERE evidence_id=p_resolution_evidence_id AND classification='verified';
 IF NOT FOUND OR NOT COALESCE(v_claim->'fixture_ids' ? v_fixture_id::text,false) THEN
  RAISE EXCEPTION 'Verified placeholder audit evidence does not identify fixture %',v_fixture_id;
 END IF;
 UPDATE openfooty.fixture_results SET status='provisional',superseded_at=NULL
 WHERE result_id=p_result_id AND status='accepted';
 INSERT INTO openfooty.canonical_change_log(perimeter,entity_key,action,actor,reason)
 VALUES('fixture_result',jsonb_build_object('fixture_id',v_fixture_id,'result_id',p_result_id,
 'quarantined_score',jsonb_build_array(0,0),'resolution_evidence_id',p_resolution_evidence_id),
 'manual_review','phase1-placeholder-quarantine',p_reason);
END;
$function$;;

ALTER FUNCTION openfooty.quarantine_unscored_placeholder(p_result_id uuid, p_resolution_evidence_id uuid, p_reason text) OWNER TO openfooty_owner;

CREATE OR REPLACE FUNCTION openfooty.register_existing_fixture_key(p_fixture_id uuid, p_actor text, p_reason text)
 RETURNS text
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog', 'openfooty'
AS $function$
DECLARE
 v_fixture openfooty.fixtures%ROWTYPE; v_existing_key TEXT; v_key TEXT;
 v_snapshot JSONB; v_hash TEXT; v_registered_id UUID;
BEGIN
 IF NULLIF(btrim(p_actor),'') IS NULL OR NULLIF(btrim(p_reason),'') IS NULL THEN
  RAISE EXCEPTION 'Actor and reason are required for legacy fixture key registration';
 END IF;
 SELECT * INTO v_fixture FROM openfooty.fixtures WHERE fixture_id=p_fixture_id FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Fixture % does not exist',p_fixture_id; END IF;
 SELECT entity_key INTO v_existing_key FROM openfooty.canonical_entity_keys
  WHERE entity_type='fixture' AND entity_id=p_fixture_id ORDER BY created_at,entity_key LIMIT 1;
 IF v_existing_key IS NOT NULL THEN RETURN v_existing_key; END IF;
 v_key := 'legacy-fixture:' || p_fixture_id::text;
 v_snapshot := jsonb_build_object('fixture_id',v_fixture.fixture_id,'season_id',v_fixture.season_id,
  'stage_id',v_fixture.stage_id,'home_team_id',v_fixture.home_team_id,'away_team_id',v_fixture.away_team_id,
  'venue_id',v_fixture.venue_id,'neutral_venue',v_fixture.neutral_venue,
  'round_label',v_fixture.round_label,'lifecycle_status',v_fixture.lifecycle_status);
 v_hash := encode(public.digest(convert_to(v_snapshot::text,'UTF8'),'sha256'),'hex');
 INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
 VALUES('fixture',v_key,p_fixture_id,v_hash) ON CONFLICT(entity_type,entity_key) DO NOTHING;
 SELECT entity_id INTO v_registered_id FROM openfooty.canonical_entity_keys
  WHERE entity_type='fixture' AND entity_key=v_key;
 IF v_registered_id IS DISTINCT FROM p_fixture_id THEN
  RAISE EXCEPTION 'Legacy fixture key % is already bound to a different fixture',v_key;
 END IF;
 INSERT INTO openfooty.canonical_change_log(perimeter,entity_key,action,new_sha256,actor,reason)
 VALUES('fixture',v_snapshot,'insert',v_hash,p_actor,p_reason);
 RETURN v_key;
END;
$function$;;

ALTER FUNCTION openfooty.register_existing_fixture_key(p_fixture_id uuid, p_actor text, p_reason text) OWNER TO openfooty_owner;

CREATE OR REPLACE FUNCTION openfooty.resolve_fixture_result_conflict(p_correct_result_id uuid, p_resolution_evidence_id uuid, p_reason text)
 RETURNS integer
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog', 'openfooty'
AS $function$
DECLARE v_fixture_id UUID; v_home_score SMALLINT; v_away_score SMALLINT; v_basis TEXT; v_old_status TEXT; v_claim JSONB; v_claim_home INTEGER; v_claim_away INTEGER; v_superseded INTEGER:=0; v_other RECORD;
BEGIN
 IF NULLIF(btrim(p_reason),'') IS NULL THEN RAISE EXCEPTION 'A non-empty correction reason is required'; END IF;
 SELECT fixture_id,home_score,away_score,result_basis,status INTO v_fixture_id,v_home_score,v_away_score,v_basis,v_old_status
 FROM openfooty.fixture_results WHERE result_id=p_correct_result_id FOR UPDATE;
 IF NOT FOUND OR v_old_status NOT IN ('accepted','superseded','provisional') THEN
  RAISE EXCEPTION 'Correct result row % is missing or has unsupported status',p_correct_result_id;
 END IF;
 SELECT structured_claim INTO v_claim FROM openfooty.evidence_records
 WHERE evidence_id=p_resolution_evidence_id AND classification='verified';
 IF NOT FOUND THEN RAISE EXCEPTION 'Resolution evidence must exist and be classified verified'; END IF;
 IF v_claim->>'fixture_id' IS DISTINCT FROM v_fixture_id::text THEN
  RAISE EXCEPTION 'Resolution evidence does not identify target fixture %',v_fixture_id;
 END IF;
 v_claim_home:=COALESCE(NULLIF(v_claim->>'home_score','')::integer,NULLIF(v_claim->>'regulation_home_score','')::integer);
 v_claim_away:=COALESCE(NULLIF(v_claim->>'away_score','')::integer,NULLIF(v_claim->>'regulation_away_score','')::integer);
 IF v_claim_home IS DISTINCT FROM v_home_score::integer OR v_claim_away IS DISTINCT FROM v_away_score::integer THEN
  RAISE EXCEPTION 'Verified evidence score does not match selected replacement result';
 END IF;
 FOR v_other IN SELECT result_id,home_score,away_score,result_basis FROM openfooty.fixture_results
  WHERE fixture_id=v_fixture_id AND result_id<>p_correct_result_id AND status='accepted' FOR UPDATE
 LOOP
  UPDATE openfooty.fixture_results SET status='superseded',superseded_at=now() WHERE result_id=v_other.result_id;
  INSERT INTO openfooty.canonical_change_log(perimeter,entity_key,action,actor,reason)
  VALUES('fixture_result',jsonb_build_object('fixture_id',v_fixture_id,'result_id',v_other.result_id,
   'superseded_score',jsonb_build_array(v_other.home_score,v_other.away_score),'result_basis',v_other.result_basis,
   'replacement_result_id',p_correct_result_id,'resolution_evidence_id',p_resolution_evidence_id),
   'supersede','phase1-controlled-result-repair',p_reason);
  v_superseded:=v_superseded+1;
 END LOOP;
 UPDATE openfooty.fixture_results SET evidence_id=p_resolution_evidence_id,status='accepted',superseded_at=NULL
 WHERE result_id=p_correct_result_id;
 INSERT INTO openfooty.canonical_change_log(perimeter,entity_key,action,actor,reason)
 VALUES('fixture_result',jsonb_build_object('fixture_id',v_fixture_id,'result_id',p_correct_result_id,
  'accepted_score',jsonb_build_array(v_home_score,v_away_score),'result_basis',v_basis,
  'resolution_evidence_id',p_resolution_evidence_id),
  'resolve_conflict','phase1-controlled-result-repair',p_reason);
 RETURN v_superseded;
END;
$function$;;

ALTER FUNCTION openfooty.resolve_fixture_result_conflict(p_correct_result_id uuid, p_resolution_evidence_id uuid, p_reason text) OWNER TO openfooty_owner;

CREATE OR REPLACE FUNCTION openfooty.set_fixture_lifecycle_from_evidence(p_fixture_id uuid, p_lifecycle_status text, p_evidence_id uuid, p_reason text)
 RETURNS void
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog', 'openfooty'
AS $function$
DECLARE v_claim JSONB; v_previous_status TEXT;
BEGIN
 IF p_lifecycle_status NOT IN ('scheduled','postponed','cancelled','abandoned','live','completed','unknown') THEN RAISE EXCEPTION 'Unsupported fixture lifecycle status %',p_lifecycle_status; END IF;
 IF NULLIF(btrim(p_reason),'') IS NULL THEN RAISE EXCEPTION 'A non-empty lifecycle correction reason is required'; END IF;
 SELECT structured_claim INTO v_claim FROM openfooty.evidence_records WHERE evidence_id=p_evidence_id AND classification='verified';
 IF NOT FOUND OR v_claim->>'fixture_id' IS DISTINCT FROM p_fixture_id::text THEN RAISE EXCEPTION 'Verified lifecycle evidence does not identify fixture %',p_fixture_id; END IF;
 SELECT lifecycle_status INTO v_previous_status FROM openfooty.fixtures WHERE fixture_id=p_fixture_id FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Fixture % not found',p_fixture_id; END IF;
 IF p_lifecycle_status='completed' AND NOT EXISTS(SELECT 1 FROM openfooty.fixture_results r WHERE r.fixture_id=p_fixture_id AND r.status='accepted') THEN
  RAISE EXCEPTION 'Cannot mark fixture completed without an accepted result';
 END IF;
 UPDATE openfooty.fixtures SET lifecycle_status=p_lifecycle_status WHERE fixture_id=p_fixture_id;
 INSERT INTO openfooty.canonical_change_log(perimeter,entity_key,action,actor,reason)
 VALUES('fixture',jsonb_build_object('fixture_id',p_fixture_id,'previous_lifecycle_status',v_previous_status,
 'new_lifecycle_status',p_lifecycle_status,'resolution_evidence_id',p_evidence_id),
 'update','phase1-controlled-lifecycle-repair',p_reason);
END;
$function$;;

ALTER FUNCTION openfooty.set_fixture_lifecycle_from_evidence(p_fixture_id uuid, p_lifecycle_status text, p_evidence_id uuid, p_reason text) OWNER TO openfooty_owner;

CREATE OR REPLACE FUNCTION openfooty.supersede_fixture_result(p_result_id uuid, p_resolution_evidence_id uuid, p_reason text)
 RETURNS void
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog', 'openfooty'
AS $function$
DECLARE v_fixture_id UUID; v_home_score SMALLINT; v_away_score SMALLINT; v_basis TEXT; v_status TEXT; v_classification TEXT;
BEGIN
 IF NULLIF(btrim(p_reason),'') IS NULL THEN RAISE EXCEPTION 'A non-empty correction reason is required'; END IF;
 SELECT fixture_id,home_score,away_score,result_basis,status INTO v_fixture_id,v_home_score,v_away_score,v_basis,v_status
 FROM openfooty.fixture_results WHERE result_id=p_result_id FOR UPDATE;
 IF NOT FOUND OR v_status<>'accepted' THEN RAISE EXCEPTION 'Target result % is missing or not accepted',p_result_id; END IF;
 SELECT classification INTO v_classification FROM openfooty.evidence_records WHERE evidence_id=p_resolution_evidence_id;
 IF NOT FOUND OR v_classification<>'verified' THEN RAISE EXCEPTION 'Resolution evidence must exist and be classified verified'; END IF;
 IF NOT EXISTS(SELECT 1 FROM openfooty.fixture_results r WHERE r.fixture_id=v_fixture_id AND r.result_id<>p_result_id AND r.status='accepted') THEN
  RAISE EXCEPTION 'A replacement accepted result must exist before supersession';
 END IF;
 UPDATE openfooty.fixture_results SET status='superseded',superseded_at=now() WHERE result_id=p_result_id AND status='accepted';
 INSERT INTO openfooty.canonical_change_log(perimeter,entity_key,action,actor,reason)
 VALUES('fixture_result',jsonb_build_object('fixture_id',v_fixture_id,'result_id',p_result_id,
 'superseded_score',jsonb_build_array(v_home_score,v_away_score),'result_basis',v_basis,
 'resolution_evidence_id',p_resolution_evidence_id),'supersede','phase1-controlled-result-repair',p_reason);
END;
$function$;;

ALTER FUNCTION openfooty.supersede_fixture_result(p_result_id uuid, p_resolution_evidence_id uuid, p_reason text) OWNER TO openfooty_owner;

CREATE TABLE openfooty.source_model_eligibility (
  eligibility_id uuid NOT NULL DEFAULT gen_random_uuid(),
  source_id uuid NOT NULL,
  competition_id uuid NOT NULL,
  season_id uuid NOT NULL,
  statistic_id uuid NOT NULL,
  training_allowed boolean NOT NULL DEFAULT false,
  prediction_allowed boolean NOT NULL DEFAULT false,
  approval_ref text NOT NULL,
  approved_by text NOT NULL,
  approved_at timestamptz NOT NULL,
  notes text NULL,
  CONSTRAINT source_model_eligibility_pkey PRIMARY KEY(eligibility_id),
  CONSTRAINT source_model_eligibility_requires_use CHECK (training_allowed OR prediction_allowed),
  CONSTRAINT source_model_eligibility_scope_unique UNIQUE(source_id,competition_id,season_id,statistic_id),
  CONSTRAINT source_model_eligibility_competition_id_fkey FOREIGN KEY(competition_id) REFERENCES openfooty.competitions(competition_id),
  CONSTRAINT source_model_eligibility_season_id_fkey FOREIGN KEY(season_id) REFERENCES openfooty.competition_seasons(season_id),
  CONSTRAINT source_model_eligibility_source_id_fkey FOREIGN KEY(source_id) REFERENCES openfooty.sources(source_id),
  CONSTRAINT source_model_eligibility_statistic_id_fkey FOREIGN KEY(statistic_id) REFERENCES openfooty.statistic_definitions(statistic_id)
);

ALTER TABLE openfooty.source_model_eligibility OWNER TO openfooty_owner;

COMMENT ON TABLE openfooty.source_model_eligibility IS 'Fail-closed, exact-scope approval register for using accepted team match statistics in training or prediction. Rows must be explicitly approved per source, competition, season and statistic; absence means not eligible. Canonical evidence remains preserved regardless of eligibility.';

CREATE OR REPLACE VIEW openfooty.v_prediction_fixtures AS
 SELECT f.fixture_id,
    c.competition_id,
    c.slug AS competition_key,
    c.name AS competition_name,
    s.season_id,
    s.season_key,
    s.display_name AS season_name,
    f.stage_id,
    f.round_label,
    f.home_team_id,
    ht.canonical_name AS home_team,
    f.away_team_id,
    away_t.canonical_name AS away_team,
    f.venue_id,
    f.neutral_venue,
    f.lifecycle_status,
    sch.local_kickoff,
    sch.timezone_name,
    sch.kickoff_utc,
    sch.schedule_status,
    sch.observed_at AS schedule_observed_at,
    sch.evidence_id AS schedule_evidence_id,
    COALESCE(hm.canonical_team_id, f.home_team_id) AS home_canonical_team_id,
    COALESCE(hct.canonical_name, ht.canonical_name) AS home_canonical_team_name,
    COALESCE(am.canonical_team_id, f.away_team_id) AS away_canonical_team_id,
    COALESCE(act.canonical_name, away_t.canonical_name) AS away_canonical_team_name
   FROM openfooty.fixtures f
     JOIN openfooty.competition_seasons s ON s.season_id = f.season_id
     JOIN openfooty.competitions c ON c.competition_id = s.competition_id
     JOIN openfooty.teams ht ON ht.team_id = f.home_team_id
     JOIN openfooty.teams away_t ON away_t.team_id = f.away_team_id
     LEFT JOIN openfooty.team_identity_merges hm ON hm.old_team_id = f.home_team_id AND hm.approval_status = 'approved'::text
     LEFT JOIN openfooty.teams hct ON hct.team_id = hm.canonical_team_id
     LEFT JOIN openfooty.team_identity_merges am ON am.old_team_id = f.away_team_id AND am.approval_status = 'approved'::text
     LEFT JOIN openfooty.teams act ON act.team_id = am.canonical_team_id
     LEFT JOIN openfooty.fixture_schedule_observations sch ON sch.fixture_id = f.fixture_id AND sch.is_current = true;;

ALTER VIEW openfooty.v_prediction_fixtures OWNER TO openfooty_owner;

CREATE OR REPLACE VIEW openfooty.v_prediction_team_statistics AS
 SELECT st.team_stat_id,
    st.fixture_id,
    st.team_id,
    t.canonical_name AS team_name,
    d.metric_key,
    d.display_name AS metric_name,
    d.value_type,
    d.unit,
    d.semantics,
    st.numeric_value,
    st.valid_at,
    st.recorded_at,
    st.evidence_id,
    e.source_url,
    e.observed_at,
    COALESCE(m.canonical_team_id, st.team_id) AS canonical_team_id,
    COALESCE(ct.canonical_name, t.canonical_name) AS canonical_team_name
   FROM openfooty.fixture_team_statistics st
     JOIN openfooty.teams t ON t.team_id = st.team_id
     JOIN openfooty.statistic_definitions d ON d.statistic_id = st.statistic_id
     JOIN openfooty.evidence_records e ON e.evidence_id = st.evidence_id
     LEFT JOIN openfooty.team_identity_merges m ON m.old_team_id = st.team_id AND m.approval_status = 'approved'::text
     LEFT JOIN openfooty.teams ct ON ct.team_id = m.canonical_team_id
  WHERE st.status = 'accepted'::text;;

ALTER VIEW openfooty.v_prediction_team_statistics OWNER TO openfooty_owner;

CREATE OR REPLACE VIEW openfooty.v_prediction_tactical_profiles AS
 SELECT p.profile_id,
    p.team_id,
    t.canonical_name AS team_name,
    p.season_id,
    s.season_key,
    p.profile_version,
    p.profile,
    p.confidence,
    p.valid_from,
    p.valid_to,
    p.recorded_at,
    p.evidence_id,
    e.source_url,
    e.observed_at,
    COALESCE(m.canonical_team_id, p.team_id) AS canonical_team_id,
    COALESCE(ct.canonical_name, t.canonical_name) AS canonical_team_name
   FROM openfooty.team_tactical_profiles p
     JOIN openfooty.teams t ON t.team_id = p.team_id
     LEFT JOIN openfooty.competition_seasons s ON s.season_id = p.season_id
     JOIN openfooty.evidence_records e ON e.evidence_id = p.evidence_id
     LEFT JOIN openfooty.team_identity_merges m ON m.old_team_id = p.team_id AND m.approval_status = 'approved'::text
     LEFT JOIN openfooty.teams ct ON ct.team_id = m.canonical_team_id
  WHERE p.status = 'accepted'::text;;

ALTER VIEW openfooty.v_prediction_tactical_profiles OWNER TO openfooty_owner;

CREATE OR REPLACE VIEW openfooty.v_prediction_tactical_assessments AS
 SELECT a.assessment_id,
    a.team_id,
    t.canonical_name AS team_name,
    a.fixture_id,
    d.dimension_key,
    d.display_name AS dimension_name,
    a.assessment_value,
    a.confidence,
    a.method_version,
    a.assessor,
    a.valid_from,
    a.valid_to,
    a.recorded_at,
    a.evidence_id,
    e.source_url,
    e.observed_at,
    COALESCE(m.canonical_team_id, a.team_id) AS canonical_team_id,
    COALESCE(ct.canonical_name, t.canonical_name) AS canonical_team_name,
    COALESCE(f.season_id, tp.season_id) AS season_id,
    COALESCE(fs.season_key, ps.season_key, a.assessment_value ->> 'season_key'::text, e.structured_claim ->> 'season_key'::text,
        CASE
            WHEN (a.assessment_value ->> 'season'::text) ~ '^[0-9]{4}/[0-9]{2}$'::text THEN 'seasonal:'::text || replace(a.assessment_value ->> 'season'::text, '/'::text, '-'::text)
            ELSE NULL::text
        END) AS season_key
   FROM openfooty.tactical_assessments a
     JOIN openfooty.teams t ON t.team_id = a.team_id
     JOIN openfooty.tactical_dimensions d ON d.dimension_id = a.dimension_id
     JOIN openfooty.evidence_records e ON e.evidence_id = a.evidence_id
     LEFT JOIN openfooty.team_identity_merges m ON m.old_team_id = a.team_id AND m.approval_status = 'approved'::text
     LEFT JOIN openfooty.teams ct ON ct.team_id = m.canonical_team_id
     LEFT JOIN openfooty.fixtures f ON f.fixture_id = a.fixture_id
     LEFT JOIN openfooty.competition_seasons fs ON fs.season_id = f.season_id
     LEFT JOIN openfooty.team_tactical_profiles tp ON tp.evidence_id = a.evidence_id
     LEFT JOIN openfooty.competition_seasons ps ON ps.season_id = tp.season_id
  WHERE a.status = 'accepted'::text;;

ALTER VIEW openfooty.v_prediction_tactical_assessments OWNER TO openfooty_owner;

CREATE OR REPLACE VIEW openfooty.v_team_season_memberships_canonical AS
 WITH normalized AS (
         SELECT sm.membership_id,
            sm.team_id AS source_team_id,
            COALESCE(m.canonical_team_id, sm.team_id) AS canonical_team_id,
            sm.season_id,
            sm.membership_status,
            sm.valid_from,
            sm.valid_to,
            sm.created_at,
            m.old_team_id IS NOT NULL AS identity_mapped
           FROM openfooty.team_season_memberships sm
             LEFT JOIN openfooty.team_identity_merges m ON m.old_team_id = sm.team_id AND m.approval_status = 'approved'::text
        )
 SELECT n.canonical_team_id,
    t.canonical_name AS canonical_team_name,
    n.season_id,
    cs.season_key,
    cs.display_name AS season_name,
    array_agg(n.membership_id ORDER BY n.membership_id) AS membership_ids,
    array_agg(DISTINCT n.source_team_id ORDER BY n.source_team_id) AS source_team_ids,
    array_agg(DISTINCT n.membership_status ORDER BY n.membership_status) AS membership_statuses,
    count(*) AS membership_row_count,
    count(DISTINCT n.source_team_id) AS source_team_id_count,
    count(DISTINCT n.membership_status) > 1 AS membership_status_conflict,
    min(n.valid_from) AS valid_from,
    max(n.valid_to) AS valid_to,
    bool_or(n.identity_mapped) AS contains_approved_identity_mapping
   FROM normalized n
     JOIN openfooty.teams t ON t.team_id = n.canonical_team_id
     JOIN openfooty.competition_seasons cs ON cs.season_id = n.season_id
  GROUP BY n.canonical_team_id, t.canonical_name, n.season_id, cs.season_key, cs.display_name;;

ALTER VIEW openfooty.v_team_season_memberships_canonical OWNER TO openfooty_owner;

CREATE OR REPLACE VIEW openfooty.v_phase1_fixture_reconciliation_review AS
 WITH normalized AS (
         SELECT f.fixture_id,
            f.season_id,
            f.lifecycle_status,
            f.home_team_id,
            f.away_team_id,
            COALESCE(hm.canonical_team_id, f.home_team_id) AS home_canonical_team_id,
            COALESCE(am.canonical_team_id, f.away_team_id) AS away_canonical_team_id,
            sch.kickoff_utc,
            ht.canonical_name AS home_team,
            at.canonical_name AS away_team
           FROM openfooty.fixtures f
             JOIN openfooty.teams ht ON ht.team_id = f.home_team_id
             JOIN openfooty.teams at ON at.team_id = f.away_team_id
             LEFT JOIN openfooty.team_identity_merges hm ON hm.old_team_id = f.home_team_id AND hm.approval_status = 'approved'::text
             LEFT JOIN openfooty.team_identity_merges am ON am.old_team_id = f.away_team_id AND am.approval_status = 'approved'::text
             LEFT JOIN openfooty.fixture_schedule_observations sch ON sch.fixture_id = f.fixture_id AND sch.is_current = true
        ), grouped AS (
         SELECT n.fixture_id,
            n.season_id,
            n.lifecycle_status,
            n.home_team_id,
            n.away_team_id,
            n.home_canonical_team_id,
            n.away_canonical_team_id,
            n.kickoff_utc,
            n.home_team,
            n.away_team,
            count(*) OVER (PARTITION BY n.season_id, n.home_canonical_team_id, n.away_canonical_team_id, n.kickoff_utc) AS candidate_group_size
           FROM normalized n
          WHERE n.kickoff_utc IS NOT NULL
        )
 SELECT fixture_id,
    season_id,
    lifecycle_status,
    home_team_id,
    away_team_id,
    home_canonical_team_id,
    away_canonical_team_id,
    kickoff_utc,
    home_team,
    away_team,
    candidate_group_size
   FROM grouped
  WHERE candidate_group_size > 1;;

ALTER VIEW openfooty.v_phase1_fixture_reconciliation_review OWNER TO openfooty_owner;

CREATE OR REPLACE VIEW openfooty.v_phase1_result_review AS
 WITH candidate_results AS (
         SELECT f.fixture_id,
            c.slug AS competition_key,
            s.season_key,
            ht.canonical_name AS home_team,
            at.canonical_name AS away_team,
            r.result_id,
            r.status,
            r.home_score,
            r.away_score,
            r.result_basis,
            r.valid_at,
            r.evidence_id,
            e.source_url
           FROM openfooty.fixture_results r
             JOIN openfooty.fixtures f ON f.fixture_id = r.fixture_id
             JOIN openfooty.competition_seasons s ON s.season_id = f.season_id
             JOIN openfooty.competitions c ON c.competition_id = s.competition_id
             JOIN openfooty.teams ht ON ht.team_id = f.home_team_id
             JOIN openfooty.teams at ON at.team_id = f.away_team_id
             LEFT JOIN openfooty.evidence_records e ON e.evidence_id = r.evidence_id
          WHERE r.status = ANY (ARRAY['accepted'::text, 'provisional'::text])
        ), grouped AS (
         SELECT candidate_results.fixture_id,
            candidate_results.competition_key,
            candidate_results.season_key,
            candidate_results.home_team,
            candidate_results.away_team,
            candidate_results.result_id,
            candidate_results.status,
            candidate_results.home_score,
            candidate_results.away_score,
            candidate_results.result_basis,
            candidate_results.valid_at,
            candidate_results.evidence_id,
            candidate_results.source_url,
            count(*) OVER (PARTITION BY candidate_results.fixture_id) AS result_record_count
           FROM candidate_results
        )
 SELECT fixture_id,
    competition_key,
    season_key,
    home_team,
    away_team,
    result_id,
    status,
    home_score,
    away_score,
    result_basis,
    valid_at,
    evidence_id,
    source_url,
    result_record_count
   FROM grouped
  WHERE result_record_count > 1;;

ALTER VIEW openfooty.v_phase1_result_review OWNER TO openfooty_owner;

CREATE OR REPLACE VIEW openfooty.v_phase1_schedule_gap_review AS
 SELECT f.fixture_id,
    c.slug AS competition_key,
    s.season_key,
    ht.canonical_name AS home_team,
    at.canonical_name AS away_team,
    f.lifecycle_status,
    f.venue_id,
    v.name AS venue_name,
    v.city AS venue_city,
    v.country_code AS venue_country_code,
    v.timezone_name AS venue_timezone,
    sch.local_kickoff,
    sch.timezone_name AS schedule_timezone,
    sch.kickoff_utc,
    sch.evidence_id,
        CASE
            WHEN sch.fixture_id IS NULL THEN 'missing_schedule_observation'::text
            WHEN sch.local_kickoff IS NULL THEN 'missing_local_kickoff_and_utc'::text
            WHEN sch.timezone_name IS NULL AND sch.local_kickoff::time without time zone = '00:00:00'::time without time zone THEN 'date_only_or_midnight_requires_verification'::text
            WHEN sch.timezone_name IS NULL THEN 'missing_timezone_and_utc'::text
            ELSE 'missing_utc_other_reason'::text
        END AS gap_reason
   FROM openfooty.fixtures f
     JOIN openfooty.competition_seasons s ON s.season_id = f.season_id
     JOIN openfooty.competitions c ON c.competition_id = s.competition_id
     JOIN openfooty.teams ht ON ht.team_id = f.home_team_id
     JOIN openfooty.teams at ON at.team_id = f.away_team_id
     LEFT JOIN openfooty.venues v ON v.venue_id = f.venue_id
     LEFT JOIN openfooty.fixture_schedule_observations sch ON sch.fixture_id = f.fixture_id AND sch.is_current = true
  WHERE sch.kickoff_utc IS NULL;;

ALTER VIEW openfooty.v_phase1_schedule_gap_review OWNER TO openfooty_owner;

CREATE OR REPLACE VIEW openfooty.v_phase1_team_identity_review AS
 SELECT m.old_team_id,
    m.old_name,
    m.canonical_team_id,
    m.canonical_name,
    m.merged_at,
    m.evidence_id,
    m.approval_status,
    m.reviewed_by,
    m.reviewed_at,
    m.review_notes,
    m.evidence_id IS NOT NULL AS has_linked_evidence,
    (EXISTS ( SELECT 1
           FROM openfooty.fixtures f
          WHERE f.home_team_id = m.old_team_id OR f.away_team_id = m.old_team_id)) AS has_fixture_references,
    ( SELECT count(*) AS count
           FROM openfooty.team_season_memberships x
          WHERE x.team_id = m.old_team_id) AS season_membership_count,
    ( SELECT count(*) AS count
           FROM openfooty.fixture_team_statistics x
          WHERE x.team_id = m.old_team_id) AS team_statistic_count,
    ( SELECT count(*) AS count
           FROM openfooty.tactical_assessments x
          WHERE x.team_id = m.old_team_id) AS tactical_assessment_count,
    ( SELECT count(*) AS count
           FROM openfooty.team_tactical_profiles x
          WHERE x.team_id = m.old_team_id) AS tactical_profile_count,
    COALESCE(ax.alias_source_count, 0::bigint) AS alias_source_count,
    COALESCE(ax.source_native_ids, '[]'::jsonb) AS source_native_ids,
    COALESCE(ax.source_keys, '[]'::jsonb) AS alias_sources,
        CASE
            WHEN ax.alias_source_count > 0 AND ((( SELECT count(*) AS count
               FROM openfooty.fixture_team_statistics x
              WHERE x.team_id = m.old_team_id)) + (( SELECT count(*) AS count
               FROM openfooty.tactical_assessments x
              WHERE x.team_id = m.old_team_id)) + (( SELECT count(*) AS count
               FROM openfooty.team_tactical_profiles x
              WHERE x.team_id = m.old_team_id))) > 0 THEN 'crosswalk_available_history_attached'::text
            WHEN ax.alias_source_count > 0 THEN 'crosswalk_available_no_attached_history'::text
            WHEN lower(TRIM(BOTH FROM m.old_name)) = lower(TRIM(BOTH FROM m.canonical_name)) THEN 'name_match_only_needs_identity_proof'::text
            ELSE 'name_variant_needs_identity_proof'::text
        END AS review_priority
   FROM openfooty.team_identity_merges m
     LEFT JOIN LATERAL ( SELECT count(DISTINCT a.source_id) AS alias_source_count,
            jsonb_agg(DISTINCT a.source_native_id) FILTER (WHERE a.source_native_id IS NOT NULL) AS source_native_ids,
            jsonb_agg(DISTINCT s.source_key) FILTER (WHERE s.source_key IS NOT NULL) AS source_keys
           FROM openfooty.team_aliases a
             LEFT JOIN openfooty.sources s ON s.source_id = a.source_id
          WHERE a.team_id = m.canonical_team_id AND lower(TRIM(BOTH FROM a.alias)) = lower(TRIM(BOTH FROM m.old_name))) ax ON true;;

ALTER VIEW openfooty.v_phase1_team_identity_review OWNER TO openfooty_owner;

CREATE OR REPLACE VIEW openfooty.v_prediction_qualified_team_statistics AS
 SELECT p.team_stat_id,
    p.fixture_id,
    p.team_id,
    p.team_name,
    p.metric_key,
    p.metric_name,
    p.value_type,
    p.unit,
    p.semantics,
    p.numeric_value,
    p.valid_at,
    p.recorded_at,
    p.evidence_id,
    p.source_url,
    p.observed_at,
    p.canonical_team_id,
    p.canonical_team_name,
    st.statistic_id,
    st.status,
    src.source_id,
    src.source_key,
    cs.competition_id,
    f.season_id
   FROM openfooty.v_prediction_team_statistics p
     JOIN openfooty.fixture_team_statistics st ON st.team_stat_id = p.team_stat_id
     JOIN openfooty.evidence_records er ON er.evidence_id = st.evidence_id
     JOIN openfooty.sources src ON src.source_id = er.source_id
     JOIN openfooty.fixtures f ON f.fixture_id = st.fixture_id
     JOIN openfooty.competition_seasons cs ON cs.season_id = f.season_id
     JOIN openfooty.source_model_eligibility sme ON sme.source_id = src.source_id AND sme.competition_id = cs.competition_id AND sme.season_id = f.season_id AND sme.statistic_id = st.statistic_id
  WHERE st.status = 'accepted'::text AND sme.prediction_allowed = true AND er.classification = 'verified'::text AND er.source_url IS NOT NULL AND er.content_sha256 IS NOT NULL;;
ALTER VIEW openfooty.v_prediction_qualified_team_statistics OWNER TO openfooty_owner;

CREATE OR REPLACE VIEW openfooty.v_prediction_data_readiness AS
 WITH team_map AS (
         SELECT t.team_id,
            COALESCE(m.canonical_team_id, t.team_id) AS canonical_team_id
           FROM openfooty.teams t
             LEFT JOIN openfooty.team_identity_merges m ON m.old_team_id = t.team_id AND m.approval_status = 'approved'::text
        ), fixture_base AS (
         SELECT f_1.fixture_id,
            f_1.competition_id,
            f_1.competition_key,
            f_1.competition_name,
            f_1.season_id,
            f_1.season_key,
            f_1.season_name,
            f_1.stage_id,
            f_1.round_label,
            f_1.home_team_id,
            f_1.home_team,
            f_1.away_team_id,
            f_1.away_team,
            f_1.venue_id,
            f_1.neutral_venue,
            f_1.lifecycle_status,
            f_1.local_kickoff,
            f_1.timezone_name,
            f_1.kickoff_utc,
            f_1.schedule_status,
            f_1.schedule_observed_at,
            f_1.schedule_evidence_id,
            hm.canonical_team_id AS home_canonical_id,
            am.canonical_team_id AS away_canonical_id
           FROM openfooty.v_prediction_fixtures f_1
             JOIN team_map hm ON hm.team_id = f_1.home_team_id
             JOIN team_map am ON am.team_id = f_1.away_team_id
        ), accepted_fixtures AS (
         SELECT DISTINCT v_prediction_results.fixture_id
           FROM openfooty.v_prediction_results
        ), team_metrics AS (
         SELECT st.fixture_id,
            tm.canonical_team_id,
            count(DISTINCT d.metric_key)::integer AS metric_count
           FROM openfooty.v_prediction_qualified_team_statistics st
             JOIN openfooty.statistic_definitions d ON d.statistic_id = st.statistic_id
             JOIN team_map tm ON tm.team_id = st.team_id
          WHERE st.status = 'accepted'::text
          GROUP BY st.fixture_id, tm.canonical_team_id
        ), appearances AS (
         SELECT f_1.fixture_id,
            f_1.kickoff_utc,
            f_1.home_canonical_id AS canonical_team_id,
            COALESCE(ms.metric_count, 0) AS metric_count
           FROM fixture_base f_1
             JOIN accepted_fixtures ar USING (fixture_id)
             LEFT JOIN team_metrics ms ON ms.fixture_id = f_1.fixture_id AND ms.canonical_team_id = f_1.home_canonical_id
          WHERE f_1.kickoff_utc IS NOT NULL
        UNION ALL
         SELECT f_1.fixture_id,
            f_1.kickoff_utc,
            f_1.away_canonical_id,
            COALESCE(ms.metric_count, 0) AS "coalesce"
           FROM fixture_base f_1
             JOIN accepted_fixtures ar USING (fixture_id)
             LEFT JOIN team_metrics ms ON ms.fixture_id = f_1.fixture_id AND ms.canonical_team_id = f_1.away_canonical_id
          WHERE f_1.kickoff_utc IS NOT NULL
        ), history AS (
         SELECT a.fixture_id,
            a.kickoff_utc,
            a.canonical_team_id,
            a.metric_count,
            count(*) OVER (PARTITION BY a.canonical_team_id ORDER BY a.kickoff_utc, a.fixture_id ROWS BETWEEN 9 PRECEDING AND CURRENT ROW) AS result_matches,
            count(*) FILTER (WHERE a.metric_count >= 4) OVER (PARTITION BY a.canonical_team_id ORDER BY a.kickoff_utc, a.fixture_id ROWS BETWEEN 9 PRECEDING AND CURRENT ROW) AS stat_matches,
            lead(a.kickoff_utc) OVER (PARTITION BY a.canonical_team_id ORDER BY a.kickoff_utc, a.fixture_id) AS next_kickoff
           FROM appearances a
        ), latest_history AS (
         SELECT DISTINCT ON (history.canonical_team_id, history.kickoff_utc) history.canonical_team_id,
            history.kickoff_utc,
            history.result_matches,
            history.stat_matches,
            history.next_kickoff
           FROM history
          ORDER BY history.canonical_team_id, history.kickoff_utc, history.fixture_id DESC
        ), profiles AS (
         SELECT DISTINCT tm.canonical_team_id,
            tp.season_key
           FROM openfooty.v_prediction_tactical_profiles tp
             JOIN team_map tm ON tm.team_id = tp.team_id
        ), scored AS (
         SELECT f_1.fixture_id,
            f_1.competition_id,
            f_1.competition_key,
            f_1.competition_name,
            f_1.season_id,
            f_1.season_key,
            f_1.season_name,
            f_1.stage_id,
            f_1.round_label,
            f_1.home_team_id,
            f_1.home_team,
            f_1.away_team_id,
            f_1.away_team,
            f_1.venue_id,
            f_1.neutral_venue,
            f_1.lifecycle_status,
            f_1.local_kickoff,
            f_1.timezone_name,
            f_1.kickoff_utc,
            f_1.schedule_status,
            f_1.schedule_observed_at,
            f_1.schedule_evidence_id,
            f_1.home_canonical_id,
            f_1.away_canonical_id,
            h.result_matches AS home_result_matches,
            h.stat_matches AS home_stat_matches,
            a.result_matches AS away_result_matches,
            a.stat_matches AS away_stat_matches,
            (EXISTS ( SELECT 1
                   FROM profiles p
                  WHERE p.canonical_team_id = f_1.home_canonical_id AND (split_part(p.season_key, ':'::text, 2) = split_part(f_1.season_key, ':'::text, 2) OR p.season_key IS NULL))) AS home_tactical_profile_present,
            (EXISTS ( SELECT 1
                   FROM profiles p
                  WHERE p.canonical_team_id = f_1.away_canonical_id AND (split_part(p.season_key, ':'::text, 2) = split_part(f_1.season_key, ':'::text, 2) OR p.season_key IS NULL))) AS away_tactical_profile_present
           FROM fixture_base f_1
             LEFT JOIN latest_history h ON h.canonical_team_id = f_1.home_canonical_id AND f_1.kickoff_utc > h.kickoff_utc AND (h.next_kickoff IS NULL OR f_1.kickoff_utc <= h.next_kickoff)
             LEFT JOIN latest_history a ON a.canonical_team_id = f_1.away_canonical_id AND f_1.kickoff_utc > a.kickoff_utc AND (a.next_kickoff IS NULL OR f_1.kickoff_utc <= a.next_kickoff)
        )
 SELECT fixture_id,
    competition_key,
    competition_name,
    season_key,
    home_team_id,
    home_team,
    away_team_id,
    away_team,
    lifecycle_status,
    kickoff_utc,
    schedule_status,
    kickoff_utc IS NOT NULL AS has_exact_kickoff,
    (EXISTS ( SELECT 1
           FROM accepted_fixtures ar
          WHERE ar.fixture_id = f.fixture_id)) AS has_accepted_result,
    ( SELECT count(*) AS count
           FROM openfooty.v_prediction_qualified_team_statistics st
          WHERE st.fixture_id = f.fixture_id) AS team_statistic_count,
    ( SELECT count(*) AS count
           FROM openfooty.v_prediction_player_statistics st
          WHERE st.fixture_id = f.fixture_id) AS player_statistic_count,
    home_tactical_profile_present,
    away_tactical_profile_present,
        CASE
            WHEN kickoff_utc IS NULL THEN 'missing_exact_kickoff'::text
            WHEN COALESCE(home_result_matches, 0::bigint) < 10 OR COALESCE(away_result_matches, 0::bigint) < 10 THEN 'insufficient_recent_history'::text
            WHEN COALESCE(home_stat_matches, 0::bigint) < 3 OR COALESCE(away_stat_matches, 0::bigint) < 3 THEN 'insufficient_recent_statistics'::text
            WHEN NOT home_tactical_profile_present OR NOT away_tactical_profile_present THEN 'missing_tactical_profile'::text
            ELSE 'core_inputs_present'::text
        END AS core_input_status,
    COALESCE(home_result_matches, 0::bigint) AS home_last10_result_matches,
    COALESCE(home_stat_matches, 0::bigint) AS home_last10_stat_matches,
    COALESCE(away_result_matches, 0::bigint) AS away_last10_result_matches,
    COALESCE(away_stat_matches, 0::bigint) AS away_last10_stat_matches
   FROM scored f;;

ALTER VIEW openfooty.v_prediction_data_readiness OWNER TO openfooty_owner;

CREATE OR REPLACE VIEW openfooty.v_prediction_data_readiness_evidence AS
 WITH team_map AS (
         SELECT t.team_id,
            COALESCE(m.canonical_team_id, t.team_id) AS canonical_team_id
           FROM openfooty.teams t
             LEFT JOIN openfooty.team_identity_merges m ON m.old_team_id = t.team_id AND m.approval_status = 'approved'::text
        ), fixture_base AS (
         SELECT f_1.fixture_id,
            f_1.competition_id,
            f_1.competition_key,
            f_1.competition_name,
            f_1.season_id,
            f_1.season_key,
            f_1.season_name,
            f_1.stage_id,
            f_1.round_label,
            f_1.home_team_id,
            f_1.home_team,
            f_1.away_team_id,
            f_1.away_team,
            f_1.venue_id,
            f_1.neutral_venue,
            f_1.lifecycle_status,
            f_1.local_kickoff,
            f_1.timezone_name,
            f_1.kickoff_utc,
            f_1.schedule_status,
            f_1.schedule_observed_at,
            f_1.schedule_evidence_id,
            hm.canonical_team_id AS home_canonical_id,
            am.canonical_team_id AS away_canonical_id
           FROM openfooty.v_prediction_fixtures f_1
             JOIN team_map hm ON hm.team_id = f_1.home_team_id
             JOIN team_map am ON am.team_id = f_1.away_team_id
        ), accepted_fixtures AS (
         SELECT DISTINCT v_prediction_results.fixture_id
           FROM openfooty.v_prediction_results
        ), team_metrics AS (
         SELECT st.fixture_id,
            tm.canonical_team_id,
            count(DISTINCT d.metric_key)::integer AS metric_count
           FROM openfooty.fixture_team_statistics st
             JOIN openfooty.statistic_definitions d ON d.statistic_id = st.statistic_id
             JOIN team_map tm ON tm.team_id = st.team_id
          WHERE st.status = 'accepted'::text
          GROUP BY st.fixture_id, tm.canonical_team_id
        ), appearances AS (
         SELECT f_1.fixture_id,
            f_1.kickoff_utc,
            f_1.home_canonical_id AS canonical_team_id,
            COALESCE(ms.metric_count, 0) AS metric_count
           FROM fixture_base f_1
             JOIN accepted_fixtures ar USING (fixture_id)
             LEFT JOIN team_metrics ms ON ms.fixture_id = f_1.fixture_id AND ms.canonical_team_id = f_1.home_canonical_id
          WHERE f_1.kickoff_utc IS NOT NULL
        UNION ALL
         SELECT f_1.fixture_id,
            f_1.kickoff_utc,
            f_1.away_canonical_id,
            COALESCE(ms.metric_count, 0) AS "coalesce"
           FROM fixture_base f_1
             JOIN accepted_fixtures ar USING (fixture_id)
             LEFT JOIN team_metrics ms ON ms.fixture_id = f_1.fixture_id AND ms.canonical_team_id = f_1.away_canonical_id
          WHERE f_1.kickoff_utc IS NOT NULL
        ), history AS (
         SELECT a.fixture_id,
            a.kickoff_utc,
            a.canonical_team_id,
            a.metric_count,
            count(*) OVER (PARTITION BY a.canonical_team_id ORDER BY a.kickoff_utc, a.fixture_id ROWS BETWEEN 9 PRECEDING AND CURRENT ROW) AS result_matches,
            count(*) FILTER (WHERE a.metric_count >= 4) OVER (PARTITION BY a.canonical_team_id ORDER BY a.kickoff_utc, a.fixture_id ROWS BETWEEN 9 PRECEDING AND CURRENT ROW) AS stat_matches,
            lead(a.kickoff_utc) OVER (PARTITION BY a.canonical_team_id ORDER BY a.kickoff_utc, a.fixture_id) AS next_kickoff
           FROM appearances a
        ), latest_history AS (
         SELECT DISTINCT ON (history.canonical_team_id, history.kickoff_utc) history.canonical_team_id,
            history.kickoff_utc,
            history.result_matches,
            history.stat_matches,
            history.next_kickoff
           FROM history
          ORDER BY history.canonical_team_id, history.kickoff_utc, history.fixture_id DESC
        ), profiles AS (
         SELECT DISTINCT tm.canonical_team_id,
            tp.season_key
           FROM openfooty.v_prediction_tactical_profiles tp
             JOIN team_map tm ON tm.team_id = tp.team_id
        ), scored AS (
         SELECT f_1.fixture_id,
            f_1.competition_id,
            f_1.competition_key,
            f_1.competition_name,
            f_1.season_id,
            f_1.season_key,
            f_1.season_name,
            f_1.stage_id,
            f_1.round_label,
            f_1.home_team_id,
            f_1.home_team,
            f_1.away_team_id,
            f_1.away_team,
            f_1.venue_id,
            f_1.neutral_venue,
            f_1.lifecycle_status,
            f_1.local_kickoff,
            f_1.timezone_name,
            f_1.kickoff_utc,
            f_1.schedule_status,
            f_1.schedule_observed_at,
            f_1.schedule_evidence_id,
            f_1.home_canonical_id,
            f_1.away_canonical_id,
            h.result_matches AS home_result_matches,
            h.stat_matches AS home_stat_matches,
            a.result_matches AS away_result_matches,
            a.stat_matches AS away_stat_matches,
            (EXISTS ( SELECT 1
                   FROM profiles p
                  WHERE p.canonical_team_id = f_1.home_canonical_id AND (split_part(p.season_key, ':'::text, 2) = split_part(f_1.season_key, ':'::text, 2) OR p.season_key IS NULL))) AS home_tactical_profile_present,
            (EXISTS ( SELECT 1
                   FROM profiles p
                  WHERE p.canonical_team_id = f_1.away_canonical_id AND (split_part(p.season_key, ':'::text, 2) = split_part(f_1.season_key, ':'::text, 2) OR p.season_key IS NULL))) AS away_tactical_profile_present
           FROM fixture_base f_1
             LEFT JOIN latest_history h ON h.canonical_team_id = f_1.home_canonical_id AND f_1.kickoff_utc > h.kickoff_utc AND (h.next_kickoff IS NULL OR f_1.kickoff_utc <= h.next_kickoff)
             LEFT JOIN latest_history a ON a.canonical_team_id = f_1.away_canonical_id AND f_1.kickoff_utc > a.kickoff_utc AND (a.next_kickoff IS NULL OR f_1.kickoff_utc <= a.next_kickoff)
        )
 SELECT fixture_id,
    competition_key,
    competition_name,
    season_key,
    home_team_id,
    home_team,
    away_team_id,
    away_team,
    lifecycle_status,
    kickoff_utc,
    schedule_status,
    kickoff_utc IS NOT NULL AS has_exact_kickoff,
    (EXISTS ( SELECT 1
           FROM accepted_fixtures ar
          WHERE ar.fixture_id = f.fixture_id)) AS has_accepted_result,
    ( SELECT count(*) AS count
           FROM openfooty.v_prediction_team_statistics st
          WHERE st.fixture_id = f.fixture_id) AS team_statistic_count,
    ( SELECT count(*) AS count
           FROM openfooty.v_prediction_player_statistics st
          WHERE st.fixture_id = f.fixture_id) AS player_statistic_count,
    home_tactical_profile_present,
    away_tactical_profile_present,
        CASE
            WHEN kickoff_utc IS NULL THEN 'missing_exact_kickoff'::text
            WHEN COALESCE(home_result_matches, 0::bigint) < 10 OR COALESCE(away_result_matches, 0::bigint) < 10 THEN 'insufficient_recent_history'::text
            WHEN COALESCE(home_stat_matches, 0::bigint) < 3 OR COALESCE(away_stat_matches, 0::bigint) < 3 THEN 'insufficient_recent_statistics'::text
            WHEN NOT home_tactical_profile_present OR NOT away_tactical_profile_present THEN 'missing_tactical_profile'::text
            ELSE 'core_inputs_present'::text
        END AS core_input_status,
    COALESCE(home_result_matches, 0::bigint) AS home_last10_result_matches,
    COALESCE(home_stat_matches, 0::bigint) AS home_last10_stat_matches,
    COALESCE(away_result_matches, 0::bigint) AS away_last10_result_matches,
    COALESCE(away_stat_matches, 0::bigint) AS away_last10_stat_matches
   FROM scored f;;

ALTER VIEW openfooty.v_prediction_data_readiness_evidence OWNER TO openfooty_owner;

COMMENT ON VIEW openfooty.v_prediction_qualified_team_statistics IS 'Accepted, evidence-backed team statistics eligible for prediction only when an exact source, competition, season and metric approval exists. Absence of a matching source_model_eligibility row means the statistic is excluded. Training permission is separate.';

COMMENT ON VIEW openfooty.v_prediction_data_readiness IS 'Prediction readiness calculated only from explicitly source/competition/season/metric-qualified team statistics; fail-closed when no eligibility rows exist.';

COMMENT ON VIEW openfooty.v_prediction_data_readiness_evidence IS 'Evidence-availability diagnostic preserving the previous accepted-statistics readiness calculation; not an approval of sources for training or prediction.';

INSERT INTO openfooty.schema_migrations(version,description) VALUES ('021','Phase 1 identity evidence, canonical prediction IDs and review manifests') ON CONFLICT(version) DO NOTHING;

INSERT INTO openfooty.schema_migrations(version,description) VALUES ('022','Phase 1 identity review prioritization with provider alias crosswalk metadata') ON CONFLICT(version) DO NOTHING;

INSERT INTO openfooty.schema_migrations(version,description) VALUES ('023','Fail closed on pending team identity mappings and distinguish date-only schedule placeholders') ON CONFLICT(version) DO NOTHING;

INSERT INTO openfooty.schema_migrations(version,description) VALUES ('024','Require approved identity merges across prediction and reconciliation views') ON CONFLICT(version) DO NOTHING;

INSERT INTO openfooty.schema_migrations(version,description) VALUES ('025','Include fixtures with no current schedule observation in Phase 1 schedule gap review') ON CONFLICT(version) DO NOTHING;

INSERT INTO openfooty.schema_migrations(version,description) VALUES ('026','Align statistics readiness with four available core match metrics; keep xG optional') ON CONFLICT(version) DO NOTHING;

INSERT INTO openfooty.schema_migrations(version,description) VALUES ('027','Allow current-season tactical profiles across competitions for cross-competition fixtures') ON CONFLICT(version) DO NOTHING;

INSERT INTO openfooty.schema_migrations(version,description) VALUES ('028','Expose season scope for team-season tactical assessments in prediction view') ON CONFLICT(version) DO NOTHING;

INSERT INTO openfooty.schema_migrations(version,description) VALUES ('029','Expose season labels for cross-competition team tactical assessments and exclude test assessment') ON CONFLICT(version) DO NOTHING;

INSERT INTO openfooty.schema_migrations(version,description) VALUES ('030','Fail-closed source-scoped prediction eligibility for team statistics') ON CONFLICT(version) DO NOTHING;
COMMIT;
