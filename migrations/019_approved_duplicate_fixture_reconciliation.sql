-- Migration 019: auditable reconciliation of explicitly approved duplicate league fixtures.
-- This migration installs the reconciliation mechanism only. The approved one-time
-- execution is recorded separately in diagnostics/phase1_duplicate_fixture_reconciliation_2026-12-21.sql.

BEGIN;

CREATE TABLE IF NOT EXISTS openfooty.fixture_reconciliation_audit (
    duplicate_fixture_id uuid PRIMARY KEY,
    survivor_fixture_id uuid NOT NULL,
    season_id uuid NOT NULL,
    match_label text NOT NULL,
    kickoff_utc timestamptz NOT NULL,
    duplicate_fixture_snapshot jsonb NOT NULL,
    result_snapshots jsonb NOT NULL,
    schedule_snapshots jsonb NOT NULL,
    external_id_snapshots jsonb NOT NULL,
    canonical_key_snapshots jsonb NOT NULL,
    actor text NOT NULL,
    reason text NOT NULL,
    reconciled_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT fixture_reconciliation_not_self CHECK (duplicate_fixture_id <> survivor_fixture_id)
);

CREATE INDEX IF NOT EXISTS fixture_reconciliation_survivor_idx
    ON openfooty.fixture_reconciliation_audit(survivor_fixture_id);

CREATE OR REPLACE FUNCTION openfooty.reconcile_duplicate_fixture(
    p_survivor_fixture_id uuid,
    p_duplicate_fixture_id uuid,
    p_match_label text,
    p_actor text,
    p_reason text
) RETURNS void
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = openfooty, pg_temp
AS $function$
DECLARE
    v_survivor openfooty.fixtures%ROWTYPE;
    v_duplicate openfooty.fixtures%ROWTYPE;
    v_survivor_result openfooty.fixture_results%ROWTYPE;
    v_duplicate_result openfooty.fixture_results%ROWTYPE;
    v_survivor_kickoff timestamptz;
    v_duplicate_kickoff timestamptz;
    v_count integer;
    v_fixture_snapshot jsonb;
    v_result_snapshot jsonb;
    v_schedule_snapshot jsonb;
    v_external_snapshot jsonb;
    v_key_snapshot jsonb;
