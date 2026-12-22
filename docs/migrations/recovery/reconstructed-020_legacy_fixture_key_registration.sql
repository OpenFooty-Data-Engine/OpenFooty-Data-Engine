-- RECONSTRUCTED CANDIDATE; NOT THE ORIGINAL MIGRATION SOURCE.
-- Reconstructed from the migration-012/020 Neon recovery snapshots and the
-- retained schema/function definitions. Validate on a clean replay branch.
CREATE EXTENSION IF NOT EXISTS pgcrypto WITH SCHEMA public;

CREATE OR REPLACE FUNCTION openfooty.register_existing_fixture_key(p_fixture_id uuid, p_actor text, p_reason text)
 RETURNS text
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog', 'openfooty'
AS $function$
DECLARE
    v_fixture openfooty.fixtures%ROWTYPE;
    v_existing_key TEXT;
    v_key TEXT;
    v_snapshot JSONB;
    v_hash TEXT;
    v_registered_id UUID;
BEGIN
    IF NULLIF(btrim(p_actor),'') IS NULL OR NULLIF(btrim(p_reason),'') IS NULL THEN
        RAISE EXCEPTION 'Actor and reason are required for legacy fixture key registration';
    END IF;

    SELECT * INTO v_fixture
      FROM openfooty.fixtures
     WHERE fixture_id=p_fixture_id
     FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Fixture % does not exist',p_fixture_id;
    END IF;

    SELECT entity_key INTO v_existing_key
      FROM openfooty.canonical_entity_keys
     WHERE entity_type='fixture' AND entity_id=p_fixture_id
     ORDER BY created_at,entity_key
     LIMIT 1;

    IF v_existing_key IS NOT NULL THEN
        RETURN v_existing_key;
    END IF;

    v_key := 'legacy-fixture:' || p_fixture_id::text;
    v_snapshot := jsonb_build_object(
        'fixture_id',v_fixture.fixture_id,
        'season_id',v_fixture.season_id,
        'stage_id',v_fixture.stage_id,
        'home_team_id',v_fixture.home_team_id,
        'away_team_id',v_fixture.away_team_id,
        'venue_id',v_fixture.venue_id,
        'neutral_venue',v_fixture.neutral_venue,
        'round_label',v_fixture.round_label,
        'lifecycle_status',v_fixture.lifecycle_status
    );
    v_hash := encode(public.digest(convert_to(v_snapshot::text,'UTF8'),'sha256'),'hex');

    INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
    VALUES('fixture',v_key,p_fixture_id,v_hash)
    ON CONFLICT(entity_type,entity_key) DO NOTHING;

    SELECT entity_id INTO v_registered_id
      FROM openfooty.canonical_entity_keys
     WHERE entity_type='fixture' AND entity_key=v_key;

    IF v_registered_id IS DISTINCT FROM p_fixture_id THEN
        RAISE EXCEPTION 'Legacy fixture key % is already bound to a different fixture',v_key;
    END IF;

    INSERT INTO openfooty.canonical_change_log(perimeter,entity_key,action,new_sha256,actor,reason)
    VALUES('fixture',v_snapshot,'insert',v_hash,p_actor,p_reason);

    RETURN v_key;
END;
$function$;
ALTER FUNCTION openfooty.register_existing_fixture_key(uuid,text,text) OWNER TO openfooty_owner;
REVOKE ALL ON FUNCTION openfooty.register_existing_fixture_key(uuid,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION openfooty.register_existing_fixture_key(uuid,text,text) TO openfooty_ingest;
INSERT INTO openfooty.schema_migrations(version,description)
VALUES ('020','Add auditable registration for pre-existing fixtures without canonical keys')
ON CONFLICT(version) DO NOTHING;
