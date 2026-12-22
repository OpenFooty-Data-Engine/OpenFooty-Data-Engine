-- OpenFooty migration 032: allow team-statistic promotion through approved
-- canonical team identity merges. Fixtures can retain legacy team IDs while
-- research packets correctly reference the canonical team key.
BEGIN;

DO $migration$
DECLARE
    v_definition TEXT;
    v_old TEXT := $old$ELSIF NOT EXISTS (SELECT 1 FROM openfooty.fixtures f WHERE f.fixture_id=v_fixture_id
                                      AND v_home_id IN (f.home_team_id,f.away_team_id)) THEN$old$;
    v_new TEXT := $new$ELSIF NOT EXISTS (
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
                    ) THEN$new$;
BEGIN
    SELECT pg_get_functiondef('openfooty.promote_ingestion_batch(uuid)'::regprocedure)
      INTO v_definition;

    IF position(v_old IN v_definition) = 0 THEN
        RAISE EXCEPTION 'Migration 032 could not find the expected team-statistic participant check';
    END IF;

    v_definition := replace(v_definition, v_old, v_new);
    EXECUTE v_definition;
END
$migration$;

INSERT INTO openfooty.schema_migrations(version, description)
VALUES ('032', 'Allow team-statistic promotion through approved team identity merges')
ON CONFLICT (version) DO NOTHING;

COMMIT;