BEGIN
    IF p_survivor_fixture_id = p_duplicate_fixture_id THEN
        RAISE EXCEPTION 'Survivor and duplicate fixture IDs must differ';
    END IF;

    -- Lock in deterministic order so concurrent reconciliations cannot race.
    PERFORM f.fixture_id
      FROM openfooty.fixtures f
     WHERE f.fixture_id IN (p_survivor_fixture_id, p_duplicate_fixture_id)
     ORDER BY f.fixture_id
     FOR UPDATE;

    SELECT * INTO v_survivor FROM openfooty.fixtures WHERE fixture_id=p_survivor_fixture_id;
    SELECT * INTO v_duplicate FROM openfooty.fixtures WHERE fixture_id=p_duplicate_fixture_id;

    IF v_survivor.fixture_id IS NULL OR v_duplicate.fixture_id IS NULL THEN
        RAISE EXCEPTION 'Both fixture records must exist before reconciliation';
    END IF;

    IF EXISTS (SELECT 1 FROM openfooty.fixture_reconciliation_audit
                WHERE duplicate_fixture_id=p_duplicate_fixture_id) THEN
        RAISE EXCEPTION 'Duplicate fixture % has already been reconciled',p_duplicate_fixture_id;
    END IF;

    IF v_survivor.season_id IS DISTINCT FROM v_duplicate.season_id
       OR v_survivor.home_team_id IS DISTINCT FROM v_duplicate.home_team_id
       OR v_survivor.away_team_id IS DISTINCT FROM v_duplicate.away_team_id
       OR v_survivor.stage_id IS DISTINCT FROM v_duplicate.stage_id
       OR v_survivor.venue_id IS DISTINCT FROM v_duplicate.venue_id
       OR v_survivor.neutral_venue IS DISTINCT FROM v_duplicate.neutral_venue
       OR v_survivor.lifecycle_status IS DISTINCT FROM v_duplicate.lifecycle_status THEN
        RAISE EXCEPTION 'Fixture identity or lifecycle preconditions no longer match for %',p_duplicate_fixture_id;
    END IF;

    SELECT count(*), max(kickoff_utc) FILTER (WHERE is_current)
      INTO v_count, v_survivor_kickoff
      FROM openfooty.fixture_schedule_observations
     WHERE fixture_id=p_survivor_fixture_id;
    IF v_count <> 1 OR (SELECT count(*) FROM openfooty.fixture_schedule_observations
                         WHERE fixture_id=p_survivor_fixture_id AND is_current) <> 1 THEN
        RAISE EXCEPTION 'Survivor must have exactly one current schedule observation';
    END IF;

    SELECT count(*), max(kickoff_utc) FILTER (WHERE is_current)
      INTO v_count, v_duplicate_kickoff
      FROM openfooty.fixture_schedule_observations
     WHERE fixture_id=p_duplicate_fixture_id;
    IF v_count <> 1 OR (SELECT count(*) FROM openfooty.fixture_schedule_observations
                         WHERE fixture_id=p_duplicate_fixture_id AND is_current) <> 1
       OR v_survivor_kickoff IS DISTINCT FROM v_duplicate_kickoff THEN
        RAISE EXCEPTION 'Duplicate must have one matching current schedule observation';
    END IF;

    SELECT count(*) INTO v_count FROM openfooty.fixture_results WHERE fixture_id=p_survivor_fixture_id;
    IF v_count <> 1 THEN RAISE EXCEPTION 'Survivor must have exactly one result row'; END IF;
    SELECT * INTO v_survivor_result FROM openfooty.fixture_results WHERE fixture_id=p_survivor_fixture_id;
    IF v_survivor_result.status <> 'accepted' THEN RAISE EXCEPTION 'Survivor result must be accepted'; END IF;

    SELECT count(*) INTO v_count FROM openfooty.fixture_results WHERE fixture_id=p_duplicate_fixture_id;
    IF v_count <> 1 THEN RAISE EXCEPTION 'Duplicate must have exactly one result row'; END IF;
    SELECT * INTO v_duplicate_result FROM openfooty.fixture_results WHERE fixture_id=p_duplicate_fixture_id;
    IF v_duplicate_result.status <> 'accepted'
       OR v_survivor_result.home_score IS DISTINCT FROM v_duplicate_result.home_score
       OR v_survivor_result.away_score IS DISTINCT FROM v_duplicate_result.away_score
       OR v_survivor_result.result_basis IS DISTINCT FROM v_duplicate_result.result_basis THEN
        RAISE EXCEPTION 'Accepted result payloads do not match for duplicate fixture %',p_duplicate_fixture_id;
    END IF;

    IF EXISTS (SELECT 1 FROM openfooty.fixture_team_statistics
                WHERE fixture_id IN (p_survivor_fixture_id,p_duplicate_fixture_id))
       OR EXISTS (SELECT 1 FROM openfooty.fixture_player_statistics
                   WHERE fixture_id IN (p_survivor_fixture_id,p_duplicate_fixture_id))
       OR EXISTS (SELECT 1 FROM openfooty.tactical_assessments
                   WHERE fixture_id IN (p_survivor_fixture_id,p_duplicate_fixture_id)) THEN
        RAISE EXCEPTION 'Statistics or tactical dependencies require a separate reconciliation plan';
    END IF;

    IF EXISTS (
        SELECT 1
          FROM openfooty.fixture_external_ids s
          JOIN openfooty.fixture_external_ids d USING (source_id,source_native_id)
         WHERE s.fixture_id=p_survivor_fixture_id
           AND d.fixture_id=p_duplicate_fixture_id
    ) THEN
        RAISE EXCEPTION 'External ID collision prevents safe reconciliation';
    END IF;

    -- Capture a complete pre-change snapshot. Evidence records themselves are never deleted.
    SELECT to_jsonb(f) INTO v_fixture_snapshot
      FROM openfooty.fixtures f WHERE f.fixture_id=p_duplicate_fixture_id;
    SELECT COALESCE(jsonb_agg(to_jsonb(r) ORDER BY r.recorded_at,r.result_id),'[]'::jsonb)
      INTO v_result_snapshot FROM openfooty.fixture_results r WHERE r.fixture_id=p_duplicate_fixture_id;
    SELECT COALESCE(jsonb_agg(to_jsonb(s) ORDER BY s.observed_at,s.schedule_observation_id),'[]'::jsonb)
      INTO v_schedule_snapshot FROM openfooty.fixture_schedule_observations s WHERE s.fixture_id=p_duplicate_fixture_id;
    SELECT COALESCE(jsonb_agg(to_jsonb(x) ORDER BY x.fixture_external_id),'[]'::jsonb)
      INTO v_external_snapshot FROM openfooty.fixture_external_ids x WHERE x.fixture_id=p_duplicate_fixture_id;
    SELECT COALESCE(jsonb_agg(to_jsonb(k) ORDER BY k.entity_key),'[]'::jsonb)
      INTO v_key_snapshot FROM openfooty.canonical_entity_keys k
     WHERE k.entity_type='fixture' AND k.entity_id=p_duplicate_fixture_id;

    INSERT INTO openfooty.fixture_reconciliation_audit (
        duplicate_fixture_id,survivor_fixture_id,season_id,match_label,kickoff_utc,
        duplicate_fixture_snapshot,result_snapshots,schedule_snapshots,
        external_id_snapshots,canonical_key_snapshots,actor,reason
    ) VALUES (
        p_duplicate_fixture_id,p_survivor_fixture_id,v_duplicate.season_id,p_match_label,
        v_duplicate_kickoff,v_fixture_snapshot,v_result_snapshot,v_schedule_snapshot,
        v_external_snapshot,v_key_snapshot,p_actor,p_reason
    );

    -- Keep the survivor's current schedule. Preserve the duplicate's schedule as history.
    UPDATE openfooty.fixture_schedule_observations
       SET is_current=false
     WHERE fixture_id=p_duplicate_fixture_id AND is_current;
    UPDATE openfooty.fixture_schedule_observations
       SET fixture_id=p_survivor_fixture_id
     WHERE fixture_id=p_duplicate_fixture_id;

    -- Preserve the duplicate result and its evidence, but do not leave two accepted results.
    UPDATE openfooty.fixture_results
       SET fixture_id=p_survivor_fixture_id,
           status='superseded',
           superseded_at=COALESCE(superseded_at,now())
     WHERE fixture_id=p_duplicate_fixture_id;

    UPDATE openfooty.fixture_external_ids
       SET fixture_id=p_survivor_fixture_id
     WHERE fixture_id=p_duplicate_fixture_id;

    UPDATE openfooty.canonical_entity_keys
       SET entity_id=p_survivor_fixture_id
     WHERE entity_type='fixture' AND entity_id=p_duplicate_fixture_id;

    INSERT INTO openfooty.canonical_change_log
        (perimeter,entity_key,action,actor,reason)
    VALUES
        ('fixture',jsonb_build_object(
            'survivor_fixture_id',p_survivor_fixture_id,
            'duplicate_fixture_id',p_duplicate_fixture_id,
            'match_label',p_match_label,
            'kickoff_utc',v_duplicate_kickoff
        ),'supersede',p_actor,p_reason);

    -- All foreign-key children have been reconciled; the precondition above rejects
    -- unhandled stats/tactics, and PostgreSQL RESTRICT FKs protect any overlooked child.
    DELETE FROM openfooty.fixtures WHERE fixture_id=p_duplicate_fixture_id;
END;
$function$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES ('019','Auditable approved duplicate fixture reconciliation')
ON CONFLICT (version) DO NOTHING;

COMMIT;
