-- 047: give every existing fixture a stable canonical key so the Worker can attach results.
BEGIN;

INSERT INTO openfooty.canonical_entity_keys(entity_type,entity_key,entity_id,payload_sha256)
SELECT 'fixture',
       'fixture-id:' || f.fixture_id::text,
       f.fixture_id,
       encode(digest(convert_to('fixture-id:' || f.fixture_id::text,'UTF8'),'sha256'),'hex')
  FROM openfooty.fixtures f
 WHERE NOT EXISTS (
   SELECT 1 FROM openfooty.canonical_entity_keys k
    WHERE k.entity_type='fixture' AND k.entity_id=f.fixture_id
 )
ON CONFLICT (entity_type,entity_key) DO NOTHING;

DO $check$
BEGIN
  IF EXISTS (
    SELECT 1 FROM openfooty.fixtures f
     WHERE NOT EXISTS (
       SELECT 1 FROM openfooty.canonical_entity_keys k
        WHERE k.entity_type='fixture' AND k.entity_id=f.fixture_id
     )
  ) THEN
    RAISE EXCEPTION 'Some existing fixtures still lack canonical fixture keys';
  END IF;
END
$check$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('047','Backfill stable canonical keys for existing fixtures');
COMMIT;
