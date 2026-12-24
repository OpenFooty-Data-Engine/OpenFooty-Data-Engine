-- 053: correct Worker result valid_at to the fixture kickoff, not retrieval time.
BEGIN;

UPDATE openfooty.fixture_results fr
   SET valid_at=d.kickoff_utc
  FROM openfooty.v_prediction_data_readiness_diagnostics d,
       openfooty.evidence_records e
 WHERE d.fixture_id=fr.fixture_id
   AND e.evidence_id=fr.evidence_id
   AND e.method_version='openfooty-single-worker-population-v1'
   AND d.kickoff_utc IS NOT NULL
   AND fr.valid_at IS DISTINCT FROM d.kickoff_utc;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('053','Use fixture kickoff as valid time for Worker-discovered results')
ON CONFLICT(version) DO UPDATE SET description=EXCLUDED.description;

COMMIT;
