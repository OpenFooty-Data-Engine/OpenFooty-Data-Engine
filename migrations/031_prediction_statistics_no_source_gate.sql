-- OpenFooty migration 031: ChatGPT-researched, evidence-backed statistics are
-- available to prediction views without a provider approval/eligibility gate.
-- Source URLs remain attribution and traceability; readiness is determined by
-- the actual evidence-backed records and feature completeness.
BEGIN;

CREATE OR REPLACE VIEW openfooty.v_prediction_qualified_team_statistics AS
SELECT p.team_stat_id,
       p.fixture_id,
       p.team_id,
       p.team_name,
       p.metric_key,
       p.metric_name,
       p.value_type,
       p.unit,
       p.semantics,
       p.numeric_value,
       p.valid_at,
       p.recorded_at,
       p.evidence_id,
       p.source_url,
       p.observed_at,
       p.canonical_team_id,
       p.canonical_team_name,
       st.statistic_id,
       st.status,
       src.source_id,
       src.source_key,
       cs.competition_id,
       f.season_id
  FROM openfooty.v_prediction_team_statistics p
  JOIN openfooty.fixture_team_statistics st
    ON st.team_stat_id = p.team_stat_id
  JOIN openfooty.evidence_records er
    ON er.evidence_id = st.evidence_id
  JOIN openfooty.sources src
    ON src.source_id = er.source_id
  JOIN openfooty.fixtures f
    ON f.fixture_id = st.fixture_id
  JOIN openfooty.competition_seasons cs
    ON cs.season_id = f.season_id
 WHERE st.status = 'accepted';

COMMENT ON VIEW openfooty.v_prediction_qualified_team_statistics IS
  'Accepted evidence-backed team statistics for prediction use. Source URL is retained for attribution; no provider approval or eligibility gate is applied.';

INSERT INTO openfooty.schema_migrations(version, description)
VALUES ('031', 'Remove provider approval gate from prediction team statistics')
ON CONFLICT (version) DO NOTHING;

COMMIT;
