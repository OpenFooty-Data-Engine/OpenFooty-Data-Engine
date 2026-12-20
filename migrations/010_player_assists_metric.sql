-- OpenFooty migration 010: player assist metric.
-- An assist is recorded only when the cited match report explicitly identifies
-- the final pass/cross or set-piece delivery leading to a goal.
BEGIN;

INSERT INTO openfooty.statistic_definitions
    (metric_key,version,display_name,scope,value_type,unit,semantics,provider_defined,active)
VALUES
    ('assists',1,'Assists','player','integer','count',
     'Direct goal assist credited to player in fixture',false,true)
ON CONFLICT (metric_key,version) DO NOTHING;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
          FROM openfooty.statistic_definitions
         WHERE metric_key='assists'
           AND version=1
           AND display_name='Assists'
           AND scope='player'
           AND value_type='integer'
           AND unit='count'
           AND semantics='Direct goal assist credited to player in fixture'
    ) THEN
        RAISE EXCEPTION 'Player assists statistic definition mismatch in migration 010';
    END IF;
END;
$$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES ('010','Player assists metric')
ON CONFLICT (version) DO NOTHING;

COMMIT;
