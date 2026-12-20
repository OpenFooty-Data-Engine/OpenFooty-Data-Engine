-- OpenFooty migration 009: core player appearance metrics.
-- These metrics are sourced from match lineups and substitution events.
-- Minutes are nominal whole minutes; stoppage time is deliberately excluded.
BEGIN;

INSERT INTO openfooty.statistic_definitions
    (metric_key,version,display_name,scope,value_type,unit,semantics,provider_defined,active)
VALUES
    ('appearances',1,'Appearances','player','integer','count',
     'Player appeared in fixture',false,true),
    ('starts',1,'Starts','player','integer','count',
     'Player named in starting XI',false,true),
    ('minutes_played',1,'Minutes played','player','integer','minutes',
     'Nominal minutes from documented lineup and substitution events; no stoppage time added',false,true)
ON CONFLICT (metric_key,version) DO NOTHING;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
          FROM (VALUES
            ('appearances','Appearances','count','Player appeared in fixture'),
            ('starts','Starts','count','Player named in starting XI'),
            ('minutes_played','Minutes played','minutes',
             'Nominal minutes from documented lineup and substitution events; no stoppage time added')
          ) AS expected(metric_key,display_name,unit,semantics)
          LEFT JOIN openfooty.statistic_definitions actual
            ON actual.metric_key=expected.metric_key
           AND actual.version=1
           AND actual.scope='player'
         WHERE actual.statistic_id IS NULL
            OR actual.display_name<>expected.display_name
            OR actual.unit<>expected.unit
            OR actual.value_type<>'integer'
            OR actual.semantics<>expected.semantics
    ) THEN
        RAISE EXCEPTION 'Player statistic definition mismatch in migration 009';
    END IF;
END;
$$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES ('009','Core player appearance, starts and nominal minutes metrics')
ON CONFLICT (version) DO NOTHING;

COMMIT;
