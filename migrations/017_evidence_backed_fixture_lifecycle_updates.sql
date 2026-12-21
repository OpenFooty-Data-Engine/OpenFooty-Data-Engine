-- Migration 017: evidence-backed fixture lifecycle correction.
BEGIN;
CREATE OR REPLACE FUNCTION openfooty.set_fixture_lifecycle_from_evidence(
    p_fixture_id UUID,
    p_lifecycle_status TEXT,
    p_evidence_id UUID,
    p_reason TEXT
)
RETURNS VOID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
DECLARE v_claim JSONB; v_previous_status TEXT;
BEGIN
    IF p_lifecycle_status NOT IN ('scheduled','postponed','cancelled','abandoned','live','completed','unknown') THEN
        RAISE EXCEPTION 'Unsupported fixture lifecycle status %',p_lifecycle_status;
    END IF;
    IF NULLIF(btrim(p_reason),'') IS NULL THEN RAISE EXCEPTION 'A non-empty lifecycle correction reason is required'; END IF;

    SELECT structured_claim INTO v_claim FROM openfooty.evidence_records
     WHERE evidence_id=p_evidence_id AND classification='verified';
    IF NOT FOUND OR v_claim->>'fixture_id' IS DISTINCT FROM p_fixture_id::text THEN
        RAISE EXCEPTION 'Verified lifecycle evidence does not identify fixture %',p_fixture_id;
    END IF;

    SELECT lifecycle_status INTO v_previous_status FROM openfooty.fixtures
     WHERE fixture_id=p_fixture_id FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'Fixture % not found',p_fixture_id; END IF;

    IF p_lifecycle_status='completed' AND NOT EXISTS(
        SELECT 1 FROM openfooty.fixture_results r
         WHERE r.fixture_id=p_fixture_id AND r.status='accepted'
    ) THEN
        RAISE EXCEPTION 'Cannot mark fixture completed without an accepted result';
    END IF;

    UPDATE openfooty.fixtures SET lifecycle_status=p_lifecycle_status
     WHERE fixture_id=p_fixture_id;

    INSERT INTO openfooty.canonical_change_log(perimeter,entity_key,action,actor,reason)
    VALUES('fixture',jsonb_build_object('fixture_id',p_fixture_id,
        'previous_lifecycle_status',v_previous_status,'new_lifecycle_status',p_lifecycle_status,
        'resolution_evidence_id',p_evidence_id),
        'update','phase1-controlled-lifecycle-repair',p_reason);
END;
$function$;
REVOKE ALL ON FUNCTION openfooty.set_fixture_lifecycle_from_evidence(UUID,TEXT,UUID,TEXT) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION openfooty.set_fixture_lifecycle_from_evidence(UUID,TEXT,UUID,TEXT) TO openfooty_ingest;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES ('017','Add controlled evidence-backed fixture lifecycle updates')
ON CONFLICT (version) DO NOTHING;
COMMIT;
