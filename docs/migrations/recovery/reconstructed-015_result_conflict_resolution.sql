-- RECONSTRUCTED CANDIDATE; NOT THE ORIGINAL MIGRATION SOURCE.
-- Reconstructed from the migration-012/020 Neon recovery snapshots and the
-- retained schema/function definitions. Validate on a clean replay branch.
CREATE OR REPLACE FUNCTION openfooty.resolve_fixture_result_conflict(p_correct_result_id uuid, p_resolution_evidence_id uuid, p_reason text)
 RETURNS integer
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog', 'openfooty'
AS $function$
DECLARE
    v_fixture_id UUID;
    v_home_score SMALLINT;
    v_away_score SMALLINT;
    v_basis TEXT;
    v_old_status TEXT;
    v_claim JSONB;
    v_claim_home INTEGER;
    v_claim_away INTEGER;
    v_superseded INTEGER := 0;
    v_other RECORD;
BEGIN
    IF NULLIF(btrim(p_reason),'') IS NULL THEN
        RAISE EXCEPTION 'A non-empty correction reason is required';
    END IF;

    SELECT fixture_id,home_score,away_score,result_basis,status
      INTO v_fixture_id,v_home_score,v_away_score,v_basis,v_old_status
      FROM openfooty.fixture_results
     WHERE result_id=p_correct_result_id
     FOR UPDATE;

    IF NOT FOUND OR v_old_status NOT IN ('accepted','superseded','provisional') THEN
        RAISE EXCEPTION 'Correct result row % is missing or has unsupported status',p_correct_result_id;
    END IF;

    SELECT structured_claim INTO v_claim
      FROM openfooty.evidence_records
     WHERE evidence_id=p_resolution_evidence_id
       AND classification='verified';

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Resolution evidence must exist and be classified verified';
    END IF;

    IF v_claim->>'fixture_id' IS DISTINCT FROM v_fixture_id::text THEN
        RAISE EXCEPTION 'Resolution evidence does not identify target fixture %',v_fixture_id;
    END IF;

    v_claim_home := COALESCE(NULLIF(v_claim->>'home_score','')::integer,
                             NULLIF(v_claim->>'regulation_home_score','')::integer);
    v_claim_away := COALESCE(NULLIF(v_claim->>'away_score','')::integer,
                             NULLIF(v_claim->>'regulation_away_score','')::integer);

    IF v_claim_home IS DISTINCT FROM v_home_score::integer
       OR v_claim_away IS DISTINCT FROM v_away_score::integer THEN
        RAISE EXCEPTION 'Verified evidence score does not match selected replacement result';
    END IF;

    FOR v_other IN
        SELECT result_id,home_score,away_score,result_basis
          FROM openfooty.fixture_results
         WHERE fixture_id=v_fixture_id
           AND result_id<>p_correct_result_id
           AND status='accepted'
         FOR UPDATE
    LOOP
        UPDATE openfooty.fixture_results
           SET status='superseded',superseded_at=now()
         WHERE result_id=v_other.result_id;

        INSERT INTO openfooty.canonical_change_log(perimeter,entity_key,action,actor,reason)
        VALUES('fixture_result',
          jsonb_build_object('fixture_id',v_fixture_id,'result_id',v_other.result_id,
            'superseded_score',jsonb_build_array(v_other.home_score,v_other.away_score),
            'result_basis',v_other.result_basis,'replacement_result_id',p_correct_result_id,
            'resolution_evidence_id',p_resolution_evidence_id),
          'supersede','phase1-controlled-result-repair',p_reason);
        v_superseded := v_superseded + 1;
    END LOOP;

    UPDATE openfooty.fixture_results
       SET evidence_id=p_resolution_evidence_id,status='accepted',superseded_at=NULL
     WHERE result_id=p_correct_result_id;

    INSERT INTO openfooty.canonical_change_log(perimeter,entity_key,action,actor,reason)
    VALUES('fixture_result',
      jsonb_build_object('fixture_id',v_fixture_id,'result_id',p_correct_result_id,
        'accepted_score',jsonb_build_array(v_home_score,v_away_score),
        'result_basis',v_basis,'resolution_evidence_id',p_resolution_evidence_id),
      'resolve_conflict','phase1-controlled-result-repair',p_reason);

    RETURN v_superseded;
END;
$function$;
ALTER FUNCTION openfooty.resolve_fixture_result_conflict(uuid,uuid,text) OWNER TO openfooty_owner;
REVOKE ALL ON FUNCTION openfooty.resolve_fixture_result_conflict(uuid,uuid,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION openfooty.resolve_fixture_result_conflict(uuid,uuid,text) TO openfooty_ingest;
INSERT INTO openfooty.schema_migrations(version,description)
VALUES ('015','Add controlled evidence-backed fixture result conflict resolution')
ON CONFLICT(version) DO NOTHING;
