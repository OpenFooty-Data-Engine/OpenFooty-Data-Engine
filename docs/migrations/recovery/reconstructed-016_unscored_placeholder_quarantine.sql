-- RECONSTRUCTED CANDIDATE; NOT THE ORIGINAL MIGRATION SOURCE.
-- Reconstructed from the migration-012/020 Neon recovery snapshots and the
-- retained schema/function definitions. Validate on a clean replay branch.
CREATE OR REPLACE FUNCTION openfooty.quarantine_unscored_placeholder(p_result_id uuid, p_resolution_evidence_id uuid, p_reason text)
 RETURNS void
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog', 'openfooty'
AS $function$
DECLARE
    v_fixture_id UUID;
    v_home_score SMALLINT;
    v_away_score SMALLINT;
    v_status TEXT;
    v_source_url TEXT;
    v_claim JSONB;
BEGIN
    IF NULLIF(btrim(p_reason),'') IS NULL THEN
        RAISE EXCEPTION 'A non-empty quarantine reason is required';
    END IF;

    SELECT r.fixture_id,r.home_score,r.away_score,r.status,e.source_url
      INTO v_fixture_id,v_home_score,v_away_score,v_status,v_source_url
      FROM openfooty.fixture_results r
      JOIN openfooty.evidence_records e ON e.evidence_id=r.evidence_id
     WHERE r.result_id=p_result_id
     FOR UPDATE OF r;

    IF NOT FOUND OR v_status<>'accepted' THEN
        RAISE EXCEPTION 'Target result % is missing or not accepted',p_result_id;
    END IF;
    IF v_home_score<>0 OR v_away_score<>0 OR v_source_url NOT LIKE '%/2025-26/it.2.json' THEN
        RAISE EXCEPTION 'Target is not a zero-score placeholder from the audited Serie B source';
    END IF;

    SELECT structured_claim INTO v_claim
      FROM openfooty.evidence_records
     WHERE evidence_id=p_resolution_evidence_id AND classification='verified';

    IF NOT FOUND OR NOT COALESCE(v_claim->'fixture_ids' ? v_fixture_id::text,false) THEN
        RAISE EXCEPTION 'Verified placeholder audit evidence does not identify fixture %',v_fixture_id;
    END IF;

    UPDATE openfooty.fixture_results
       SET status='provisional',superseded_at=NULL
     WHERE result_id=p_result_id AND status='accepted';

    INSERT INTO openfooty.canonical_change_log(perimeter,entity_key,action,actor,reason)
    VALUES('fixture_result',
      jsonb_build_object('fixture_id',v_fixture_id,'result_id',p_result_id,
        'quarantined_score',jsonb_build_array(0,0),'resolution_evidence_id',p_resolution_evidence_id),
      'manual_review','phase1-placeholder-quarantine',p_reason);
END;
$function$;
ALTER FUNCTION openfooty.quarantine_unscored_placeholder(uuid,uuid,text) OWNER TO openfooty_owner;
REVOKE ALL ON FUNCTION openfooty.quarantine_unscored_placeholder(uuid,uuid,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION openfooty.quarantine_unscored_placeholder(uuid,uuid,text) TO openfooty_ingest;
INSERT INTO openfooty.schema_migrations(version,description)
VALUES ('016','Add evidence-backed quarantine for unscored Serie B placeholder results')
ON CONFLICT(version) DO NOTHING;
