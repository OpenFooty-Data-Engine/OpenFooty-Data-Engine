-- RECONSTRUCTED CANDIDATE; NOT THE ORIGINAL MIGRATION SOURCE.
-- Reconstructed from the migration-012/020 Neon recovery snapshots and the
-- retained schema/function definitions. Validate on a clean replay branch.
CREATE OR REPLACE FUNCTION openfooty.supersede_fixture_result(p_result_id uuid, p_resolution_evidence_id uuid, p_reason text)
 RETURNS void
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog', 'openfooty'
AS $function$
DECLARE
    v_fixture_id UUID;
    v_home_score SMALLINT;
    v_away_score SMALLINT;
    v_basis TEXT;
    v_status TEXT;
    v_classification TEXT;
BEGIN
    IF NULLIF(btrim(p_reason), '') IS NULL THEN
        RAISE EXCEPTION 'A non-empty correction reason is required';
    END IF;

    SELECT fixture_id, home_score, away_score, result_basis, status
      INTO v_fixture_id, v_home_score, v_away_score, v_basis, v_status
      FROM openfooty.fixture_results
     WHERE result_id = p_result_id
     FOR UPDATE;

    IF NOT FOUND OR v_status <> 'accepted' THEN
        RAISE EXCEPTION 'Target result % is missing or not accepted', p_result_id;
    END IF;

    SELECT classification INTO v_classification
      FROM openfooty.evidence_records
     WHERE evidence_id = p_resolution_evidence_id;

    IF NOT FOUND OR v_classification <> 'verified' THEN
        RAISE EXCEPTION 'Resolution evidence must exist and be classified verified';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM openfooty.fixture_results r
         WHERE r.fixture_id = v_fixture_id
           AND r.result_id <> p_result_id
           AND r.status = 'accepted'
    ) THEN
        RAISE EXCEPTION 'A replacement accepted result must exist before supersession';
    END IF;

    UPDATE openfooty.fixture_results
       SET status = 'superseded',
           superseded_at = now()
     WHERE result_id = p_result_id
       AND status = 'accepted';

    INSERT INTO openfooty.canonical_change_log
        (perimeter, entity_key, action, actor, reason)
    VALUES
        ('fixture_result',
         jsonb_build_object(
             'fixture_id', v_fixture_id,
             'result_id', p_result_id,
             'superseded_score', jsonb_build_array(v_home_score, v_away_score),
             'result_basis', v_basis,
             'resolution_evidence_id', p_resolution_evidence_id
         ),
         'supersede',
         'phase1-controlled-result-repair',
         p_reason);
END;
$function$;
ALTER FUNCTION openfooty.supersede_fixture_result(uuid,uuid,text) OWNER TO openfooty_owner;
REVOKE ALL ON FUNCTION openfooty.supersede_fixture_result(uuid,uuid,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION openfooty.supersede_fixture_result(uuid,uuid,text) TO openfooty_ingest;
INSERT INTO openfooty.schema_migrations(version,description)
VALUES ('014','Add evidence-backed controlled supersession for incorrect accepted fixture results')
ON CONFLICT(version) DO NOTHING;
